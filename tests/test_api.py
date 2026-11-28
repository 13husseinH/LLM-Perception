import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from test_pipeline import TinyClassifier

from backend import main, service
from backend.limits import BodyLimitMiddleware


def png(size=(24, 24), format="PNG"):
    buf = BytesIO()
    Image.new("RGB", size, "red").save(buf, format=format)
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(
        service,
        "load_model_bundle",
        lambda *_: (TinyClassifier(), lambda _: torch.ones(3, 24, 24), ["positive", "negative"]),
    )
    with TestClient(main.app) as client:
        yield client


def post(client, data=None, content=None):
    return client.post(
        "/analyze",
        data=data or {},
        files={"image": ("image.png", png() if content is None else content, "image/png")},
    )


def test_api_contract_and_jpeg(client):
    assert client.get("/models").json() == {"models": ["mobilenet_v3_small", "resnet18"]}
    response = post(client, {"grid_size": 2, "topk": 2}, png(format="JPEG"))
    assert response.status_code == 200
    assert response.json()["class_name"] == "positive"
    assert len(response.json()["all_regions"]) == 13
    assert len(response.json()["top_regions"]) == 2


@pytest.mark.parametrize(
    "data",
    [
        {"model_name": "unknown"},
        {"fill_mode": "blur"},
        {"grid_size": 1},
        {"grid_size": 7},
        {"topk": 0},
        {"topk": 11},
        {"constant_value": "nan"},
        {"constant_value": -1},
        {"noise_std": "inf"},
        {"noise_std": -1},
        {"noise_std": 0.6},
    ],
)
def test_invalid_parameters(client, data):
    assert post(client, data).status_code == 400


def test_missing_malformed_and_invalid_uploads(client):
    assert client.post("/analyze").status_code == 422
    assert post(client, {"grid_size": "abc"}).status_code == 422
    for content in [b"", b"not an image", png()[:40], png(format="GIF")]:
        assert post(client, content=content).status_code == 400


def test_limits_and_animation(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 16)
    assert post(client).status_code == 413
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 100000)
    monkeypatch.setattr(main, "MAX_IMAGE_PIXELS", 100)
    assert post(client).status_code == 413
    monkeypatch.setattr(main, "MAX_IMAGE_PIXELS", 20000000)
    monkeypatch.setattr(main, "MAX_IMAGE_SIDE", 10)
    assert post(client).status_code == 413
    monkeypatch.setattr(main, "MAX_IMAGE_SIDE", 8192)
    buf = BytesIO()
    Image.new("RGB", (10, 10), "red").save(
        buf, format="PNG", save_all=True, append_images=[Image.new("RGB", (10, 10), "blue")]
    )
    assert post(client, content=buf.getvalue()).status_code == 400


def test_decode_bomb_and_error_redaction(client, monkeypatch):
    def bomb(*args, **kwargs):
        raise Image.DecompressionBombError("private")

    with monkeypatch.context() as m:
        m.setattr(main.Image, "open", bomb)
        assert post(client, content=b"fake").status_code == 413

    def fail(**kwargs):
        raise RuntimeError("private path or credential")

    monkeypatch.setattr(main, "analyze_image", fail)
    response = post(client)
    assert response.status_code == 500
    assert "private" not in response.text
    assert not main._INFERENCE_LOCK.locked()


def test_inference_does_not_block_models_and_rejects_contention(client, monkeypatch):
    entered, release = Event(), Event()
    original = main.analyze_image

    def slow(**kwargs):
        entered.set()
        assert release.wait(5)
        return original(**kwargs)

    monkeypatch.setattr(main, "analyze_image", slow)
    with ThreadPoolExecutor() as pool:
        pending = pool.submit(post, client)
        try:
            assert entered.wait(3)
            assert client.get("/models").status_code == 200
            assert post(client).status_code == 503
        finally:
            release.set()
        assert pending.result().status_code == 200


def test_body_limit_streaming_and_disconnect():
    async def exercise(messages):
        sent = []
        called = []

        async def receive():
            return messages.pop(0)

        async def send(message):
            sent.append(message)

        async def app(scope, receive, send):
            called.append(await receive())
            called.append(await receive())

        await BodyLimitMiddleware(app, 4)({"type": "http", "method": "POST"}, receive, send)
        return sent, called

    sent, called = asyncio.run(
        exercise(
            [
                {"type": "http.request", "body": b"123", "more_body": True},
                {"type": "http.request", "body": b"45"},
            ]
        )
    )
    assert sent[0]["status"] == 413 and not called
    assert asyncio.run(exercise([{"type": "http.disconnect"}])) == ([], [])
    _, called = asyncio.run(
        exercise(
            [
                {"type": "http.request", "body": b"12", "more_body": True},
                {"type": "http.request", "body": b"34"},
                {"type": "http.disconnect"},
            ]
        )
    )
    assert called[0]["body"] == b"1234" and called[1]["type"] == "http.disconnect"
