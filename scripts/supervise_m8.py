"""Supervise one M8 provider run under the frozen rules in docs/m8-protocol.md.

Two subcommands, both run with the clean-checkout interpreter:

  python -I scripts/supervise_m8.py preflight --provider gemini [--list-models]
  python -I scripts/supervise_m8.py run --worktree <wt> --provider gemini \
      --database <journal> --log <log.jsonl> [--live]

``preflight`` builds the benchmark adapter exactly as the CLI does and checks the model ID,
the 512-token limit and zero retries on the live client objects. Only ``--list-models`` contacts
the provider, with one ``GET /models``; nothing in this script sends an inference request itself.

``run`` admits one request at a time through the installed CLI (``--max-new 1``), reads the
committed outcome read-only, and applies every protocol stop rule before admitting the next.
Without ``--live`` it uses the mock provider, as an offline rehearsal. The journal is created
with ``--max-new 0`` first, so its recorded settings are verified before any request is sent.
Raw model text is never printed or logged.
"""

import argparse
import json
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

EXPECTED_MODEL = {
    "gemini": "gemini-3.1-flash-lite",
    "groq": "qwen/qwen3.8-27b",
    "mock": "mock-abstain",
}
REASONING_EFFORT = {"gemini": "minimal", "groq": "none"}
MANIFEST_SHA256 = "4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b"
MAX_COMPLETION_TOKENS = 512
TIMEOUT_SECONDS = 60
INTERVAL_SECONDS = 6
PLANNED = 100
MAX_ATTEMPTS = 100
DEADLINE_SECONDS = 150 * 60
PAUSE_SECONDS = 30 * 60
WINDOW = 20
WINDOW_TRIGGER = 8
CONSECUTIVE_TRIGGER = 5
RATE_LIMIT_STOP = 3
# Protocol "operational failures": server errors, timeouts, transport failures and malformed
# responses. ``resource`` is the client's rejection of an over-long response body, a malformed
# response in protocol terms. Uncertain completions count whatever their code.
OPERATIONAL_CODES = frozenset({"server", "timeout", "transport", "malformed", "resource"})
STOP_CODES = frozenset({"authentication", "invalid_request"})
KNOWN_CODES = OPERATIONAL_CODES | STOP_CODES | {"rate_limit", "interrupted"}

PROVIDER = "provider"  # stop this provider
BOTH = "both"  # stop both providers


def read_journal(path: Path) -> tuple[dict, dict, list[dict]]:
    """Read-only, checksum-verified view of the journal; never takes the writer lock."""
    from xai_vision.benchmark import canonical_json, digest

    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        meta = {}
        for key, raw in con.execute("SELECT key, value FROM meta"):
            value, checksum = json.loads(raw)
            if digest(canonical_json(value).encode()) != checksum:
                raise IntegrityError(f"metadata checksum mismatch for {key}")
            meta[key] = value
        rows = []
        for raw, checksum in con.execute("SELECT record, checksum FROM cases"):
            if digest(raw.encode()) != checksum:
                raise IntegrityError("case checksum mismatch")
            rows.append(json.loads(raw))
    finally:
        con.close()
    return meta.get("run", {}), meta.get("progress", {}), rows


class IntegrityError(Exception):
    """A journal discrepancy: stops both providers."""


