"""Local API with bounded decoding and serialized worker inference."""

import logging
import math
from io import BytesIO
from threading import Lock
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.dashboard import router as dashboard_router
from backend.limits import BodyLimitMiddleware
from backend.schemas import AnalyzeResponse
from backend.service import analyze_image
from xai_vision.adapters import default_registry


def list_models() -> list[str]:
    return [name for name in default_registry().names() if name != "mock-left-red"]


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
MAX_IMAGE_SIDE = 8192
_INFERENCE_LOCK = Lock()
logger = logging.getLogger(__name__)

app = FastAPI(title="XAI-Vision API")
app.include_router(dashboard_router)
app.add_middleware(BodyLimitMiddleware, max_bytes=11 * 1024 * 1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/models")
def get_models() -> dict[str, list[str]]:
    return {"models": list_models()}


def decode_image(image_bytes: bytes) -> Image.Image:
    """Check dimensions before decoding; accept single-frame JPEG/PNG."""
    try:
        with Image.open(BytesIO(image_bytes), formats=["JPEG", "PNG"]) as image:
            if image.format not in {"JPEG", "PNG"} or getattr(image, "n_frames", 1) != 1:
                raise HTTPException(400, "Use a single-frame JPEG or PNG image.")
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS or max(width, height) > MAX_IMAGE_SIDE:
                raise HTTPException(413, "Decoded image exceeds the size limit.")
            image.load()
            return ImageOps.exif_transpose(image).convert("RGB")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise HTTPException(413, "Decoded image exceeds the size limit.") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(400, "Uploaded file is not a valid image.") from exc


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    image: Annotated[UploadFile, File()],
    model_name: Annotated[str, Form()] = "resnet18",
    grid_size: Annotated[int, Form()] = 3,
    topk: Annotated[int, Form()] = 5,
    fill_mode: Annotated[str, Form()] = "constant",
    constant_value: Annotated[float, Form()] = 0.0,
    noise_std: Annotated[float, Form()] = 0.15,
    seed: Annotated[int, Form()] = 0,
) -> AnalyzeResponse:
    # Sync routes run in Starlette's worker pool, not the event loop.
    try:
        if not 0 <= seed <= 2**32 - 1:
            raise HTTPException(400, "seed must be an unsigned 32-bit integer.")
        if model_name not in list_models():
            raise HTTPException(400, "Unsupported model_name.")
        if fill_mode not in {"constant", "mean", "noise"}:
            raise HTTPException(400, "Invalid fill_mode.")
        if not 2 <= grid_size <= 6:
            raise HTTPException(400, "grid_size must be between 2 and 6.")
        if not 1 <= topk <= 10:
            raise HTTPException(400, "topk must be between 1 and 10.")
        if not math.isfinite(constant_value) or not 0 <= constant_value <= 1:
            raise HTTPException(400, "constant_value must be finite and between 0 and 1.")
        if not math.isfinite(noise_std) or not 0 <= noise_std <= 0.5:
            raise HTTPException(400, "noise_std must be finite and between 0 and 0.5.")
        if not _INFERENCE_LOCK.acquire(blocking=False):
            raise HTTPException(503, "Analysis is busy. Retry after the current request.")
        try:
            image_bytes = image.file.read(MAX_UPLOAD_BYTES + 1)
            if len(image_bytes) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "Upload exceeds 10 MiB.")
            pil_image = decode_image(image_bytes)
            try:
                return analyze_image(
                    image=pil_image,
                    model_name=model_name,
                    grid_size=grid_size,
                    fill_mode=fill_mode,
                    constant_value=constant_value,
                    noise_std=noise_std,
                    topk=topk,
                    seed=seed,
                )
            except RuntimeError as exc:
                logger.error("Analysis failed (%s)", type(exc).__name__)
                raise HTTPException(
                    500, "Analysis failed. Check local model availability."
                ) from exc
            finally:
                pil_image.close()
        finally:
            _INFERENCE_LOCK.release()
    finally:
        image.file.close()
