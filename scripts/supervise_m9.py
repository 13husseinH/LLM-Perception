"""Supervise one M9 provider run under the frozen rules in docs/m9-protocol.md.

  python -I scripts/supervise_m9.py preflight --provider gemini [--list-models]
  python -I scripts/supervise_m9.py run --worktree <wt> --provider gemini \
      --database <journal> --log <log.jsonl> [--live] [--resume]

The M8 supervisor's journal reader, failure classes, operational-failure test, preflight and
log format are reused unchanged from ``supervise_m8.py``. M9 differs in four ways:
- the journal must record prompt version ``answer-first-1.0`` and, for live providers,
  15-second request spacing;
- the runner is launched with ``--prompt-version answer-first-1.0`` and, for live providers,
  ``--interval-seconds 15``;
- a run has at most two sessions. Session boundaries are replayed from the committed journal:
  the first session ends at its first resumable stop (the operational-failure rule, the
  150-minute deadline or three consecutive rate limits), and any later attempt belongs to the
  resumed session;
- ``--resume`` is the owner-authorized single resume. It is refused before 24 hours have
  passed since the stop, and when the installed environment differs from the journal's.
  The resumed session has its own deadline, failure window and rate-limit count, and its
  first operational-failure trigger stops the provider with no pause.

Only ``preflight --list-models`` contacts a provider, with one ``GET /models``. ``run``
without ``--live`` uses the mock provider as an offline rehearsal. Raw model text is never
printed or logged.
"""

import argparse
import importlib.util
import json
import platform
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