def settings_problem(provider: str, run: dict) -> str | None:
    """Compare the journal's recorded settings with the protocol. None when they match."""
    settings = run.get("settings") or {}
    protocol = settings.get("protocol") or {}
    profile = settings.get("profile") or {}
    expected = dict(
        timeout_seconds=TIMEOUT_SECONDS,
        interval_seconds=INTERVAL_SECONDS if provider != "mock" else 0,
        max_requests=MAX_ATTEMPTS,
        max_attempts=1,
        concurrency=1,
        max_spend_usd=0,
        free_tier_confirmed=provider != "mock",
    )
    for key, value in expected.items():
        if settings.get(key) != value:
            return f"setting {key} is {settings.get(key)!r}, protocol requires {value!r}"
    if protocol.get("manifest_sha256") != MANIFEST_SHA256:
        return "manifest SHA-256 differs from the protocol"
    if protocol.get("replicate") != 0:
        return "replicate is not 0"
    if profile.get("provider") != provider or profile.get("model") != EXPECTED_MODEL[provider]:
        return f"requested model {profile.get('model')!r} differs from the protocol"
    if provider != "mock":
        generation = profile.get("settings") or {}
        if generation.get("max_completion_tokens") != MAX_COMPLETION_TOKENS:
            return f"completion-token limit is {generation.get('max_completion_tokens')!r}, not 512"
        if generation.get("temperature") != 0:
            return "temperature is not 0"
        if profile.get("sdk_retries") != 0:
            return "SDK retries are not zero"
        if profile.get("reasoning_effort") != REASONING_EFFORT[provider]:
            return f"reasoning effort is {profile.get('reasoning_effort')!r}"
    return None


def failure_code(row: dict) -> str | None:
    return (row.get("failure") or {}).get("code")


def is_operational(row: dict) -> bool:
    return row["state"] == "uncertain" or failure_code(row) in OPERATIONAL_CODES


def operational_trigger(attempts: list[dict]) -> bool:
    """8 or more of the last 20 attempts, or the last 5 consecutive, are operational failures."""
    window = attempts[-WINDOW:]
    if sum(map(is_operational, window)) >= WINDOW_TRIGGER:
        return True
    tail = attempts[-CONSECUTIVE_TRIGGER:]
    return len(tail) == CONSECUTIVE_TRIGGER and all(map(is_operational, tail))


def trigger_points(attempts: list[dict]) -> list[int]:
    """Attempt counts after which the operational-failure rule fired, replayed from the journal.

    The rule is checked after each committed attempt over the attempts made so far. The
    protocol doesn't reset its window after a pause, so none is reset here.
    """
    return [n for n in range(1, len(attempts) + 1) if operational_trigger(attempts[:n])]


