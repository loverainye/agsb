#!/usr/bin/env python3
"""Container-only VMess gateway; independent of all Streamlit entrypoints."""

import argparse
import os
import select
import signal
import socket
import socketserver
import subprocess
import tempfile
import threading
import time
import urllib.request
import uuid
from dataclasses import dataclass
from urllib.parse import urlsplit

from tailscale_support import (
    add_cloudflare, redact, runtime_config, singbox_environment, validate_config,
)


def _port(environ, name, default):
    try:
        value = int(environ.get(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not 1 <= value <= 65535:
        raise ValueError(f"{name} must be between 1 and 65535")
    return value


@dataclass(frozen=True)
class Settings:
    public_port: int
    singbox_port: int
    uuid_value: str
    binary: str
    cloudflare: bool

    @property
    def ws_path(self):
        return f"/{self.uuid_value[:8]}-vm"

    @classmethod
    def from_env(cls, environ=None):
        env = os.environ if environ is None else environ
        try:
            identifier = str(uuid.UUID(env.get("UUID", "").strip()))
        except ValueError as exc:
            raise ValueError("UUID must contain a valid VMess UUID") from exc
        public_port = _port(env, "PORT", 8080)
        singbox_port = _port(env, "SINGBOX_PORT", 19999)
        if public_port == singbox_port:
            raise ValueError("PORT and SINGBOX_PORT must use different ports")
        return cls(public_port, singbox_port, identifier,
                   env.get("SINGBOX_BINARY", "/usr/local/bin/sing-box"),
                   bool(env.get("AGK", "").strip() or env.get("agk", "").strip()))


def build_config(settings):
    config = {
        "log": {"level": "info", "timestamp": True},
        "inbounds": [{
            "type": "vmess", "tag": "vmess-in", "listen": "127.0.0.1",
            "listen_port": settings.singbox_port,
            "users": [{"uuid": settings.uuid_value, "alterId": 0}],
            "transport": {
                "type": "ws", "path": settings.ws_path,
                "max_early_data": 2048,
                "early_data_header_name": "Sec-WebSocket-Protocol",
            },
        }],
        "outbounds": [{"type": "direct", "tag": "direct"}],
    }
    if settings.cloudflare:
        add_cloudflare(config)
    return config


def start_singbox(settings, config):
    if settings.cloudflare:
        validate_config(settings.binary, config)
    payload = runtime_config(config).encode()
    checked = subprocess.run(
        [settings.binary, "check", "-c", "stdin"], input=payload,
        capture_output=True, timeout=20, env=singbox_environment(),
    )
    if checked.returncode:
        raise RuntimeError("sing-box check failed: " + redact(
            (checked.stderr or checked.stdout).decode(errors="replace")))
    # An anonymous input file avoids putting AGK in argv, an image layer or a
    # persistent JSON file. The inherited sing-box environment is also scrubbed.
    with tempfile.TemporaryFile() as stream:
        stream.write(payload)
        stream.seek(0)
        process = subprocess.Popen(
            [settings.binary, "run", "-c", "stdin"], stdin=stream,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=singbox_environment(),
        )

    def relay_logs():
        with process.stdout:
            for line in iter(process.stdout.readline, b""):
                print(redact(line.decode(errors="replace")).rstrip(), flush=True)

    threading.Thread(target=relay_logs, daemon=True).start()
    return process


def stop_singbox(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_ready(process, port, stopping, timeout=120):
    deadline = time.monotonic() + timeout
    while not stopping.is_set():
        code = process.poll()
        if code is not None:
            raise RuntimeError(f"sing-box exited during startup (code {code})")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            if time.monotonic() >= deadline:
                raise RuntimeError("sing-box listener did not become ready within 120 seconds")
            stopping.wait(0.25)
    return False


class Handler(socketserver.BaseRequestHandler):
    def response(self, status):
        self.request.sendall(
            f"HTTP/1.1 {status}\r\nContent-Length: 0\r\n"
            "Cache-Control: no-store\r\nConnection: close\r\n\r\n".encode())

    def handle(self):
        client = self.request
        client.settimeout(10)
        try:
            prefix = bytearray()
            while b"\r\n\r\n" not in prefix:
                chunk = client.recv(4096)
                if not chunk:
                    return
                prefix.extend(chunk)
                if len(prefix) > 65536:
                    self.response("431 Request Header Fields Too Large")
                    return
            head = bytes(prefix).split(b"\r\n\r\n", 1)[0].decode("iso-8859-1")
            lines = head.split("\r\n")
            try:
                method, target, _version = lines[0].split()
                path = urlsplit(target).path
                headers = dict(line.split(":", 1) for line in lines[1:])
            except ValueError:
                self.response("400 Bad Request")
                return
            if path in ("/", "/healthz"):
                healthy = self.server.process.poll() is None
                self.response("204 No Content" if healthy else "503 Service Unavailable")
                return
            if method != "GET" or path != self.server.settings.ws_path:
                self.response("404 Not Found")
                return
            headers = {key.lower(): value.strip().lower() for key, value in headers.items()}
            if headers.get("upgrade") != "websocket":
                self.response("426 Upgrade Required")
                return
            try:
                upstream = socket.create_connection(
                    ("127.0.0.1", self.server.settings.singbox_port), timeout=5)
            except OSError:
                self.response("502 Bad Gateway")
                return
            with upstream:
                # Forward raw HTTP and WebSocket bytes, including any early
                # data that arrived in the same packet as the Upgrade request.
                upstream.sendall(prefix)
                client.settimeout(None)
                upstream.settimeout(None)
                sockets = [client, upstream]
                while not self.server.stopping.is_set():
                    ready, _, _ = select.select(sockets, [], [], 0.5)
                    for source in ready:
                        data = source.recv(65536)
                        if not data:
                            return
                        (upstream if source is client else client).sendall(data)
        except OSError:
            return


class Gateway(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, settings, process, stopping, address=None):
        self.settings = settings
        self.process = process
        self.stopping = stopping
        super().__init__(address or ("0.0.0.0", settings.public_port), Handler)
        self.timeout = 0.5


def main():
    process = None
    stopping = threading.Event()
    previous_handlers = {}
    try:
        settings = Settings.from_env()
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, lambda *_: stopping.set())
        process = start_singbox(settings, build_config(settings))
        if not wait_ready(process, settings.singbox_port, stopping):
            return 0
        with Gateway(settings, process, stopping) as server:
            print(f"Enzonic container: PORT={settings.public_port}; "
                  f"SINGBOX_PORT={settings.singbox_port}; path={settings.ws_path}; "
                  f"Cloudflare={'enabled' if settings.cloudflare else 'disabled'}", flush=True)
            while not stopping.is_set():
                code = process.poll()
                if code is not None:
                    raise RuntimeError(f"sing-box exited (code {code}); container is stopping")
                server.handle_request()
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print("Enzonic container: " + redact(exc), flush=True)
        return 1
    finally:
        if process is not None:
            stop_singbox(process)
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)


def healthcheck():
    try:
        port = _port(os.environ, "PORT", 8080)
        # Health probes must remain local even if proxy environment variables
        # happen to be configured on the container.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/healthz", timeout=3) as response:
            return 0 if response.status == 204 else 1
    except (OSError, ValueError):
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--healthcheck", action="store_true")
    args = parser.parse_args()
    raise SystemExit(healthcheck() if args.healthcheck else main())
