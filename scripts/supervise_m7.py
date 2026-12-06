"""Supervise one M7 provider run: admit one request at a time and apply the protocol stop rules.

Run with the worktree interpreter, e.g.
  python -I supervise.py --worktree <wt> --provider gemini --database <journal> [--live]
Without --live the frozen mock adapter is used (rehearsal only).
"""

import argparse
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

EXPECTED_MODEL = {
    "gemini": "gemini-3.1-flash-lite",
    "groq": "qwen/qwen3.8-27b",
    "mock": "mock-abstain",
}
DEADLINE_SECONDS = 90 * 60
MAX_ATTEMPTS = 100


def read_journal(path: Path) -> tuple[dict, dict, list[dict]]:
    """Read-only view of the journal; never takes the writer lock or migrates."""
    from xai_vision.benchmark import canonical_json, digest

    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        meta = {}
        for key, raw in con.execute("SELECT key, value FROM meta"):
            value, checksum = json.loads(raw)
            if digest(canonical_json(value).encode()) != checksum:
                raise SystemExit(f"integrity: metadata checksum mismatch for {key}")
            meta[key] = value
        rows = []
        for raw, checksum in con.execute("SELECT record, checksum FROM cases"):
            if digest(raw.encode()) != checksum:
                raise SystemExit("integrity: case checksum mismatch")
            rows.append(json.loads(raw))
    finally:
        con.close()
    return meta.get("run", {}), meta.get("progress", {}), rows


def assess(provider: str, rows: list[dict], progress: dict, now: float) -> tuple[str | None, dict]:
    attempted = sorted((r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"])
    pending = sum(r["state"] == "pending" for r in rows)
    info = dict(attempted=len(attempted), pending=pending, planned=len(rows))
    if len(rows) != 100:
        return "integrity: planned count is not 100", info
    if len(attempted) > MAX_ATTEMPTS:
        return "integrity: attempts exceed cap", info
    if any(r["state"] == "claimed" for r in rows):
        return "integrity: a claimed request was not resolved", info
    for r in attempted:
        response = r.get("response")
        if response and response.get("returned_model") != EXPECTED_MODEL[provider]:
            return f"model mismatch: returned {response.get('returned_model')!r}", info
        code = (r.get("failure") or {}).get("code")
        if code == "authentication":
            return "authentication/permission error", info
        if code == "invalid_request":
            # The journal keeps only the typed code; a billing/quota refusal cannot be ruled out.
            return "invalid_request error (possible billing/permission); stopped for review", info
    trailing = 0
    for r in reversed(attempted):
        if (r.get("failure") or {}).get("code") != "rate_limit":
            break
        trailing += 1
    info["trailing_rate_limits"] = trailing
    if trailing >= 3:
        return "three consecutive rate limits", info
    if pending == 0:
        return "finished", info
    if attempted:
        deadline = attempted[0]["started_at"] + DEADLINE_SECONDS
        info["deadline_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(deadline))
        if now >= deadline:
            return "90-minute deadline reached", info
        if progress.get("next_allowed", 0) > deadline:
            return "provider cooldown extends past the 90-minute deadline", info
    return None, info


def describe(row: dict) -> dict:
    response = row.get("response") or {}
    return dict(
        case=row["plan"]["id"][:12],
        sample=row["plan"]["sample_id"],
        split=row["plan"]["split"],
        condition=row["plan"]["condition"],
        state=row["state"],
        failure=(row.get("failure") or {}).get("code"),
        retry_after=row.get("retry_after_seconds"),
        finish=response.get("finish_reason"),
        strict=(row.get("normalized") or {}).get("status"),
        answer=(row.get("normalized") or {}).get("answer"),
        model_ok=(response.get("returned_model") == EXPECTED_MODEL_CURRENT) if response else None,
        tokens=(response.get("usage") or {}).get("total_tokens"),
        started_utc=time.strftime("%H:%M:%S", time.gmtime(row["started_at"])),
        seconds=round(row["finished_at"] - row["started_at"], 2),
    )


EXPECTED_MODEL_CURRENT = ""


def main() -> int:
    global EXPECTED_MODEL_CURRENT
    p = argparse.ArgumentParser()
    p.add_argument("--worktree", required=True, type=Path)
    p.add_argument("--provider", required=True, choices=("gemini", "groq"))
    p.add_argument("--database", required=True, type=Path)
    p.add_argument("--log", required=True, type=Path)
    p.add_argument("--live", action="store_true")
    p.add_argument("--max-admissions", type=int, default=100)
    a = p.parse_args()
    provider = a.provider if a.live else "mock"
    EXPECTED_MODEL_CURRENT = EXPECTED_MODEL[provider]
    manifest = a.worktree / "benchmarks" / "cma-vessel-v1" / "manifest.json"
    command = [
        sys.executable,
        "-m",
        "xai_vision.cli",
        "benchmark",
        "--manifest",
        str(manifest),
        "--database",
        str(a.database),
        "--max-new",
        "1",
        "--provider",
        provider,
    ]
    if a.live:
        command.append("--confirm-free-tier")
    admissions = 0
    reason = None
    while True:
        if a.database.exists():
            _, progress, rows = read_journal(a.database)
            reason, info = assess(provider if a.live else "mock", rows, progress, time.time())
            if reason:
                break
        if admissions >= a.max_admissions:
            reason = "supervisor admission limit for this session"
            break
        before = (
            {r["plan"]["id"] for r in rows if r["state"] != "pending"}
            if a.database.exists()
            else set()
        )
        result = subprocess.run(
            command, cwd=a.worktree, capture_output=True, text=True, timeout=600
        )
        admissions += 1
        if result.returncode != 0:
            reason = f"runner exited {result.returncode}: {result.stderr.strip()[-300:]}"
            break
        _, progress, rows = read_journal(a.database)
        new = [r for r in rows if r["state"] != "pending" and r["plan"]["id"] not in before]
        if len(new) != 1:
            reason = f"integrity: expected one new committed attempt, found {len(new)}"
            break
        line = dict(n=len(before) + 1, **describe(new[0]))
        with a.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")
        print(json.dumps(line), flush=True)
    _, progress, rows = read_journal(a.database)
    _, info = assess(provider if a.live else "mock", rows, progress, time.time())
    summary = dict(stop_reason=reason, **info)
    with a.log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(summary=summary)) + "\n")
    print(json.dumps(dict(summary=summary)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
