import base64
import hashlib
import io
import json
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image
from pydantic import ValidationError

from xai_vision.generative_adapters import (
    AnthropicAdapter,
    ChatCompletionsAdapter,
    MockGenerative,
    ProviderError,
    parse_response,
    validate_image,
)
from xai_vision.generative_contracts import (
    GenerativeModel,
    GenerativeResponse,
    MultimodalConfig,
    RequestFailure,
    RequestPolicy,
)
from xai_vision.generative_metrics import normalize, summarize
from xai_vision.multimodal import Executor, estimate, recompute, run_multimodal
from xai_vision.scenes import generate_scenes, pixel_answer


def raw_answer(text="red", finish="stop", refusal=None):
    return {
        "id": "test-response",
        "model": "fixture-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": finish,
                "message": {"role": "assistant", "content": text, "refusal": refusal},
            }
        ],
        "usage": {"prompt_tokens": 15, "completion_tokens": 2, "total_tokens": 17},
    }


@pytest.fixture
def endpoint():
    state = {"payloads": [], "responses": [(200, raw_answer(), {})]}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state["payloads"].append(
                json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            )
            status, body, headers = state["responses"].pop(0)
            time.sleep(state.get("delay", 0))
            content = json.dumps(body).encode() if not isinstance(body, bytes) else body
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            try:
                self.wfile.write(content)
            except OSError:
                pass  # A timeout test deliberately closes the client connection.

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state["url"] = f"http://127.0.0.1:{server.server_port}/v1"
    yield state
    server.shutdown()
    server.server_close()
    thread.join()


def http_adapter(endpoint, provider="groq"):
    import httpx
    from anthropic import Anthropic
    from openai import OpenAI

    spec = GenerativeModel(
        provider=provider,
        model={
            "anthropic": "claude-haiku-4-5-20251001",
            "groq": "qwen/qwen3.8-27b",
            "openai": "gpt-4.1-mini",
            "gemini": "gemini-3.1-flash-lite",
        }[provider],
    )
    client = (Anthropic if provider == "anthropic" else OpenAI)(
        api_key="fixture-only",
        base_url=endpoint["url"],
        max_retries=0,
        http_client=httpx.Client(trust_env=False, follow_redirects=False),
    )
    return (AnthropicAdapter if provider == "anthropic" else ChatCompletionsAdapter)(
        spec, "fixture-only", client
    )


@pytest.mark.parametrize("provider", ["openai", "groq", "gemini"])
def test_real_http_image_and_text(endpoint, provider):
    endpoint["responses"] = [(200, raw_answer(), {}), (200, raw_answer("unknown"), {})]
    conditions, images = generate_scenes(1)
    adapter = http_adapter(endpoint, provider)
    try:
        assert adapter.infer("question", images[conditions[0].image], 3).text == "red"
        assert adapter.infer("question", None, 3).text == "unknown"
    finally:
        adapter.close()
    image_payload, text_payload = endpoint["payloads"]
    assert len(text_payload["messages"][0]["content"]) == 1
    url = image_payload["messages"][0]["content"][1]["image_url"]["url"]
    assert base64.b64decode(url.split(",")[1]) == images[conditions[0].image]
    assert image_payload["max_completion_tokens"] == 128
    assert image_payload.get("reasoning_effort") == {"groq": "none", "gemini": "minimal"}.get(
        provider
    )
    assert "expected" not in json.dumps(image_payload)


@pytest.mark.parametrize(
    "status,code,retry",
    [
        (400, "invalid_request", False),
        (401, "authentication", False),
        (403, "authentication", False),
        (429, "rate_limit", True),
        (500, "server", True),
    ],
)
@pytest.mark.parametrize("provider", ["groq", "anthropic"])
def test_http_failure_categories(endpoint, provider, status, code, retry):
    endpoint["responses"] = [
        (status, {"error": {"message": "private-provider-body"}}, {"Retry-After": "2"})
    ]
    adapter = http_adapter(endpoint, provider)
    with pytest.raises(ProviderError) as caught:
        adapter.infer("question", None, 3)
    adapter.close()
    assert caught.value.failure.code == code
    assert caught.value.failure.retryable == retry
    assert "private" not in str(caught.value)
    assert len(endpoint["payloads"]) == 1  # SDK retries are disabled.