def _m8():
    path = Path(__file__).with_name("supervise_m8.py")
    spec = importlib.util.spec_from_file_location("supervise_m8", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m8 = _m8()

# Unchanged from M8.
EXPECTED_MODEL = m8.EXPECTED_MODEL
REASONING_EFFORT = m8.REASONING_EFFORT
MANIFEST_SHA256 = m8.MANIFEST_SHA256
MAX_COMPLETION_TOKENS = m8.MAX_COMPLETION_TOKENS
TIMEOUT_SECONDS = m8.TIMEOUT_SECONDS
PLANNED = m8.PLANNED
MAX_ATTEMPTS = m8.MAX_ATTEMPTS
DEADLINE_SECONDS = m8.DEADLINE_SECONDS
PAUSE_SECONDS = m8.PAUSE_SECONDS
RATE_LIMIT_STOP = m8.RATE_LIMIT_STOP
KNOWN_CODES = m8.KNOWN_CODES
PROVIDER, BOTH = m8.PROVIDER, m8.BOTH
IntegrityError = m8.IntegrityError
read_journal = m8.read_journal
failure_code = m8.failure_code
is_operational = m8.is_operational
operational_trigger = m8.operational_trigger
describe = m8.describe
utc = m8.utc
preflight = m8.preflight

# M9.
PROMPT_VERSION = "answer-first-1.0"
INTERVAL_SECONDS = 15
RESUME_DELAY_SECONDS = 24 * 3600
RATE_LIMITS = "three consecutive rate limits"
DEADLINE = "150-minute deadline reached"
SECOND_TRIGGER = "second operational-failure trigger"
RESUMED_TRIGGER = "operational-failure trigger in the resumed session"
RECORDED_PACKAGES = ("pillow", "pydantic", "xai-vision")


def expected_prompt() -> str:
    from xai_vision.benchmark import PROMPT_INSTRUCTIONS

    manifest = json.loads(
        (Path(__file__).resolve().parents[1] / "benchmarks/cma-vessel-v1/manifest.json").read_text(
            encoding="utf-8"
        )
    )
    return f"{manifest['question']} {PROMPT_INSTRUCTIONS[PROMPT_VERSION]}"


def settings_problem(provider: str, run: dict) -> str | None:
    """Compare the journal's recorded settings with the M9 protocol. None when they match."""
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
    if protocol.get("prompt_version") != PROMPT_VERSION:
        return f"prompt version is {protocol.get('prompt_version')!r}, not {PROMPT_VERSION!r}"
    if protocol.get("prompt") != expected_prompt():
        return "prompt text differs from answer-first-1.0"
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


def trailing_rate_limits(attempts: list[dict]) -> int:
    count = 0
    for r in reversed(attempts):
        if failure_code(r) != "rate_limit":
            break
        count += 1
    return count


def trigger_points(attempts: list[dict]) -> list[int]:
    """Attempt counts within one session after which the operational-failure rule fired.

    Within a session the window is never reset, including across the first session's pause.
    """
    return [n for n in range(1, len(attempts) + 1) if operational_trigger(attempts[:n])]


def rule_stop(session: list[dict], resumed: bool) -> str | None:
    """The stop the attempts so far in one session trigger, ignoring the deadline."""
    if trailing_rate_limits(session) >= RATE_LIMIT_STOP:
        return RATE_LIMITS
    triggers = trigger_points(session)
    if resumed and triggers:
        return RESUMED_TRIGGER
    if len(triggers) >= 2:
        return SECOND_TRIGGER
    return None


def replay(session: list[dict], resumed: bool) -> tuple[int, str | None, float | None]:
    """Replay one session: (attempts inside it, its stop reason, the stop time).

    Attempts after the stop are not part of the session.
    """
    if not session:
        return 0, None, None
    deadline = session[0]["started_at"] + DEADLINE_SECONDS
    for n in range(1, len(session) + 1):
        if session[n - 1]["started_at"] >= deadline:
            return n - 1, DEADLINE, max(deadline, session[n - 2]["finished_at"])
        reason = rule_stop(session[:n], resumed)
        if reason:
            return n, reason, session[n - 1]["finished_at"]
    return len(session), None, None


def split_sessions(attempts: list[dict]) -> list[dict]:
    """Session records replayed from the committed attempts, in start order."""
    count, reason, stopped = replay(attempts, resumed=False)
    sessions = [dict(attempts=attempts[:count], stop=reason, stopped_at=stopped)]
    rest = attempts[count:]
    if rest:
        count2, reason2, stopped2 = replay(rest, resumed=True)
        sessions.append(dict(attempts=rest[:count2], stop=reason2, stopped_at=stopped2))
        if count2 < len(rest):
            sessions.append(dict(attempts=rest[count2:], stop=None, stopped_at=None))
    return sessions


def session_info(sessions: list[dict]) -> list[dict]:
    return [
        dict(
            session=i + 1,
            attempts=len(s["attempts"]),
            first_start_utc=utc(s["attempts"][0]["started_at"]) if s["attempts"] else None,
            last_finish_utc=utc(max(r["finished_at"] for r in s["attempts"]))
            if s["attempts"]
            else None,
            stop=s["stop"],
            stopped_at_utc=utc(s["stopped_at"]) if s["stopped_at"] else None,
        )
        for i, s in enumerate(sessions)
    ]


def final_checks(
    provider: str, run: dict, rows: list[dict], attempts: list[dict]
) -> tuple[str, str] | None:
    """Stops that apply to the whole journal, as in M8. None when none applies."""
    problem = settings_problem(provider, run)
    if problem:
        return f"integrity: {problem}", BOTH
    if len(rows) != PLANNED:
        return f"integrity: planned count is {len(rows)}, not {PLANNED}", BOTH
    if len(attempts) > MAX_ATTEMPTS:
        return "more than 100 attempts", PROVIDER
    if any(r["state"] == "claimed" for r in rows):
        return "an unresolved claimed case", PROVIDER
    for r in attempts:
        code = failure_code(r)
        if r["state"] in {"failed", "uncertain"} and code not in KNOWN_CODES:
            return f"integrity: unexpected failure code {code!r}", BOTH
        response = r.get("response")
        if response and response.get("returned_model") != EXPECTED_MODEL[provider]:
            return f"model mismatch: returned {response.get('returned_model')!r}", PROVIDER
        if code == "authentication":
            return "authentication, permission or billing error", PROVIDER
        if code == "invalid_request":
            return "invalid_request failure (possible billing refusal)", PROVIDER
    return None


def assess(
    provider: str, run: dict, rows: list[dict], progress: dict, now: float, resume: bool = False
) -> tuple[str | None, str | None, float | None, dict]:
    """Return (stop reason, stop scope, wait-until time, info) from the committed journal.

    ``resume`` is the owner's authorization for the single resumed session.
    """
    attempts = sorted((r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"])
    pending = sum(r["state"] == "pending" for r in rows)
    info: dict = dict(attempted=len(attempts), pending=pending, planned=len(rows))
    final = final_checks(provider, run, rows, attempts)
    if final:
        return final[0], final[1], None, info
    sessions = split_sessions(attempts)
    info["sessions"] = session_info(sessions)
    if len(sessions) > 2:
        return "integrity: a request was sent after the resumed session stopped", BOTH, None, info
    first = sessions[0]
    if len(sessions) == 1 and first["stop"] is None and first["attempts"]:
        # A first session that reached its deadline with no later attempt has stopped.
        deadline = first["attempts"][0]["started_at"] + DEADLINE_SECONDS
        if now >= deadline:
            last = max(r["finished_at"] for r in first["attempts"])
            first = dict(first, stop=DEADLINE, stopped_at=max(deadline, last))
            sessions = [first]
            info["sessions"] = session_info(sessions)
    if len(sessions) == 2 and sessions[1]["attempts"]:
        resumed_start = sessions[1]["attempts"][0]["started_at"]
        if resumed_start < first["stopped_at"] + RESUME_DELAY_SECONDS:
            return (
                "integrity: the resumed session started within 24 hours of the stop",
                BOTH,
                None,
                info,
            )
    pause_problem = pause_violation(first["attempts"])
    if pause_problem:
        return pause_problem, BOTH, None, info
    if pending == 0:
        return "finished", None, None, info
    if len(sessions) == 2:
        if sessions[1]["stop"]:
            return f"{sessions[1]['stop']} (final)", PROVIDER, None, info
        if not resume:
            return (
                "the resumed session needs the owner's --resume authorization",
                PROVIDER,
                None,
                info,
            )
        return active(sessions[1]["attempts"], progress, now, resumed=True, info=info)
    if first["stop"]:
        info["resumable"] = True
        if not resume:
            return first["stop"], PROVIDER, None, info
        allowed = first["stopped_at"] + RESUME_DELAY_SECONDS
        if now < allowed:
            return f"resume refused: not allowed before {utc(allowed)}", PROVIDER, None, info
        info["resumed"] = True
        return None, None, None, info
    if resume:
        return "resume refused: the first session has not stopped", PROVIDER, None, info
    return active(first["attempts"], progress, now, resumed=False, info=info)


def pause_violation(session: list[dict]) -> str | None:
    triggers = trigger_points(session)
    if triggers and triggers[0] < len(session):
        pause_end = session[triggers[0] - 1]["finished_at"] + PAUSE_SECONDS
        if session[triggers[0]]["started_at"] < pause_end:
            return "integrity: a request started during the 30-minute pause"
    return None


def active(
    session: list[dict], progress: dict, now: float, resumed: bool, info: dict
) -> tuple[str | None, str | None, float | None, dict]:
    """Admission decision inside a session that hasn't stopped."""
    info["trailing_rate_limits"] = trailing_rate_limits(session)
    triggers = trigger_points(session)
    info["operational_triggers_after_attempts"] = triggers
    if not session:
        return None, None, None, info
    deadline = session[0]["started_at"] + DEADLINE_SECONDS
    info["deadline_utc"] = utc(deadline)
    if now >= deadline:
        return DEADLINE + (" (final)" if resumed else ""), PROVIDER, None, info
    wait_until = None
    if triggers and not resumed and triggers[0] == len(session):
        pause_end = session[-1]["finished_at"] + PAUSE_SECONDS
        info["pause_until_utc"] = utc(pause_end)
        if now < pause_end:
            wait_until = pause_end
    cooldown = progress.get("next_allowed", 0)
    if cooldown > deadline:
        wait_until = max(wait_until or 0, cooldown)
    if wait_until is not None:
        wait_until = min(wait_until, deadline)
        if wait_until <= now:
            wait_until = None
    return None, None, wait_until, info


def environment_problem(run: dict) -> str | None:
    """The interpreter and the packages the journal recorded must be the ones installed."""
    if run.get("python") != platform.python_version():
        return f"Python {platform.python_version()} differs from the journal's {run.get('python')}"
    for name, recorded in (run.get("packages") or {}).items():
        try:
            installed = version(name)
        except PackageNotFoundError:
            installed = None
        if installed != recorded:
            return f"{name} {installed} differs from the journal's {recorded}"
    return None


def runner_command(worktree: Path, database: Path, provider: str, max_new: int) -> list[str]:
    command = m8.runner_command(worktree, database, provider, max_new)
    command += ["--prompt-version", PROMPT_VERSION]
    if provider != "mock":
        command += ["--interval-seconds", str(INTERVAL_SECONDS)]
    return command


def supervise(
    worktree: Path,
    provider: str,
    database: Path,
    log: Path,
    max_admissions: int = MAX_ATTEMPTS,
    resume: bool = False,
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
        if resume and not database.exists():
            reason, scope = "resume refused: no journal to resume", PROVIDER
        elif not database.exists():
            # Create the journal without sending anything, then verify its settings.
            reason = call(0, 120)
            scope = PROVIDER if reason else None
        if reason is None and resume:
            run, _, _ = read_journal(database)
            problem = environment_problem(run)
            if problem:
                reason, scope = f"resume refused: {problem}", PROVIDER
        if reason is None:
            record(dict(event="session", resume=resume, started_utc=utc(clock())))
        while reason is None:
            run, progress, rows = read_journal(database)
            reason, scope, wait_until, info = assess(provider, run, rows, progress, clock(), resume)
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
        if database.exists():
            run, progress, rows = read_journal(database)
            summary.update(assess(provider, run, rows, progress, clock(), resume)[3])
    except (IntegrityError, sqlite3.Error) as exc:
        summary["journal_unreadable"] = str(exc)
    record(dict(summary=summary))
    return summary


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
    session.add_argument(
        "--resume",
        action="store_true",
        help="The owner-authorized single resume after a resumable stop",
    )
    session.add_argument("--max-admissions", type=int, default=MAX_ATTEMPTS)
    a = parser.parse_args()
    if a.command == "preflight":
        result = preflight(a.provider, a.list_models)
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    provider = a.provider if a.live else "mock"
    summary = supervise(a.worktree, provider, a.database, a.log, a.max_admissions, a.resume)
    return 0 if summary["stop_reason"] == "finished" else 2


if __name__ == "__main__":
    sys.exit(main())
