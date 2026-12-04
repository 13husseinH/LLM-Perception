"""Sequential multimodal strategy, portable artifacts, and offline reporting."""

import hashlib
import html
import importlib.metadata
import json
import math
import platform
import random
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from uuid import uuid4

from xai_vision.controlled_scenes import generate_controlled_scenes
from xai_vision.generative_adapters import GenerativeAdapter, ProviderError
from xai_vision.generative_contracts import (
    Attempt,
    GenerativeObservation,
    MultimodalConfig,
    RequestFailure,
    SceneCondition,
)
from xai_vision.generative_metrics import normalize, summarize
from xai_vision.scenes import generate_scenes
from xai_vision.storage import atomic_write, code_identity, json_bytes, safe_child


def now() -> str:
    return datetime.now(UTC).isoformat()


def plan(
    config: MultimodalConfig, conditions: list[SceneCondition]
) -> list[tuple[SceneCondition, int]]:
    selected = [
        c
        for c in conditions
        if config.selection == "all" or int(c.sample_id[-2:]) % 8 in {0, 1, 6, 7}
    ]
    planned = [(c, 0) for c in selected]
    # One fixed source per task; all five conditions are freshly repeated.
    planned += [
        (c, replicate)
        for replicate in range(1, config.repeat_count)
        for c in selected
        if int(c.sample_id[-2:]) % 8 == 0
    ]
    random.Random(config.seed).shuffle(planned)
    return planned


def estimate(config: MultimodalConfig) -> dict:
    conditions, _ = protocol_scenes(config)
    planned = plan(config, conditions)
    bound = min(len(planned) * config.policy.max_attempts, config.policy.max_requests)
    return {
        "observations": len(planned),
        "image_observations": sum(c.image is not None for c, _ in planned),
        "maximum_attempts": bound,
        "maximum_output_tokens": bound * config.model.settings.max_completion_tokens,
        "reserved_cost_bound_usd": bound * config.policy.cost_bound_per_attempt_usd
        if config.policy.cost_bound_per_attempt_usd
        else None,
        "paid_budget_usd": config.policy.max_spend_usd,
        "concurrency": 1,
        "billing_basis": "user-confirmed free-tier account"
        if config.policy.free_tier_confirmed
        else "unknown or supplied bound",
        "external_transmission": config.model.provider != "mock",
        "note": "No calls made. Unknown cost is null, not zero. Retries consume request and spend limits.",
    }


def protocol_scenes(config: MultimodalConfig) -> tuple[list[SceneCondition], dict[str, bytes]]:
    return (
        generate_controlled_scenes
        if config.protocol == "controlled-evidence-1.0"
        else generate_scenes
    )(config.seed)