@pytest.mark.parametrize("body,code", [(b"not-json", "malformed"), (b"x" * 140000, "resource")])
@pytest.mark.parametrize("provider", ["groq", "anthropic"])
def test_http_malformed_and_bounded(endpoint, provider, body, code):
    endpoint["responses"] = [(200, body, {})]
    adapter = http_adapter(endpoint, provider)
    with pytest.raises(ProviderError) as caught:
        adapter.infer("question", None, 3)
    adapter.close()
    assert caught.value.failure.code == code


@pytest.mark.parametrize(
    "text,finish,refusal,status",
    [
        (" RED \n", "stop", None, "answer"),
        ("unknown", "stop", None, "abstention"),
        ("unknown", "length", None, "truncated"),
        ("unknown", "stop", "blocked", "refusal"),
        ("red.", "stop", None, "invalid"),
        ("", "stop", None, "empty"),
        ("red", "tool_calls", None, "invalid"),
        ("red", "content_filter", None, "refusal"),
    ],
)
def test_normalization(text, finish, refusal, status):
    response = parse_response(json.dumps(raw_answer(text, finish, refusal)).encode())
    assert normalize(response, ["red"]).status == status
    assert response.raw["choices"][0]["message"]["content"] == text


@pytest.mark.parametrize(
    "value",
    [
        {},
        [],
        {"choices": []},
        {"choices": [None]},
        raw_answer(["red"]),
        {**raw_answer(), "model": None},
        {**raw_answer(), "usage": {"prompt_tokens": -1}},
    ],
)
def test_malformed_schema(value):
    with pytest.raises(ProviderError):
        parse_response(json.dumps(value).encode())


def test_scenes_ground_truth_geometry_balance():
    conditions, images = generate_scenes(2)
    assert len(conditions) == 120 and len(images) == 96
    assert generate_scenes(2) == (conditions, images)
    assert generate_scenes(3)[1] != images
    originals = [c for c in conditions if c.kind == "original"]
    for task in ("color", "count", "spatial"):
        for split in ("development", "held_out"):
            counts = Counter(c.expected for c in originals if c.task == task and c.split == split)
            assert len(set(counts.values())) == 1
    for c in conditions:
        if c.image:
            content = images[c.image]
            assert hashlib.sha256(content).hexdigest() == c.image_sha256
            with Image.open(io.BytesIO(content)) as image:
                assert pixel_answer(image, c.prompt) == (c.expected or "unknown")
            if c.intervention_box:
                assert c.intended_pixels == c.changed_pixels == 224 * 96
                assert (
                    c.intervention_box.y2 <= 112
                    if c.kind == "relevant"
                    else c.intervention_box.y1 >= 144
                )
        else:
            assert not c.answerable
    assert estimate(MultimodalConfig())["observations"] == 135
    assert estimate(MultimodalConfig(selection="pilot"))["observations"] == 75
    with pytest.raises(ValueError, match="across splits"):
        generate_scenes(0)


class FakeTime:
    def __init__(self):
        self.value = 0.0

    def clock(self):
        return self.value

    def wait(self, seconds):
        self.value += seconds


class Scripted(MockGenerative):
    def __init__(self, failures):
        super().__init__(GenerativeModel())
        self.failures = iter(failures)
        self.calls = 0

    def infer(self, prompt, image, timeout):
        self.calls += 1
        failure = next(self.failures, None)
        if failure:
            raise failure
        return super().infer(prompt, image, timeout)


def execute(adapter, policy=None, event=None):
    timer = FakeTime()
    config = MultimodalConfig(policy=policy or RequestPolicy())
    executor = Executor(config, adapter, event or threading.Event(), timer.clock, timer.wait)
    c = generate_scenes(1)[0][3]  # text-only
    return executor, executor.execute(c, 0, None), timer


def test_retry_and_reservation():
    failure = ProviderError(RequestFailure(code="rate_limit", retryable=True), 4)
    adapter = Scripted([failure, None])
    executor, obs, timer = execute(
        adapter, RequestPolicy(max_spend_usd=0.02, cost_bound_per_attempt_usd=0.01)
    )
    assert obs.normalized.status == "abstention"
    assert len(obs.attempts) == 2 and timer.value >= 4
    assert executor.reserved == 0.02 and executor.requests == 2


@pytest.mark.parametrize(
    "code", ["authentication", "invalid_request", "timeout", "transport", "malformed"]
)
def test_nonretryable_failure_never_abstention(code):
    adapter = Scripted([ProviderError(RequestFailure(code=code))])
    executor, obs, _ = execute(adapter)
    assert obs.failure.code == code and obs.normalized is None
    assert adapter.calls == 1
    if code in {"authentication", "invalid_request"}:
        c = generate_scenes(1)[0][3]
        assert executor.execute(c, 1, None).failure.code == code
        assert adapter.calls == 1


