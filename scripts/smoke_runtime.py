"""Opt-in real-model/API/frontend smoke run; never collected by pytest or CI.

Run from the repository root after uv sync and frontend npm ci. Uses only a
generated image; --allow-downloads acknowledges official torchvision weight downloads.
"""

import argparse
import io
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import torch
import torchvision
from PIL import Image, ImageDraw


def available_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-downloads", action="store_true", required=True)
    parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    api_port, ui_port = available_port(), available_port()
    image = Image.new("RGB", (320, 240), "white")
    ImageDraw.Draw(image).rectangle((40, 40, 160, 180), fill="red")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    env = dict(os.environ, OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    processes: list[subprocess.Popen[bytes]] = []
    with tempfile.TemporaryFile() as log:
        try:
            commands = [
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(api_port),
                    "--limit-concurrency",
                    "8",
                ],
                [
                    "node",
                    "frontend/node_modules/vite/bin/vite.js",
                    "frontend",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(ui_port),
                    "--strictPort",
                ],
            ]
            for command in commands:
                processes.append(
                    subprocess.Popen(
                        command, cwd=root, env=env, stdout=log, stderr=log, creationflags=flags
                    )
                )
            for port, path in [(api_port, "/models"), (ui_port, "/")]:
                for _ in range(100):
                    if any(p.poll() is not None for p in processes):
                        raise RuntimeError("A development server exited before readiness")
                    try:
                        with opener.open(f"http://127.0.0.1:{port}{path}", timeout=2) as response:
                            assert response.status == 200
                            print("ready", path, response.status)
                            break
                    except (urllib.error.URLError, TimeoutError):
                        time.sleep(0.2)
                else:
                    raise TimeoutError("Development server did not become ready")

            def analyze(model: str, content: bytes) -> tuple[int, dict]:
                boundary = "xai-vision-smoke-boundary"
                body = (
                    (
                        f'--{boundary}\r\nContent-Disposition: form-data; name="model_name"\r\n\r\n{model}\r\n'
                        f'--{boundary}\r\nContent-Disposition: form-data; name="grid_size"\r\n\r\n2\r\n'
                        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="fixture.png"\r\nContent-Type: image/png\r\n\r\n'
                    ).encode()
                    + content
                    + f"\r\n--{boundary}--\r\n".encode()
                )
                request = urllib.request.Request(
                    f"http://127.0.0.1:{api_port}/analyze",
                    body,
                    {"Content-Type": f"multipart/form-data; boundary={boundary}"},
                )
                try:
                    with opener.open(request, timeout=180) as response:
                        return response.status, json.load(response)
                except urllib.error.HTTPError as exc:
                    return exc.code, json.load(exc)

            assert analyze("resnet18", b"invalid")[0] == 400
            for name in ["resnet18", "mobilenet_v3_small"]:
                status, result = analyze(name, buffer.getvalue())
                assert status == 200, result
                assert len(result["all_regions"]) == 13
                assert len(result["top_regions"]) == 5
                print(
                    json.dumps(
                        {
                            "model": name,
                            "status": status,
                            "class": result["class_name"],
                            "confidence": result["confidence"],
                            "regions": len(result["all_regions"]),
                        }
                    )
                )
            print(
                json.dumps(
                    {
                        "python": platform.python_version(),
                        "torch": torch.__version__,
                        "torchvision": torchvision.__version__,
                    }
                )
            )
        finally:
            for process in processes:
                process.terminate()
            for process in processes:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)


if __name__ == "__main__":
    main()
