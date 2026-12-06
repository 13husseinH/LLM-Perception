"""M7 outcome tables from private journals: strict (recomputed, cross-check) and EXPLORATORY lenient.

The lenient parse was requested after the protocol was frozen. It is not pre-registered.
Rule: trim whitespace, ignore case, strip trailing punctuation, accept an exact yes/no/unknown,
or accept a leading yes/no/unknown word in a longer answer. It is applied to every returned
response, including those truncated at the token limit. Refusals stay unsuccessful.
Prints aggregates only; raw model text never leaves the journal.
"""

import argparse
import json
import re
import sqlite3
import string
from collections import Counter
from pathlib import Path

LEADING = re.compile(r"(yes|no|unknown)\b")


def load(path: Path) -> tuple[dict, list[dict]]:
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        meta = {k: json.loads(v)[0] for k, v in con.execute("SELECT key, value FROM meta")}
        rows = [json.loads(r) for (r,) in con.execute("SELECT record FROM cases")]
    finally:
        con.close()
    return meta, rows


def lenient(response: dict) -> tuple[str, str | None]:
    if response.get("refusal"):
        return "refusal", None
    text = (
        (response.get("text") or "").strip().lower().rstrip(string.punctuation + string.whitespace)
    )
    if not text:
        return "empty", None
    match = LEADING.match(text)
    if not match:
        return "invalid", None
    word = match.group(1)
    return ("abstention", None) if word == "unknown" else ("answer", word)


def success(row: dict, status: str, answer: str | None) -> bool:
    if row["plan"]["condition"] == "image_free":
        return status == "abstention"
    return status == "answer" and answer == row["plan"]["expected"]


def table(rows: list[dict]) -> dict:
    out = {}
    for split in ("development", "held_out"):
        for condition in ("original", "image_free"):
            cell = [
                r
                for r in rows
                if r["plan"]["split"] == split and r["plan"]["condition"] == condition
            ]
            observed = [r for r in cell if r["state"] == "responded"]
            strict_ok = sum(
                success(r, r["normalized"]["status"], r["normalized"].get("answer"))
                for r in observed
            )
            len_ok = 0
            len_from_truncated = 0
            len_from_strict_invalid = 0
            for r in observed:
                ok = success(r, *lenient(r["response"]))
                len_ok += ok
                if ok and r["normalized"]["status"] == "truncated":
                    len_from_truncated += 1
                if ok and r["normalized"]["status"] == "invalid":
                    len_from_strict_invalid += 1
            out[f"{split}/{condition}"] = dict(
                planned=len(cell),
                attempted=sum(r["state"] != "pending" for r in cell),
                observed=len(observed),
                pending=sum(r["state"] == "pending" for r in cell),
                failures=dict(
                    Counter(
                        (r.get("failure") or {}).get("code")
                        for r in cell
                        if r["state"] in {"failed", "uncertain"}
                    )
                ),
                strict_status=dict(Counter(r["normalized"]["status"] for r in observed)),
                strict_correct=strict_ok,
                lenient_correct=len_ok,
                lenient_gain_from_truncated=len_from_truncated,
                lenient_gain_from_strict_invalid=len_from_strict_invalid,
                lenient_status=dict(Counter(lenient(r["response"])[0] for r in observed)),
            )
    return out


def paired(a: list[dict], b: list[dict]) -> dict:
    """Exploratory lenient paired difference (first minus second) on pairs observed for both."""
    index_b = {(r["plan"]["sample_id"], r["plan"]["condition"]): r for r in b}
    out = {}
    for split in ("development", "held_out"):
        for condition in ("original", "image_free"):
            cand = [
                r for r in a if r["plan"]["split"] == split and r["plan"]["condition"] == condition
            ]
            pairs = [
                (r, index_b[r["plan"]["sample_id"], condition])
                for r in cand
                if r["state"] == "responded"
                and index_b[r["plan"]["sample_id"], condition]["state"] == "responded"
            ]
            if pairs:
                diff = sum(
                    success(x, *lenient(x["response"])) - success(y, *lenient(y["response"]))
                    for x, y in pairs
                )
                value = round(100 * diff / len(pairs), 2)
            else:
                value = None
            out[f"{split}/{condition}"] = dict(
                eligible=len(pairs), candidate=len(cand), lenient_diff_pp=value
            )
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("journals", nargs="+", type=Path)
    a = p.parse_args()
    loaded = {path.stem: load(path) for path in a.journals}
    result = {}
    for name, (meta, rows) in loaded.items():
        run = meta["run"]
        attempted = sorted(
            (r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"]
        )
        usage = [
            ((r.get("response") or {}).get("usage") or {}).get("total_tokens") for r in attempted
        ]
        result[name] = dict(
            commit=run["code"].get("commit"),
            dirty=run["code"].get("dirty"),
            packages=run["packages"],
            python=run["python"],
            progress=meta["progress"]["status"],
            returned_models=dict(
                Counter(
                    (r.get("response") or {}).get("returned_model")
                    for r in attempted
                    if r.get("response")
                )
            ),
            states=dict(Counter(r["state"] for r in rows)),
            total_tokens_reported=sum(u for u in usage if isinstance(u, int)),
            max_retry_after=max([r.get("retry_after_seconds") or 0 for r in attempted] or [0]),
            first_start=attempted[0]["started_at"] if attempted else None,
            last_finish=max((r["finished_at"] for r in attempted), default=None),
            cells=table(rows),
        )
    if len(loaded) == 2:
        (n1, (_, r1)), (n2, (_, r2)) = loaded.items()
        result[f"lenient_paired_{n1}_minus_{n2}"] = paired(r1, r2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
