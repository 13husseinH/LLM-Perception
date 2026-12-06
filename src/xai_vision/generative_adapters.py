"""Optional official SDK transport with explicit OpenAI/Groq capability profiles."""

import base64
import io
import json
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Literal, Protocol

from PIL import Image

from xai_vision.generative_contracts import GenerativeModel, GenerativeResponse, RequestFailure
from xai_vision.scenes import pixel_answer

ENDPOINTS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
}
API_KEY_VARIABLES = {
    "openai": ("OPENAI_API_KEY",),
    "groq": ("XAI_GROQ_API_KEY", "GROQ_API_KEY"),
    "gemini": ("XAI_GEMINI_API_KEY", "GEMINI_API_KEY"),
    "anthropic": ("ANTHROPIC_API_KEY",),
}


class ProviderError(Exception):
    def __init__(self, failure: RequestFailure, retry_after: float = 0) -> None:
        super().__init__(failure.code)
        self.failure = failure
        self.retry_after = retry_after


class GenerativeAdapter(Protocol):
    def describe(self) -> dict: ...
    def infer(self, prompt: str, image: bytes | None, timeout: float) -> GenerativeResponse: ...
    def close(self) -> None: ...


def validate_key(provider: str, api_key: str) -> None:
    if (
        not api_key
        or api_key.casefold() == "replace-locally"
        or any(not 33 <= ord(character) <= 126 for character in api_key)
    ):
        raise ValueError(
            f"Set {' or '.join(API_KEY_VARIABLES[provider])} to a non-placeholder API key "
            "without whitespace or non-ASCII characters"
        )


def validate_image(content: bytes | None) -> None:
    if content is None:
        return
    if len(content) > 1024 * 1024:
        raise ValueError("M2 image exceeds 1 MiB limit")
    with Image.open(io.BytesIO(content), formats=["PNG"]) as image:
        if image.size != (256, 256) or getattr(image, "n_frames", 1) != 1:
            raise ValueError("M2 requires a single 256 by 256 PNG")
        image.load()


class MockGenerative:
    def __init__(self, model: GenerativeModel) -> None:
        self.model = model

    def describe(self) -> dict:
        return {
            "provider": "mock",
            "model": self.model.model,
            "adapter_version": "1.0",
            "capabilities": ["one_png", "text_only", "bounded_text"],
            "learned": False,
        }

    def infer(self, prompt: str, image: bytes | None, timeout: float) -> GenerativeResponse:
        validate_image(image)
        if self.model.model == "mock-abstain":
            answer = "unknown"
        elif self.model.model == "mock-constant":
            answer = "red"
        else:
            with Image.open(io.BytesIO(image)) if image else Image.new("RGB", (1, 1)) as opened:
                answer = pixel_answer(opened if image else None, prompt)
        return GenerativeResponse(
            text=answer,
            finish_reason="stop",
            returned_model=self.model.model,
            raw={"fixture": True, "text": answer},
        )

    def close(self) -> None:
        pass


class ChatCompletionsAdapter:
    """No environment lookup, hidden retries, arbitrary URLs, or provider-side images."""

    client: Any
    sdk: Any

    def __init__(self, model: GenerativeModel, api_key: str, client: Any = None) -> None:
        if model.provider not in ENDPOINTS:
            raise ValueError("Unsupported remote provider")
        validate_key(model.provider, api_key)
        try:
            import httpx
            import openai
        except ImportError as exc:
            raise RuntimeError("Install provider support: uv sync --extra multimodal") from exc
        self.sdk = openai
        self.httpx = httpx
        self.model = model
        self.client = client or openai.OpenAI(
            api_key=api_key,
            base_url=ENDPOINTS[model.provider],
            max_retries=0,
            http_client=httpx.Client(follow_redirects=False, trust_env=False),
        )

    def describe(self) -> dict:
        return {
            "provider": self.model.provider,
            "model": self.model.model,
            "endpoint": ENDPOINTS[self.model.provider],
            "adapter_version": "1.0",
            "sdk": self.sdk.__version__,
            "capabilities": ["one_png", "text_only", "bounded_text"],
            "image_policy": "256x256 RGB PNG; provider internal transforms unknown",
            "settings": self.model.settings.model_dump(mode="json"),
            "reasoning_effort": {"groq": "none", "gemini": "minimal"}.get(self.model.provider),
            "sdk_retries": 0,
        }

    def payload(self, prompt: str, image: bytes | None) -> dict[str, Any]:
        content: list[dict] = [{"type": "text", "text": prompt}]
        if image is not None:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/png;base64," + base64.b64encode(image).decode("ascii")
                    },
                }
            )
        payload: dict[str, Any] = {
            "model": self.model.model,
            "messages": [{"role": "user", "content": content}],
            "temperature": self.model.settings.temperature,
            "max_completion_tokens": self.model.settings.max_completion_tokens,
            "stream": False,
        }
        if self.model.provider == "groq":
            payload["reasoning_effort"] = "none"
        elif self.model.provider == "gemini":
            payload["reasoning_effort"] = "minimal"
        return payload

    def request(self, payload: dict, timeout: float) -> Any:
        return self.client.with_options(
            timeout=timeout, max_retries=0
        ).chat.completions.with_streaming_response.create(**payload)

    def parse(self, raw: bytes) -> GenerativeResponse:
        return parse_response(raw)

    def infer(self, prompt: str, image: bytes | None, timeout: float) -> GenerativeResponse:
        validate_image(image)
        try:
            with self.request(self.payload(prompt, image), timeout) as response:
                raw = bytearray()
                for chunk in response.iter_bytes(chunk_size=8192):
                    raw.extend(chunk)
                    if len(raw) > 128 * 1024:
                        raise ProviderError(RequestFailure(code="resource"))
                return self.parse(bytes(raw))
        except self.sdk.APIStatusError as exc:
            status = exc.status_code
            code: Literal["authentication", "rate_limit", "server", "invalid_request"] = (
                "authentication"
                if status in {401, 403}
                else "rate_limit"
                if status == 429
                else "server"
                if status >= 500
                else "invalid_request"
            )
            delay = retry_after_seconds(exc.response.headers.get("retry-after", "0"))
            raise ProviderError(
                RequestFailure(code=code, retryable=status == 429 or status >= 500), delay
            ) from exc
        except self.sdk.APITimeoutError as exc:
            raise ProviderError(RequestFailure(code="timeout", uncertain_completion=True)) from exc
        except self.sdk.APIConnectionError as exc:
            raise ProviderError(
                RequestFailure(code="transport", uncertain_completion=True)
            ) from exc
        except self.httpx.TimeoutException as exc:
            raise ProviderError(RequestFailure(code="timeout", uncertain_completion=True)) from exc
        except self.httpx.TransportError as exc:
            raise ProviderError(
                RequestFailure(code="transport", uncertain_completion=True)
            ) from exc

    def close(self) -> None:
        self.client.close()