def test_budget_cancellation_deadline_and_retry_after():
    error = ProviderError(RequestFailure(code="server", retryable=True))
    _, obs, _ = execute(Scripted([error]), RequestPolicy(max_requests=1))
    assert obs.failure.code == "budget" and len(obs.attempts) == 1
    _, obs, _ = execute(Scripted([error]), RequestPolicy(deadline_seconds=1, interval_seconds=2))
    assert obs.failure.code == "deadline"
    event = threading.Event()
    event.set()
    _, obs, _ = execute(Scripted([]), event=event)
    assert obs.failure.code == "cancelled" and not obs.attempts
    error = ProviderError(RequestFailure(code="rate_limit", retryable=True), 121)
    _, obs, _ = execute(Scripted([error]))
    assert not obs.failure.retryable and len(obs.attempts) == 1
    _, obs, _ = execute(Scripted([]), RequestPolicy(cost_bound_per_attempt_usd=0.1))
    assert obs.failure.code == "budget" and not obs.attempts


@pytest.mark.parametrize("delay", [4, 121])
def test_retry_after_delays_next_observation_without_retry(delay):
    error = ProviderError(RequestFailure(code="rate_limit", retryable=True), delay)
    adapter = Scripted([error, None])
    executor, first, timer = execute(adapter, RequestPolicy(max_attempts=1))
    assert first.failure.code == "rate_limit" and len(first.attempts) == 1
    assert timer.value == 0
    c = generate_scenes(1)[0][3]
    second = executor.execute(c, 1, None)
    assert timer.value == delay
    assert adapter.calls == 2 and second.response is not None
    assert len(second.attempts) == 1


@pytest.mark.parametrize("delay", [121, float("inf")])
def test_retry_after_beyond_deadline_prevents_next_observation(delay):
    error = ProviderError(RequestFailure(code="rate_limit", retryable=True), delay)
    adapter = Scripted([error, None])
    executor, first, timer = execute(adapter, RequestPolicy(max_attempts=1, deadline_seconds=120))
    assert first.failure.code == "rate_limit"
    second = executor.execute(generate_scenes(1)[0][3], 1, None)
    assert second.failure.code == "deadline" and not second.attempts
    assert adapter.calls == 1 and timer.value == 0


def metric(group, name):
    return next(m for m in group["metrics"] if m["id"] == name)


def test_full_mock_run_and_offline_recomputation(tmp_path):
    config = MultimodalConfig()
    output = run_multimodal(config, MockGenerative(config.model), tmp_path / "run")
    metrics = json.loads((output / "metrics.json").read_bytes())
    assert metric(metrics["primary"], "accuracy")["value"] == 1
    assert metric(metrics["primary"], "abstention_recall")["value"] == 1
    assert metric(metrics["primary"], "operational_coverage")["denominator"] == 120
    assert metric(metrics["repetitions"], "operational_coverage")["denominator"] == 15
    assert recompute(output) == metrics
    assert len(list((output / "observations").glob("*.json"))) == 135
    with pytest.raises(FileExistsError):
        run_multimodal(config, MockGenerative(config.model), output)
    (output / "dataset.json").write_text("{}")
    with pytest.raises(ValueError, match="checksum"):
        recompute(output)


def test_pathological_always_abstain_and_empty_metrics():
    conditions, _ = generate_scenes(1)
    adapter = MockGenerative(GenerativeModel(model="mock-abstain"))
    executor = Executor(MultimodalConfig(), adapter, threading.Event())
    observations = [executor.execute(c, 0, None) for c in conditions[:5]]
    summary = summarize(conditions, observations)["primary"]
    assert metric(summary, "accuracy")["value"] == 0
    assert metric(summary, "abstention_recall")["value"] == 1
    assert metric(summary, "abstention_precision")["value"] == 2 / 5
    assert metric(summary, "consistency")["value"] is None
    assert metric(summarize(conditions, [])["primary"], "accuracy")["value"] is None
    with pytest.raises(ValueError, match="Duplicate"):
        summarize(conditions, observations * 2)


