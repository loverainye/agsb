import socket
import threading
import unittest
from dataclasses import replace
from unittest.mock import Mock

import enzonic_container as container


UUID = "123e4567-e89b-12d3-a456-426614174000"


class ContainerTests(unittest.TestCase):
    def test_independent_ports_and_uuid_are_validated(self):
        settings = container.Settings.from_env({"UUID": UUID, "PORT": "18080", "SINGBOX_PORT": "19000"})
        self.assertEqual((settings.public_port, settings.singbox_port), (18080, 19000))
        self.assertEqual(settings.ws_path, "/123e4567-vm")
        for changes in ({"UUID": "bad"}, {"PORT": "0"}, {"PORT": "99999"},
                        {"SINGBOX_PORT": "bad"}, {"PORT": "19999"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                container.Settings.from_env({"UUID": UUID, **changes})

    def test_tunnel_is_optional_and_template_contains_no_token(self):
        settings = container.Settings.from_env({"UUID": UUID})
        config = container.build_config(settings)
        self.assertEqual([item["type"] for item in config["inbounds"]], ["vmess"])
        self.assertEqual(config["inbounds"][0]["listen"], "127.0.0.1")
        settings = container.Settings.from_env({"UUID": UUID, "AGK": "private-token"})
        config = container.build_config(settings)
        cloudflare = next(item for item in config["inbounds"] if item["type"] == "cloudflared")
        self.assertNotIn("token", cloudflare)

    def gateway(self, port):
        settings = container.Settings.from_env({"UUID": UUID})
        settings = replace(settings, singbox_port=port)
        process = Mock()
        process.poll.return_value = None
        stopping = threading.Event()
        server = container.Gateway(settings, process, stopping, ("127.0.0.1", 0))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def stop():
            stopping.set()
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

        self.addCleanup(stop)
        return server

    def request(self, server, target, extra=b""):
        with socket.create_connection(server.server_address, timeout=2) as client:
            client.sendall(b"GET " + target + b" HTTP/1.1\r\nHost: test\r\n" + extra + b"\r\n")
            return client.recv(8192)

    def test_health_routing_and_backend_failure(self):
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            server = self.gateway(unused.getsockname()[1])
            self.assertIn(b"204 No Content", self.request(server, b"/healthz"))
            self.assertIn(b"404 Not Found", self.request(server, b"/other"))
            self.assertIn(b"404 Not Found", self.request(server, b"/ffffffff-vm"))
            self.assertIn(b"426 Upgrade Required", self.request(server, b"/123e4567-vm"))
            self.assertIn(b"502 Bad Gateway", self.request(
                server, b"/123e4567-vm", b"Upgrade: websocket\r\n"))
            server.process.poll.return_value = 1
            self.assertIn(b"503 Service Unavailable", self.request(server, b"/healthz"))

    def test_upgrade_preserves_early_data_and_relays_both_directions(self):
        upstream = socket.socket()
        upstream.bind(("127.0.0.1", 0))
        upstream.listen(1)
        upstream.settimeout(3)
        self.addCleanup(upstream.close)
        received = []
        errors = []
        handshake = b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n"
        early_data = b"\x82\x04test"

        def backend():
            try:
                connection, _ = upstream.accept()
                with connection:
                    connection.settimeout(3)
                    data = bytearray()
                    while b"\r\n\r\n" not in data or not data.endswith(early_data):
                        chunk = connection.recv(8192)
                        if not chunk:
                            raise AssertionError("client closed before early data")
                        data.extend(chunk)
                    received.append(bytes(data))
                    connection.sendall(handshake + early_data)
                    connection.sendall(connection.recv(8192))
            except Exception as exc:
                errors.append(exc)

        worker = threading.Thread(target=backend, daemon=True)
        worker.start()
        server = self.gateway(upstream.getsockname()[1])
        request = (b"GET /123e4567-vm?ed=2048 HTTP/1.1\r\nHost: test\r\n"
                   b"Upgrade: websocket\r\nConnection: Upgrade\r\n\r\n" + early_data)
        with socket.create_connection(server.server_address, timeout=3) as client:
            client.sendall(request)
            response = bytearray()
            while len(response) < len(handshake + early_data):
                response.extend(client.recv(8192))
            self.assertEqual(response, handshake + early_data)
            client.sendall(b"more-data")
            self.assertEqual(client.recv(8192), b"more-data")
        worker.join(timeout=3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(received, [request])

    def test_backend_exit_and_stop_during_startup(self):
        process = Mock()
        process.poll.return_value = 7
        with self.assertRaisesRegex(RuntimeError, "code 7"):
            container.wait_ready(process, 19999, threading.Event())
        stopping = threading.Event()
        stopping.set()
        self.assertFalse(container.wait_ready(process, 19999, stopping))

    def test_shutdown_waits_and_forces_unresponsive_child(self):
        process = Mock()
        process.poll.return_value = None
        process.wait.side_effect = [container.subprocess.TimeoutExpired("sing-box", 10), 0]
        container.stop_singbox(process)
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
        self.assertEqual(process.wait.call_count, 2)


if __name__ == "__main__":
    unittest.main()