class AnthropicAdapter(ChatCompletionsAdapter):
    """Native Messages payload/parser with the same bounded transport/error contract."""

    def __init__(self, model: GenerativeModel, api_key: str, client: Any = None) -> None:
        if model.provider != "anthropic":
            raise ValueError("Expected Anthropic profile")
        validate_key(model.provider, api_key)
        try:
            import anthropic
            import httpx
        except ImportError as exc:
            raise RuntimeError("Install Anthropic support: uv sync --extra anthropic") from exc
        self.sdk = anthropic
        self.httpx = httpx
        self.model = model
        self.client = client or anthropic.Anthropic(
            api_key=api_key,
            base_url="https://api.anthropic.com",
            max_retries=0,
            http_client=httpx.Client(follow_redirects=False, trust_env=False),
        )

    def describe(self) -> dict:
        return {
            "provider": "anthropic",
            "model": self.model.model,
            "adapter_version": "1.0",
            "endpoint": "https://api.anthropic.com/v1/messages",
            "sdk": self.sdk.__version__,
            "capabilities": ["one_png", "text_only", "bounded_text"],
            "image_policy": "256x256 RGB PNG; provider internal transforms unknown",
            "settings": self.model.settings.model_dump(mode="json"),
            "thinking": "disabled",
            "sdk_retries": 0,
        }

    def payload(self, prompt: str, image: bytes | None) -> dict[str, Any]:
        content: list[dict] = []
        if image is not None:
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": base64.b64encode(image).decode("ascii"),
                    },
                }
            )
        content.append({"type": "text", "text": prompt})
        return {
            "model": self.model.model,
            "messages": [{"role": "user", "content": content}],
            "max_tokens": self.model.settings.max_completion_tokens,
            "temperature": self.model.settings.temperature,
            "thinking": {"type": "disabled"},
            "stream": False,
        }

    def request(self, payload: dict, timeout: float) -> Any:
        return self.client.with_options(
            timeout=timeout, max_retries=0
        ).messages.with_streaming_response.create(**payload)

    def parse(self, raw: bytes) -> GenerativeResponse:
        try:
            value = json.loads(raw)
            if value["type"] != "message" or value["role"] != "assistant":
                raise ValueError("Expected assistant message")
            blocks = value["content"]
            if not isinstance(blocks, list) or any(
                b.get("type") != "text" or not isinstance(b.get("text"), str) for b in blocks
            ):
                raise ValueError("Unexpected response blocks")
            finish = value["stop_reason"]
            if not isinstance(finish, str) or not isinstance(value["model"], str):
                raise ValueError("Missing finish/model")
            usage = value["usage"]
            counts = {k: usage[k] for k in ("input_tokens", "output_tokens")}
            if any(type(v) is not int or v < 0 for v in counts.values()):
                raise ValueError("Invalid usage")
            return GenerativeResponse(
                text="".join(b["text"] for b in blocks),
                finish_reason={"end_turn": "stop", "max_tokens": "length"}.get(finish, finish),
                refusal=finish == "refusal",
                returned_model=value["model"],
                usage=counts,
                raw=value,
            )
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ProviderError(RequestFailure(code="malformed")) from exc


def parse_response(raw: bytes) -> GenerativeResponse:
    try:
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise ValueError("Expected response object")
        choices = value["choices"]
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise ValueError("Expected one response")
        choice = choices[0]
        message = choice["message"]
        if not isinstance(message, dict):
            raise ValueError("Expected message object")
        text = message.get("content")
        if text is not None and not isinstance(text, str):
            raise ValueError("Unexpected message content")
        finish = choice["finish_reason"]
        if not isinstance(finish, str) or not isinstance(value["model"], str):
            raise ValueError("Missing finish/model")
        usage = value.get("usage")
        if usage is not None and not isinstance(usage, dict):
            raise ValueError("Expected usage object")
        counts = (
            None
            if usage is None
            else {
                k: usage[k]
                for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                if k in usage
            }
        )
        if counts is not None and any(type(v) is not int or v < 0 for v in counts.values()):
            raise ValueError("Invalid usage")
        return GenerativeResponse(
            text=text or "",
            finish_reason=finish,
            refusal=bool(message.get("refusal")) or finish == "content_filter",
            returned_model=value["model"],
            usage=counts,
            raw=value,
        )
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise ProviderError(RequestFailure(code="malformed")) from exc


def retry_after_seconds(value: str) -> float:
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            deadline = parsedate_to_datetime(value)
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=UTC)
            return max(0.0, (deadline - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return 0.0
