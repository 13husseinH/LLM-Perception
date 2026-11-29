import socket

import pytest
import torch


@pytest.fixture(autouse=True)
def offline_tests(monkeypatch):
    """No network or pretrained weights in standard tests."""

    def forbidden(*args, **kwargs):
        raise AssertionError("Network and pretrained downloads are forbidden in tests")

    original_create = socket.create_connection

    def local_create(address, *args, **kwargs):
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_create(address, *args, **kwargs)
        return forbidden()

    monkeypatch.setattr(socket, "create_connection", local_create)
    original_connect = socket.socket.connect

    def local_connect(sock, address):
        # Windows socketpair and M2's actual HTTP fixture use literal loopback only.
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_connect(sock, address)
        return forbidden()

    monkeypatch.setattr(socket.socket, "connect", local_connect)
    monkeypatch.setattr(torch.hub, "download_url_to_file", forbidden)
    torch.set_num_threads(1)