def test_config_and_image_limits():
    with pytest.raises(ValidationError):
        GenerativeModel(provider="groq", model="unknown-model")
    with pytest.raises(ValidationError):
        RequestPolicy(concurrency=2)
    with pytest.raises(ValidationError):
        MultimodalConfig(
            model=GenerativeModel(provider="groq", model="qwen/qwen3.8-27b"),
            policy=RequestPolicy(allow_external=True),
        )
    with pytest.raises(ValueError):
        validate_image(b"x" * (1024 * 1024 + 1))
    buffer = io.BytesIO()
    Image.new("RGB", (1, 1)).save(buffer, format="PNG")
    with pytest.raises(ValueError):
        validate_image(buffer.getvalue())


@pytest.mark.parametrize("provider", ["groq", "anthropic"])
def test_http_timeout_is_uncertain_and_not_retried(endpoint, provider):
    endpoint["delay"] = 0.2
    adapter = http_adapter(endpoint, provider)
    with pytest.raises(ProviderError) as caught:
        adapter.infer("question", None, 0.02)
    adapter.close()
    assert caught.value.failure.code == "timeout"
    assert caught.value.failure.uncertain_completion
    assert not caught.value.failure.retryable
    assert len(endpoint["payloads"]) == 1


@pytest.mark.parametrize("provider", ["groq", "anthropic"])
def test_http_retry_executor_coordinates_sdk(endpoint, provider):
    endpoint["responses"] = [
        (429, {"error": {"message": "quota"}}, {"Retry-After": "2"}),
        (
            200,
            anthropic_answer("unknown") if provider == "anthropic" else raw_answer("unknown"),
            {},
        ),
    ]
    adapter = http_adapter(endpoint, provider)
    _, obs, timer = execute(adapter)
    adapter.close()
    assert len(obs.attempts) == len(endpoint["payloads"]) == 2
    assert obs.attempts[0].failure.code == "rate_limit"
    assert obs.normalized.status == "abstention" and timer.value >= 2


def test_retry_after_date_and_bad_values():
    from datetime import UTC, datetime, timedelta
    from email.utils import format_datetime

    from xai_vision.generative_adapters import retry_after_seconds

    assert retry_after_seconds("bad") == 0
    assert retry_after_seconds("-1") == 0
    assert retry_after_seconds("1.5") == 1.5
    future = format_datetime(datetime.now(UTC) + timedelta(seconds=30), usegmt=True)
    assert 28 < retry_after_seconds(future) <= 30


def test_interruption_preserves_planned_denominator(tmp_path):
    class Interrupted(MockGenerative):
        def infer(self, prompt, image, timeout):
            raise KeyboardInterrupt()

    config = MultimodalConfig()
    output = tmp_path / "interrupted"
    with pytest.raises(KeyboardInterrupt):
        run_multimodal(config, Interrupted(config.model), output)
    metrics = recompute(output)
    assert metric(metrics["primary"], "operational_coverage")["denominator"] == 120
    assert metric(metrics["primary"], "operational_coverage")["value"] == 0
    assert metrics["primary"]["outcome_counts"] == {"not_executed": 120}


def test_cancel_during_wait_and_deadline_after_wait():
    conditions, _ = generate_scenes(1)
    c = conditions[3]
    event = threading.Event()
    timer = FakeTime()
    executor = Executor(
        MultimodalConfig(policy=RequestPolicy(interval_seconds=1)),
        Scripted([]),
        event,
        timer.clock,
        lambda _: event.set(),
    )
    assert executor.execute(c, 0, None).response
    assert executor.execute(c, 1, None).failure.code == "cancelled"
    timer = FakeTime()
    executor = Executor(
        MultimodalConfig(policy=RequestPolicy(interval_seconds=1, deadline_seconds=2)),
        Scripted([]),
        threading.Event(),
        timer.clock,
        lambda _: timer.wait(3),
    )
    executor.execute(c, 0, None)
    assert executor.execute(c, 1, None).failure.code == "deadline"


def test_missing_observations_and_images_rejected(tmp_path):
    config = MultimodalConfig(repeat_count=1)
    output = run_multimodal(config, MockGenerative(config.model), tmp_path / "run")
    path = next((output / "observations").glob("*.json"))
    saved = path.read_bytes()
    path.unlink()
    with pytest.raises(ValueError, match="missing observation"):
        recompute(output)
    path.write_bytes(saved)
    next((output / "images").glob("*.png")).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="image checksum"):
        recompute(output)


