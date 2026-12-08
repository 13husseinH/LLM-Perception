"""One durable attempt per observation, including ambiguous remote completion."""

import math
import platform
import time
from collections import Counter
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from xai_vision.benchmark import canonical_json, digest, load_benchmark, request_plan
from xai_vision.benchmark_state import get_meta, journal, save_case, set_meta, snapshot
from xai_vision.generative_adapters import GenerativeAdapter, ProviderError
from xai_vision.generative_metrics import normalize
from xai_vision.storage import code_identity


def execute(
    manifest_path: Path,
    database: Path,
    adapter: GenerativeAdapter,
    *,
    replicate: int = 0,
    free_tier_confirmed: bool = False,
    max_new: int = 100,
    cancelled: Callable[[], bool] = lambda: False,
    mock_interval_seconds: float = 0,
    on_commit: Callable[[], None] | None = None,
    timeout_seconds: float = 30,
    prompt_version: str | None = None,
    interval_seconds: float | None = None,
) -> dict:
    manifest, views = load_benchmark(manifest_path)
    profile = adapter.describe()
    external = profile["provider"] != "mock"
    if external and (
        profile["provider"] not in {"gemini", "groq"} or not free_tier_confirmed or replicate
    ):
        raise ValueError("Live M5 requires the confirmed free-tier profile and primary replicate")
    if not 0 <= replicate <= 999 or not 0 <= max_new <= 100:
        raise ValueError("Invalid replicate or request limit")
    protocol, plan = request_plan(manifest, profile, replicate, prompt_version)
    if not 0 <= mock_interval_seconds <= 1 or (external and mock_interval_seconds):
        raise ValueError("Invalid local fixture pacing")
    if not 1 <= timeout_seconds <= 120:
        raise ValueError("Request timeout must be between 1 and 120 seconds")
    if float(timeout_seconds).is_integer():
        # Record 30 and 30.0 identically, so existing journals resume.
        timeout_seconds = int(timeout_seconds)
    if interval_seconds is None:
        interval: float = 6 if external else mock_interval_seconds
    elif not external:
        raise ValueError("Request spacing applies to live providers; the mock uses fixture pacing")
    elif not 6 <= interval_seconds <= 60:
        raise ValueError("Request spacing must be between 6 and 60 seconds")
    else:
        # Record 15 and 15.0 identically, like the timeout.
        interval = (
            int(interval_seconds) if float(interval_seconds).is_integer() else interval_seconds
        )
    settings = dict(
        protocol=protocol,
        profile=profile,
        timeout_seconds=timeout_seconds,
        interval_seconds=interval,
        max_requests=100,
        max_attempts=1,
        concurrency=1,
        max_spend_usd=0,
        free_tier_confirmed=free_tier_confirmed,
    )
    with journal(database) as db:
        code = code_identity(manifest_path.parent)
        if not db.execute("SELECT 1 FROM meta LIMIT 1").fetchone():
            if db.execute("SELECT 1 FROM cases LIMIT 1").fetchone():
                raise ValueError("Orphaned benchmark records")
            with db:
                for case in plan:
                    save_case(db, dict(plan=case, state="pending"))
                set_meta(
                    db,
                    "run",
                    dict(
                        settings=settings,
                        plan_sha256=digest(
                            canonical_json(sorted(plan, key=lambda r: r["id"])).encode()
                        ),
                        code=code,
                        started_at=time.time(),
                        python=platform.python_version(),
                        packages={
                            name: version(name) for name in ("pillow", "pydantic", "xai-vision")
                        },
                    ),
                )
                set_meta(db, "progress", dict(status="ready", next_allowed=0.0))
        meta, rows = snapshot(db)
        if settings != meta["settings"]:
            raise ValueError("Run settings changed; cached observations are incompatible")
        if (
            any(r["state"] == "pending" for r in rows)
            and code["source_sha256"] != meta["code"]["source_sha256"]
        ):
            raise ValueError("Execution code changed; resume with the recorded runner")
        indexed = {row["plan"]["id"]: row for row in rows}
        progress = get_meta(db, "progress")
        sent = 0
        try:
            for case in plan:
                row = indexed[case["id"]]
                if row["state"] == "claimed":
                    with db:
                        row.update(
                            state="uncertain",
                            failure={"code": "interrupted", "uncertain_completion": True},
                        )
                        save_case(db, row)
                if row["state"] != "pending":
                    continue
                if sent >= max_new or cancelled():
                    progress["status"] = "paused" if sent >= max_new else "cancelled"
                    break
                while time.time() < progress["next_allowed"]:
                    remaining = progress["next_allowed"] - time.time()
                    if cancelled():
                        raise KeyboardInterrupt
                    time.sleep(max(0, min(1, remaining)))
                started = time.time()
                with db:
                    row.update(state="claimed", attempt_id=str(uuid4()), started_at=started)
                    save_case(db, row)
                    progress.update(status="running", next_allowed=started + interval)
                    set_meta(db, "progress", progress)
                delay = 0.0
                try:
                    response = adapter.infer(
                        protocol["prompt"],
                        views[case["sample_id"]] if case["image_sha256"] else None,
                        timeout_seconds,
                    )
                    row.update(
                        state="responded",
                        response=response.model_dump(mode="json"),
                        normalized=normalize(response, ["yes", "no"]).model_dump(mode="json"),
                    )
                except ProviderError as exc:
                    delay = exc.retry_after
                    if not math.isfinite(delay):
                        delay = 86400.0
                    row.update(
                        state="uncertain" if exc.failure.uncertain_completion else "failed",
                        failure=exc.failure.model_dump(mode="json"),
                        retry_after_seconds=delay,
                    )
                row["finished_at"] = time.time()
                with db:
                    progress["next_allowed"] = max(
                        progress["next_allowed"], row["finished_at"] + delay
                    )
                    save_case(db, row)
                    set_meta(db, "progress", progress)
                sent += 1
                if on_commit is not None:
                    on_commit()
            else:
                progress["status"] = "finished"
        except KeyboardInterrupt:
            progress["status"] = "cancelled"
            raise
        finally:
            with db:
                set_meta(db, "progress", progress)
        return dict(
            status=progress["status"],
            new_attempts=sent,
            planned=len(plan),
            states=dict(Counter(r["state"] for r in rows)),
        )