def assess(
    provider: str, run: dict, rows: list[dict], progress: dict, now: float
) -> tuple[str | None, str | None, float | None, dict]:
    """Return (stop reason, stop scope, wait-until time, info) from the committed journal.

    A stop reason ends the session. Otherwise a wait-until time means no request may be
    admitted before it; None means the next request may be admitted.
    """
    attempts = sorted((r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"])
    pending = sum(r["state"] == "pending" for r in rows)
    info: dict = dict(attempted=len(attempts), pending=pending, planned=len(rows))
    problem = settings_problem(provider, run)
    if problem:
        return f"integrity: {problem}", BOTH, None, info
    if len(rows) != PLANNED:
        return f"integrity: planned count is {len(rows)}, not {PLANNED}", BOTH, None, info
    if len(attempts) > MAX_ATTEMPTS:
        return "more than 100 attempts", PROVIDER, None, info
    if any(r["state"] == "claimed" for r in rows):
        return "an unresolved claimed case", PROVIDER, None, info
    for r in attempts:
        code = failure_code(r)
        if r["state"] in {"failed", "uncertain"} and code not in KNOWN_CODES:
            return f"integrity: unexpected failure code {code!r}", BOTH, None, info
        response = r.get("response")
        if response and response.get("returned_model") != EXPECTED_MODEL[provider]:
            return (
                f"model mismatch: returned {response.get('returned_model')!r}",
                PROVIDER,
                None,
                info,
            )
        if code == "authentication":
            return "authentication, permission or billing error", PROVIDER, None, info
        if code == "invalid_request":
            # The journal keeps only the typed code; a billing refusal can't be ruled out.
            return "invalid_request failure (possible billing refusal)", PROVIDER, None, info
    trailing = 0
    for r in reversed(attempts):
        if failure_code(r) != "rate_limit":
            break
        trailing += 1
    info["trailing_rate_limits"] = trailing
    if trailing >= RATE_LIMIT_STOP:
        return "three consecutive rate limits", PROVIDER, None, info
    triggers = trigger_points(attempts)
    info["operational_triggers_after_attempts"] = triggers
    if len(triggers) >= 2:
        return "second operational-failure trigger", PROVIDER, None, info
    if pending == 0:
        return "finished", None, None, info
    if not attempts:
        return None, None, None, info
    deadline = attempts[0]["started_at"] + DEADLINE_SECONDS
    info["deadline_utc"] = utc(deadline)
    if now >= deadline:
        return "150-minute deadline reached", PROVIDER, None, info
    wait_until = None
    if triggers:
        point = triggers[0]
        pause_end = attempts[point - 1]["finished_at"] + PAUSE_SECONDS
        info["pause_until_utc"] = utc(pause_end)
        if point < len(attempts):
            if attempts[point]["started_at"] < pause_end:
                return "integrity: a request started during the 30-minute pause", BOTH, None, info
        elif now < pause_end:
            wait_until = pause_end
    cooldown = progress.get("next_allowed", 0)
    if cooldown > deadline:
        # The runner would wait past the deadline; wait here instead and stop at the deadline.
        wait_until = max(wait_until or 0, cooldown)
    if wait_until is not None:
        # Interrupt any outstanding wait at the deadline.
        wait_until = min(wait_until, deadline)
        if wait_until <= now:
            wait_until = None
    return None, None, wait_until, info


def utc(timestamp: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(timestamp))


def describe(row: dict, provider: str) -> dict:
    """One log line per attempt: outcome categories only, never raw text."""
    response = row.get("response") or {}
    return dict(
        case=row["plan"]["id"][:12],
        sample=row["plan"]["sample_id"],
        split=row["plan"]["split"],
        condition=row["plan"]["condition"],
        state=row["state"],
        failure=failure_code(row),
        operational=is_operational(row),
        retry_after=row.get("retry_after_seconds"),
        finish=response.get("finish_reason"),
        strict=(row.get("normalized") or {}).get("status"),
        model_ok=(response.get("returned_model") == EXPECTED_MODEL[provider]) if response else None,
        tokens=(response.get("usage") or {}).get("total_tokens"),
        started_utc=utc(row["started_at"]),
        seconds=round(row["finished_at"] - row["started_at"], 2),
    )


def runner_command(worktree: Path, database: Path, provider: str, max_new: int) -> list[str]:
    command = [
        sys.executable,
        "-m",
        "xai_vision.cli",
        "benchmark",
        "--manifest",
        str(worktree / "benchmarks" / "cma-vessel-v1" / "manifest.json"),
        "--database",
        str(database),
        "--provider",
        provider,
        "--max-new",
        str(max_new),
        "--max-completion-tokens",
        str(MAX_COMPLETION_TOKENS),
        "--timeout-seconds",
        str(TIMEOUT_SECONDS),
    ]
    if provider != "mock":
        command.append("--confirm-free-tier")
    return command


def supervise(
    worktree: Path,
    provider: str,
    database: Path,
    log: Path,
    max_admissions: int = MAX_ATTEMPTS,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
    launch: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> dict:
    """Admit one request at a time until a stop rule fires or the admission limit is reached."""

    def record(entry: dict) -> None:
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        print(json.dumps(entry), flush=True)

    def call(max_new: int, timeout: float) -> str | None:
        result = launch(
            runner_command(worktree, database, provider, max_new),
            cwd=worktree,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return f"runner exited {result.returncode}: {result.stderr.strip()[-300:]}"
        return None

    reason: str | None = None
    scope: str | None = None
    admissions = 0
    try:
        if not database.exists():
            # Create the journal without sending anything, then verify its settings.
            reason = call(0, 120)
            scope = PROVIDER if reason else None
        while reason is None:
            run, progress, rows = read_journal(database)
            reason, scope, wait_until, info = assess(provider, run, rows, progress, clock())
            if reason:
                break
            if wait_until is not None:
                record(dict(event="wait", until_utc=utc(wait_until), **info))
                while clock() < wait_until:
                    sleep(min(30.0, max(0.0, wait_until - clock())))
                continue
            if admissions >= max_admissions:
                reason = "supervisor admission limit for this session"
                break
            before = {r["plan"]["id"] for r in rows if r["state"] != "pending"}
            # Bound the runner by its own cooldown wait plus one request timeout and a margin.
            budget = max(0.0, progress.get("next_allowed", 0) - clock()) + TIMEOUT_SECONDS + 120
            reason = call(1, budget)
            admissions += 1
            if reason:
                scope = PROVIDER
                break
            _, _, rows = read_journal(database)
            new = [r for r in rows if r["state"] != "pending" and r["plan"]["id"] not in before]
            if len(new) != 1:
                reason, scope = f"integrity: expected one new attempt, found {len(new)}", BOTH
                break
            record(dict(n=len(before) + 1, **describe(new[0], provider)))
    except IntegrityError as exc:
        reason, scope = f"integrity: {exc}", BOTH
    except subprocess.TimeoutExpired:
        reason, scope = "runner exceeded its time bound", PROVIDER
    summary: dict = dict(stop_reason=reason, scope=scope)
    try:
        run, progress, rows = read_journal(database)
        summary.update(assess(provider, run, rows, progress, clock())[3])
    except (IntegrityError, sqlite3.Error) as exc:
        summary["journal_unreadable"] = str(exc)
    record(dict(summary=summary))
    return summary


def preflight(provider: str, list_models: bool) -> dict:
    """Check the adapter a run would use. Only ``list_models`` contacts the provider."""
    from xai_vision.cli import benchmark_adapter

    adapter = benchmark_adapter(provider, True, MAX_COMPLETION_TOKENS)
    try:
        payload = adapter.payload("preflight", None)
        per_request = adapter.client.with_options(timeout=TIMEOUT_SECONDS, max_retries=0)
        checks = dict(
            model_matches=adapter.describe()["model"] == EXPECTED_MODEL[provider]
            and payload["model"] == EXPECTED_MODEL[provider],
            max_completion_tokens_512=payload["max_completion_tokens"] == MAX_COMPLETION_TOKENS,
            temperature_0=payload["temperature"] == 0,
            reasoning_effort_matches=payload.get("reasoning_effort") == REASONING_EFFORT[provider],
            client_max_retries_0=adapter.client.max_retries == 0,
            request_client_max_retries_0=per_request.max_retries == 0,
            described_sdk_retries_0=adapter.describe()["sdk_retries"] == 0,
        )
        result: dict = dict(provider=provider, checks=checks)
        if list_models:
            listed = [m.id for m in adapter.client.models.list()]
            wanted = EXPECTED_MODEL[provider]
            result["models_listed"] = len(listed)
            result["model_available"] = wanted in listed or f"models/{wanted}" in listed
            result["listed_at_utc"] = utc(time.time())
        result["passed"] = all(checks.values()) and result.get("model_available", True)
        return result
    finally:
        adapter.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("preflight")
    check.add_argument("--provider", required=True, choices=("gemini", "groq"))
    check.add_argument("--list-models", action="store_true")
    session = sub.add_parser("run")
    session.add_argument("--worktree", required=True, type=Path)
    session.add_argument("--provider", required=True, choices=("gemini", "groq"))
    session.add_argument("--database", required=True, type=Path)
    session.add_argument("--log", required=True, type=Path)
    session.add_argument("--live", action="store_true")
    session.add_argument("--max-admissions", type=int, default=MAX_ATTEMPTS)
    a = parser.parse_args()
    if a.command == "preflight":
        result = preflight(a.provider, a.list_models)
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    provider = a.provider if a.live else "mock"
    summary = supervise(a.worktree, provider, a.database, a.log, a.max_admissions)
    return 0 if summary["stop_reason"] == "finished" else 2


if __name__ == "__main__":
    raise SystemExit(main())