class Executor:
    def __init__(
        self,
        config: MultimodalConfig,
        adapter: GenerativeAdapter,
        cancelled: Event,
        clock: Callable[[], float] = time.monotonic,
        wait: Callable[[float], object] | None = None,
    ) -> None:
        self.config, self.adapter, self.cancelled, self.clock = config, adapter, cancelled, clock
        self.wait = wait or cancelled.wait
        self.start = clock()
        self.next_call = self.start
        self.requests = 0
        self.reserved = 0.0
        self.fatal: RequestFailure | None = None

    def execute(
        self, condition: SceneCondition, replicate: int, image: bytes | None
    ) -> GenerativeObservation:
        p = self.config.policy
        fingerprint = hashlib.sha256(
            json_bytes(
                {
                    "prompt": condition.prompt,
                    "image": condition.image_sha256,
                    "model": self.config.model.model_dump(mode="json"),
                    "adapter": self.adapter.describe(),
                    "protocol": self.config.protocol,
                }
            )
        ).hexdigest()
        attempts: list[Attempt] = []
        response = None
        failure = self.fatal
        for number in range(1, p.max_attempts + 1):
            if failure is not None and not failure.retryable:
                break
            if self.cancelled.is_set():
                failure = RequestFailure(code="cancelled")
                break
            delay = max(0.0, self.next_call - self.clock())
            if self.clock() + delay >= self.start + p.deadline_seconds:
                failure = RequestFailure(code="deadline")
                break
            if delay:
                self.wait(delay)
            if self.cancelled.is_set():
                failure = RequestFailure(code="cancelled")
                break
            reservation = p.cost_bound_per_attempt_usd or 0.0
            if (
                self.requests >= p.max_requests
                or self.reserved + reservation > p.max_spend_usd + 1e-12
            ):
                failure = RequestFailure(code="budget")
                break
            remaining = self.start + p.deadline_seconds - self.clock()
            if remaining <= 0:
                failure = RequestFailure(code="deadline")
                break
            self.requests += 1
            self.reserved += reservation
            started, before = now(), self.clock()
            failure = None
            retry_delay = 0.0
            try:
                response = self.adapter.infer(
                    condition.prompt, image, min(p.timeout_seconds, remaining)
                )
            except ProviderError as exc:
                failure = exc.failure
                retry_delay = exc.retry_after
                if not math.isfinite(retry_delay) or retry_delay > p.max_retry_delay_seconds:
                    # Never retry sooner than the server permits.
                    failure = failure.model_copy(update={"retryable": False})
                if failure.code in {"authentication", "invalid_request"}:
                    self.fatal = failure
            attempts.append(
                Attempt(
                    number=number,
                    started_at=started,
                    latency_seconds=max(0, self.clock() - before),
                    failure=failure,
                    reserved_usd=reservation,
                    retry_after_seconds=retry_delay
                    if failure and math.isfinite(retry_delay)
                    else None,
                )
            )
            # Retry-After also constrains the next observation when this one has
            # exhausted its attempts or its delay exceeds the retry limit.
            cooldown = retry_delay if math.isfinite(retry_delay) else math.inf
            self.next_call = self.clock() + max(p.interval_seconds, cooldown)
            if response is not None or failure is None or not failure.retryable:
                break
            backoff = min(p.max_retry_delay_seconds, 2 ** (number - 1) + random.random())
            self.next_call = max(self.next_call, self.clock() + max(backoff, retry_delay))
        return GenerativeObservation(
            id=f"{condition.sample_id}-{condition.kind}-r{replicate}",
            sample_id=condition.sample_id,
            condition=condition.kind,
            replicate=replicate,
            request_sha256=fingerprint,
            attempts=attempts,
            response=response,
            normalized=normalize(response, condition.choices) if response else None,
            failure=failure,
        )


