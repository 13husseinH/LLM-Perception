import socket

import pytest
import torch


@pytest.fixture(autouse=True)
def offline_tests(monkeypatch):
    """No network or pretrained weights in standard tests."""

    def forbidden(*args, **kwargs):
        raise AssertionError("Network and pretrained downloads are forbidden in tests")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    original_connect = socket.socket.connect

    def local_connect(sock, address):
        # Windows asyncio implements socketpair with a loopback connection.
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_connect(sock, address)
        return forbidden()

    monkeypatch.setattr(socket.socket, "connect", local_connect)
    monkeypatch.setattr(torch.hub, "download_url_to_file", forbidden)
    torch.set_num_threads(1)
