"""Enzonic server entrypoint.

Enzonic's Python preset starts an ASGI application.  The application keeps the
existing Streamlit/ArgoSB launcher and presents one HTTPS origin: ordinary HTTP
requests go to Streamlit, while the VMess WebSocket path goes to sing-box.
The Docker entrypoint still uses :func:`enzonic_proxy.main` for server builds.
"""

from __future__ import annotations

import asyncio
import os
import signal
import socket
import subprocess
import sys
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import httpx
import websockets
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from enzonic_proxy import VMESS_PATH, _port


ROOT = Path(__file__).resolve().parent
_streamlit_process: subprocess.Popen[bytes] | None = None
_streamlit_port = 0
_http_client: httpx.AsyncClient | None = None
_runtime_lock = asyncio.Lock()


def _choose_web_port(public_port: int, singbox_port: int) -> int:
    configured = os.environ.get("ENZONIC_WEB_PORT", "8501")
    port = _port("ENZONIC_WEB_PORT", 8501)
    if port in (public_port, singbox_port):
        for candidate in range(10000, 65536):
            if candidate not in (public_port, singbox_port):
                return candidate
    return port


def _streamlit_command(port: int) -> list[str]:
    return [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(ROOT / "upload-yuancheng.py"),
        "--server.address=127.0.0.1",
        f"--server.port={port}",
        "--server.headless=true",
        "--server.enableCORS=false",
        "--server.enableXsrfProtection=false",
        "--global.developmentMode=false",
    ]


async def _wait_for_port(port: int, timeout: float = 60) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        if _streamlit_process is not None and _streamlit_process.poll() is not None:
            raise RuntimeError(f"Streamlit exited with code {_streamlit_process.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return
        except OSError:
            await asyncio.sleep(0.25)
    raise RuntimeError(f"Streamlit did not start on port {port}")


async def _ensure_runtime() -> None:
    global _streamlit_process, _streamlit_port, _http_client
    if _http_client is not None:
        return
    async with _runtime_lock:
        if _http_client is not None:
            return
        public_port = _port("PORT", 8501)
        singbox_port = _port("SINGBOX_PORT", 49999)
        _streamlit_port = _choose_web_port(public_port, singbox_port)
        env = os.environ.copy()
        env.update({
            "STREAMLIT_SERVER_ADDRESS": "127.0.0.1",
            "STREAMLIT_SERVER_PORT": str(_streamlit_port),
            "STREAMLIT_SERVER_HEADLESS": "true",
            "STREAMLIT_SERVER_ENABLECORS": "false",
            "STREAMLIT_SERVER_ENABLEXSRFPROTECTION": "false",
            "PYTHONUNBUFFERED": "1",
        })
        dependency_dir = ROOT / ".pydeps"
        if dependency_dir.is_dir():
            env["PYTHONPATH"] = os.pathsep.join(
                [str(dependency_dir), env.get("PYTHONPATH", "")]
            ).rstrip(os.pathsep)
        _streamlit_process = subprocess.Popen(
            _streamlit_command(_streamlit_port), cwd=ROOT, env=env,
            stdout=None, stderr=None, start_new_session=True,
        )
        await _wait_for_port(_streamlit_port)
        _http_client = httpx.AsyncClient(timeout=None, follow_redirects=False)
        print(
            f"Enzonic ASGI gateway: PORT={public_port}; "
            f"Streamlit={_streamlit_port}; VMess={singbox_port}", flush=True,
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await _ensure_runtime()
    try:
        yield
    finally:
        if _http_client is not None:
            await _http_client.aclose()
            _http_client = None
        if _streamlit_process is not None and _streamlit_process.poll() is None:
            with suppress(OSError):
                _streamlit_process.send_signal(signal.SIGTERM)
            with suppress(subprocess.TimeoutExpired):
                _streamlit_process.wait(timeout=5)
        _streamlit_process = None


app = FastAPI(lifespan=lifespan)


def _is_vmess_path(path: str) -> bool:
    return bool(VMESS_PATH.match(path.encode("utf-8", "ignore")))


def _upstream_headers(request: Request) -> dict[str, str]:
    excluded = {"host", "content-length", "connection", "upgrade"}
    return {k: v for k, v in request.headers.items() if k.lower() not in excluded}


@app.get("/healthz")
async def healthz() -> Response:
    return Response(content=b"ok\n", media_type="text/plain")


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def proxy_http(path: str, request: Request) -> Response:
    await _ensure_runtime()
    if _http_client is None:
        return Response(content=b"gateway is starting\n", status_code=503)
    url = f"http://127.0.0.1:{_streamlit_port}/{path}"
    if request.url.query:
        url += f"?{request.url.query}"
    upstream = await _http_client.request(
        request.method, url, headers=_upstream_headers(request), content=await request.body()
    )
    excluded = {"content-length", "transfer-encoding", "connection"}
    headers = {k: v for k, v in upstream.headers.items() if k.lower() not in excluded}
    return Response(content=upstream.content, status_code=upstream.status_code,
                    headers=headers, media_type=upstream.headers.get("content-type"))


async def _connect_ws(uri: str, headers: dict[str, str]):
    try:
        return await websockets.connect(uri, additional_headers=headers, max_size=None)
    except TypeError:  # websockets 12/13 used the old keyword.
        return await websockets.connect(uri, extra_headers=headers, max_size=None)


@app.websocket("/{path:path}")
async def proxy_websocket(path: str, websocket: WebSocket) -> None:
    await websocket.accept()
    await _ensure_runtime()
    port = _port("SINGBOX_PORT", 49999) if _is_vmess_path("/" + path) else _streamlit_port
    uri = f"ws://127.0.0.1:{port}/{path}"
    if websocket.query_params:
        uri += "?" + str(websocket.query_params)
    headers = {k: v for k, v in websocket.headers.items() if k.lower() not in {"host", "connection", "upgrade"}}
    try:
        async with await _connect_ws(uri, headers) as upstream:
            async def client_to_upstream() -> None:
                while True:
                    message = await websocket.receive()
                    if message["type"] == "websocket.disconnect":
                        return
                    data = message.get("bytes") if message.get("bytes") is not None else message.get("text", "")
                    await upstream.send(data)

            async def upstream_to_client() -> None:
                async for data in upstream:
                    if isinstance(data, bytes):
                        await websocket.send_bytes(data)
                    else:
                        await websocket.send_text(data)

            await asyncio.gather(client_to_upstream(), upstream_to_client())
    except (WebSocketDisconnect, ConnectionError, OSError, websockets.WebSocketException):
        with suppress(Exception):
            await websocket.close()


if __name__ == "__main__":
    from enzonic_proxy import main

    raise SystemExit(main())