def report(
    output: Path, conditions: list[SceneCondition], observations: list[GenerativeObservation]
) -> dict:
    manifest = json.loads((output / "run.json").read_bytes())
    config = MultimodalConfig.model_validate(manifest["config"])
    planned = plan(config, conditions)
    expected_ids = {f"{c.sample_id}-{c.kind}-r{r}" for c, r in planned}
    observed_ids = {o.id for o in observations}
    if not observed_ids <= expected_ids:
        raise ValueError("Observation outside recorded execution plan")
    if (
        manifest["status"] in {"completed", "completed_with_errors"}
        and observed_ids != expected_ids
    ):
        raise ValueError("Completed run has missing observation artifacts")
    # Missing requests in an interrupted run remain in denominators. These are
    # derived execution states, not invented model responses or persisted attempts.
    observations = list(observations)
    for condition, replicate in planned:
        identity = f"{condition.sample_id}-{condition.kind}-r{replicate}"
        if identity not in observed_ids:
            observations.append(
                GenerativeObservation(
                    id=identity,
                    sample_id=condition.sample_id,
                    condition=condition.kind,
                    replicate=replicate,
                    request_sha256="unattempted",
                    attempts=[],
                    failure=RequestFailure(code="not_executed"),
                )
            )
    metrics = summarize(conditions, observations)
    atomic_write(output / "metrics.json", json_bytes(metrics))
    annotations = {(c.sample_id, c.kind): c for c in conditions}
    rows = []
    for o in observations:
        c = annotations[o.sample_id, o.condition]
        image = (
            f'<img width="128" src="{html.escape(c.image, quote=True)}" alt="Synthetic condition">'
            if c.image
            else "No image supplied"
        )
        outcome = (
            o.normalized.status if o.normalized else o.failure.code if o.failure else "missing"
        )
        text = o.response.text if o.response else ""
        evidence = "Legacy M2 annotation"
        if c.intervention:
            d = c.intervention
            evidence = html.escape(
                f"{d.status}; answerable={c.answerable}; area={d.area_fraction:.4f}; intended/changed={c.intended_pixels}/{c.changed_pixels}; matched to={d.matched_to}; pair={d.pair_id}. {d.rationale}"
            )
            evidence += f'<br><a href="{html.escape(d.support, quote=True)}">Intended mask</a> / <a href="{html.escape(d.changed_support, quote=True)}">Changed mask</a>'
        rows.append(
            f"<tr><td>{html.escape(o.id)}</td><td>{image}</td><td>{evidence}</td><td>{html.escape(c.expected or ('uncertain' if c.answerable is None else 'unknown'))}</td>"
            f"<td>{html.escape(outcome)}</td><td><pre>{html.escape(text)}</pre></td></tr>"
        )
    metric_rows = "".join(
        f"<tr><td>{html.escape(m['id'])}</td><td>{m['numerator']}/{m['denominator']}</td>"
        f"<td>{m['value'] if m['value'] is not None else 'Unavailable'}</td></tr>"
        for m in metrics["primary"]["metrics"]
    )
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; img-src &#39;self&#39;; style-src &#39;unsafe-inline&#39;">'
        "<title>XAI-Vision — M2 evidence</title><style>body{font:16px system-ui;margin:2rem auto;max-width:1100px;padding:1rem;color:#17243a}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd3de;padding:.6rem;text-align:left}pre{white-space:pre-wrap}img{max-width:100%}</style>"
        "<h1>Multimodal visual evidence</h1><p>Synthetic engine validation, not real-world reliability or internal reasoning. "
        "Primary metrics use replicate 0; fresh repetitions, task/split/condition populations are in metrics.json. "
        "No confidence intervals or general model ranking are claimed.</p>"
        "<table><tr><th>Metric</th><th>Numerator / denominator</th><th>Value</th></tr>"
        + metric_rows
        + "</table>"
        + "<p>Provider / model / run status: "
        + html.escape(f"{config.model.provider} / {config.model.model} / {manifest['status']}")
        + (
            ". Deterministic fixture, not a learned model."
            if config.model.provider == "mock"
            else ". Live provider observations; inspect failures separately."
        )
        + "</p>"
        + (
            "<h2>Area strata</h2><p>Fixed intended-support fractions; uncertain answerability excluded from accuracy/abstention metrics.</p><pre>"
            + html.escape(json.dumps(metrics.get("by_area", {}), indent=2))
            + "</pre>"
            if "by_area" in metrics
            else ""
        )
        + "<h2>Observations</h2><table><tr><th>Identity</th><th>Input</th><th>Evidence</th><th>Expected</th><th>Outcome</th><th>Raw text</th></tr>"
        + "".join(rows)
        + "</table></html>"
    )
    atomic_write(output / "report.html", page.encode())
    return metrics


