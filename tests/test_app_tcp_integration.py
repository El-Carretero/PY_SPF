"""A real TCP request must update both the reply and the original server UI."""
import socket
import time
from spitfire.__main__ import MemoryView
from spitfire.controller import Controller


def test_status_server_updates_connection_and_receive_controls():
    view = MemoryView()
    app = Controller(view, demo=True, tcp_port=0, tcp_host="127.0.0.1")
    try:
        app.start()
        with socket.create_connection(app.tcp.address, timeout=1) as client:
            client.sendall(b"FAULTS?\n")
            assert client.recv(128) in (b"0\n", b"1\n")
            deadline = time.monotonic() + 1
            while view.read("server", 4) != "FAULTS?\n" and time.monotonic() < deadline:
                app.tick()
                time.sleep(0.001)
            assert view.read("server", 5) == 1
            assert view.read("server", 9) == "127.0.0.1"
            assert view.read("server", 4) == "FAULTS?\n"
        deadline = time.monotonic() + 1
        while view.read("server", 5) and time.monotonic() < deadline:
            app.tick()
            time.sleep(0.001)
        assert view.read("server", 5) == 0
        assert view.read("server", 4) == "-- Client disconnected --\n"
    finally:
        app.stop()


def test_status_listener_defaults_and_explicit_clients():
    from spitfire.__main__ import arguments
    from spitfire.tcp import TCPBridge

    assert arguments([]).tcp_host == "127.0.0.1"
    bridge = TCPBridge({})
    try:
        host, _ = bridge.start(port=0)
        assert host == "127.0.0.1"
        assert bridge._permitted_peer("127.0.0.1")
        assert not bridge._permitted_peer("192.0.2.1")
    finally:
        bridge.stop()
    opts = arguments(["--tcp-allow-client", "192.0.2.0/28"])
    try:
        bridge.start(port=0, allowed_clients=opts.tcp_allow_client)
        assert bridge._permitted_peer("192.0.2.1")
        assert not bridge._permitted_peer("192.0.2.16")
    finally:
        bridge.stop()
