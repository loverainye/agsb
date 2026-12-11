#!/usr/bin/env python3
"""Route Enzonic's public HTTP port to Streamlit or the VMess WebSocket."""

import os
import re
import select
import signal
import socket
import socketserver
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VMESS_PATH = re.compile(rb"^/[0-9a-fA-F]{8}-vm(?:[/?]|$)")


def _port(name, default):
    value = os.environ.get(name, str(default)).strip()
    try:
        result = int(value)
    except ValueError as exc:
        raise SystemExit(f"Enzonic: {name} must be an integer") from exc
    if not 1 <= result <= 65535:
        raise SystemExit(f"Enzonic: {name} must be between 1 and 65535")
    return result


def _read_headers(client):
    data = bytearray()
    while b"\r\n\r\n" not in data and len(data) < 65536:
        chunk = client.recv(8192)
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _is_vmess_request(request):
    first_line = request.split(b"\r\n", 1)[0]
    parts = first_line.split(maxsplit=2)
    return len(parts) == 3 and bool(VMESS_PATH.match(parts[1]))


class _ProxyHandler(socketserver.BaseRequestHandler):
    def handle(self):
        client = self.request
        client.settimeout(15)
        try:
            prefix = _read_headers(client)
            if not prefix:
                return
            target_port = self.server.singbox_port if _is_vmess_request(prefix) else self.server.web_port
            with socket.create_connection(("127.0.0.1", target_port), timeout=15) as upstream:
                upstream.sendall(prefix)
                client.settimeout(None)
                upstream.settimeout(None)
                sockets = [client, upstream]
                while True:
                    readable, _, _ = select.select(sockets, [], [], 120)
                    if not readable:
                        return
                    for source in readable:
                        data = source.recv(65536)
                        if not data:
                            return
                        destination = upstream if source is client else client
                        destination.sendall(data)
        except (ConnectionError, OSError):
            return


class _ThreadedServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, handler, web_port, singbox_port):
        super().__init__(address, handler)
        self.web_port = web_port
        self.singbox_port = singbox_port


def main():
    public_port = _port("PORT", 8501)
    singbox_port = _port("SINGBOX_PORT", 49999)
    web_port = _port("ENZONIC_WEB_PORT", 8501)
    if web_port in (public_port, singbox_port):
        web_port = next(port for port in range(10000, 65536)
                        if port not in (public_port, singbox_port))

    environment = os.environ.copy()
    environment.update({
        "STREAMLIT_SERVER_ADDRESS": "127.0.0.1",
        "STREAMLIT_SERVER_PORT": str(web_port),
        "STREAMLIT_SERVER_HEADLESS": "true",
        "STREAMLIT_SERVER_ENABLECORS": "false",
        "STREAMLIT_SERVER_ENABLEXSRFPROTECTION": "false",
    })
    streamlit = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", str(ROOT / "upload-yuancheng.py"),
        "--server.address=127.0.0.1", f"--server.port={web_port}",
        "--server.headless=true", "--server.enableCORS=false",
        "--server.enableXsrfProtection=false",
    ], cwd=ROOT, env=environment)

    def stop(_signum, _frame):
        if streamlit.poll() is None:
            streamlit.terminate()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if streamlit.poll() is not None:
            return streamlit.returncode or 1
        try:
            with socket.create_connection(("127.0.0.1", web_port), timeout=1):
                break
        except OSError:
            time.sleep(0.25)
    else:
        streamlit.terminate()
        raise SystemExit("Enzonic: Streamlit did not start within 60 seconds")

    print(f"Enzonic proxy: public PORT={public_port}; Streamlit={web_port}; VMess={singbox_port}", flush=True)
    print("Enzonic proxy: /<UUID前8位>-vm WebSocket path is routed to sing-box", flush=True)
    with _ThreadedServer(("0.0.0.0", public_port), _ProxyHandler, web_port, singbox_port) as server:
        server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