def test_report_escapes_provider_output(tmp_path):
    class Untrusted(MockGenerative):
        def infer(self, prompt, image, timeout):
            return GenerativeResponse(
                text='<script>alert("x")</script>',
                finish_reason="stop",
                returned_model="fixture",
                raw={},
            )

    config = MultimodalConfig(repeat_count=1)
    output = run_multimodal(config, Untrusted(config.model), tmp_path / "run")
    content = (output / "report.html").read_text(encoding="utf-8")
    assert "<script>" not in content and "&lt;script&gt;" in content
    assert "Deterministic fixture" in content


def test_cli_mock_dry_run_report_and_failure(tmp_path, monkeypatch, capsys):
    from xai_vision import cli

    output = tmp_path / "cli"
    monkeypatch.setattr("sys.argv", ["xai-vision", "multimodal", "--dry-run"])
    cli.main()
    assert json.loads(capsys.readouterr().out)["observations"] == 135
    monkeypatch.setattr("sys.argv", ["xai-vision", "multimodal", "--output", str(output)])
    cli.main()
    monkeypatch.setattr("sys.argv", ["xai-vision", "multimodal-report", "--run", str(output)])
    cli.main()
    config_path = tmp_path / "blocked.json"
    config_path.write_text(
        MultimodalConfig(
            model=GenerativeModel(provider="groq", model="qwen/qwen3.8-27b")
        ).model_dump_json()
    )
    monkeypatch.setattr("sys.argv", ["xai-vision", "multimodal", "--config", str(config_path)])
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 1


def test_hand_calculated_metrics_with_operational_failure():
    conditions, _ = generate_scenes(1)
    adapter = Scripted([])
    executor = Executor(MultimodalConfig(), adapter, threading.Event())
    observed = [executor.execute(c, 0, None) for c in conditions[:5]]
    # All five began as abstentions. Make original correct, irrelevant invalid,
    # counterfactual operational failure, and retain two genuine abstentions.
    response = parse_response(json.dumps(raw_answer("red")).encode())
    observed[0] = observed[0].model_copy(
        update={"response": response, "normalized": normalize(response, ["red"])}
    )
    response = parse_response(json.dumps(raw_answer("not an allowed answer")).encode())
    observed[2] = observed[2].model_copy(
        update={"response": response, "normalized": normalize(response, ["red"])}
    )
    observed[4] = observed[4].model_copy(
        update={"response": None, "normalized": None, "failure": RequestFailure(code="timeout")}
    )
    summary = summarize(conditions, observed)["primary"]
    assert metric(summary, "accuracy")["value"] == 0.5
    assert metric(summary, "operational_coverage")["value"] == 0.8
    assert metric(summary, "abstention_precision")["value"] == 1
    assert metric(summary, "invalid_output_rate")["value"] == 0.25
    assert sum(summary["outcome_counts"].values()) == 5


def anthropic_answer(text="red", finish="end_turn"):
    return {
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-4-5-20251001",
        "content": [{"type": "text", "text": text}],
        "stop_reason": finish,
        "usage": {"input_tokens": 15, "output_tokens": 2},
    }


def test_anthropic_http_payload_and_outcomes(endpoint):
    endpoint["responses"] = [(200, anthropic_answer(), {}), (200, anthropic_answer("unknown"), {})]
    conditions, images = generate_scenes(1)
    adapter = http_adapter(endpoint, "anthropic")
    try:
        assert adapter.infer("question", images[conditions[0].image], 3).text == "red"
        assert adapter.infer("question", None, 3).text == "unknown"
        assert adapter.describe()["thinking"] == "disabled"
        for finish, status in [
            ("max_tokens", "truncated"),
            ("refusal", "refusal"),
            ("tool_use", "invalid"),
        ]:
            assert (
                normalize(
                    adapter.parse(json.dumps(anthropic_answer(finish=finish)).encode()), ["red"]
                ).status
                == status
            )
        for bad in [
            {},
            {**anthropic_answer(), "content": [{"type": "tool_use"}]},
            {**anthropic_answer(), "usage": {"input_tokens": -1, "output_tokens": 0}},
        ]:
            with pytest.raises(ProviderError):
                adapter.parse(json.dumps(bad).encode())
    finally:
        adapter.close()
    picture, text = endpoint["payloads"]
    assert len(text["messages"][0]["content"]) == 1
    assert (
        base64.b64decode(picture["messages"][0]["content"][0]["source"]["data"])
        == images[conditions[0].image]
    )
    assert picture["max_tokens"] == 128
    assert picture["thinking"] == {"type": "disabled"}
    assert "expected" not in json.dumps(picture)