def run_multimodal(
    config: MultimodalConfig,
    adapter: GenerativeAdapter,
    output: Path,
    cancelled: Event | None = None,
) -> Path:
    if config.model.provider != "mock" and not config.policy.allow_external:
        raise ValueError("External image transmission requires allow_external")
    conditions, images = protocol_scenes(config)
    planned = plan(config, conditions)
    output.mkdir(parents=True, exist_ok=False)
    started = now()
    observations: list[GenerativeObservation] = []
    executor = Executor(config, adapter, cancelled or Event())
    manifest: dict = {
        "schema_version": "1.0",
        "run_id": str(uuid4()),
        "status": "running",
        "started_at": started,
        "config": config.model_dump(mode="json"),
        "adapter": adapter.describe(),
        "code": code_identity(Path.cwd()),
        "environment": {
            "python": platform.python_version(),
            **{
                n: importlib.metadata.version(n)
                for n in ("xai-vision", "pillow", "numpy", "pydantic")
            },
        },
        "estimate": estimate(config),
        "source": "CC0-1.0; XAI-Vision deterministic synthetic geometry",
        "image_preparation": "RGB 256x256 PNG; no resize; half-open canonical pixel boxes",
        "limitations": "Fixed simple scenes; held-out layouts not real-data generalization; no cache/resume",
    }
    atomic_write(output / "run.json", json_bytes(manifest))
    try:
        for name, content in images.items():
            atomic_write(output / name, content)
        dataset = {
            "schema_version": "1.0",
            "protocol": config.protocol,
            "conditions": [c.model_dump(mode="json") for c in conditions],
        }
        atomic_write(output / "dataset.json", json_bytes(dataset))
        manifest["dataset_sha256"] = hashlib.sha256(json_bytes(dataset)).hexdigest()
        atomic_write(
            output / "plan.json",
            json_bytes(
                {
                    "observations": [
                        {"sample_id": c.sample_id, "condition": c.kind, "replicate": r}
                        for c, r in planned
                    ]
                }
            ),
        )
        for condition, replicate in planned:
            observation = executor.execute(
                condition, replicate, images[condition.image] if condition.image else None
            )
            observations.append(observation)
            # Each observation is durable before any aggregate/report is computed.
            atomic_write(
                output / "observations" / f"{observation.id}.json",
                json_bytes(observation.model_dump(mode="json")),
            )
        manifest["status"] = (
            "completed_with_errors" if any(o.failure for o in observations) else "completed"
        )
    except BaseException:
        manifest["status"] = "interrupted_or_failed"
        raise
    finally:
        adapter.close()
        manifest.update(
            finished_at=now(),
            attempted_requests=executor.requests,
            reserved_usd=executor.reserved,
            actual_cost_usd=None,
            observed=len(observations),
        )
        atomic_write(output / "run.json", json_bytes(manifest))
        report(output, conditions, observations)
    return output


def recompute(output: Path) -> dict:
    dataset = json.loads((output / "dataset.json").read_bytes())
    manifest = json.loads((output / "run.json").read_bytes())
    if (
        hashlib.sha256((output / "dataset.json").read_bytes()).hexdigest()
        != manifest["dataset_sha256"]
    ):
        raise ValueError("Dataset checksum mismatch")
    if manifest.get("schema_version") != "1.0" or dataset.get("schema_version") != "1.0":
        raise ValueError("Unsupported multimodal artifact version")
    conditions = [SceneCondition.model_validate(c) for c in dataset["conditions"]]
    for condition in conditions:
        if condition.image:
            source = safe_child(output, condition.image)
            if hashlib.sha256(source.read_bytes()).hexdigest() != condition.image_sha256:
                raise ValueError("Condition image checksum mismatch")
        if condition.intervention:
            details = condition.intervention
            for name, checksum in (
                (details.support, details.support_sha256),
                (details.changed_support, details.changed_support_sha256),
                (details.evidence_support, details.evidence_support_sha256),
            ):
                if hashlib.sha256(safe_child(output, name).read_bytes()).hexdigest() != checksum:
                    raise ValueError("Support mask checksum mismatch")
    observations = [
        GenerativeObservation.model_validate_json(p.read_bytes())
        for p in sorted((output / "observations").glob("*.json"))
    ]
    return report(output, conditions, observations)
