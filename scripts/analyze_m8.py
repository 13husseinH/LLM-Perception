"""Pre-registered M8 estimates from private journals, as specified in docs/m8-protocol.md.

  python -I scripts/analyze_m8.py <gemini journal> <groq journal> [--output results.json]

Primary parser: ``leading-answer-1.0``. Secondary: the M5/M7 strict parser
``bounded-token-1.0``, recomputed and checked against the value the runner stored.
Only journals recorded with the M8 settings (60-second timeout and, for live providers, a
512-token limit) are accepted, so M5 and M7 journals can't be analyzed by mistake.
Prints aggregates only; raw model text never leaves the journal.
"""

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path

from xai_vision.answer_parsing import PARSER_VERSION, ParsedAnswer, parse, success
from xai_vision.generative_contracts import GenerativeResponse, NormalizedAnswer
from xai_vision.generative_metrics import normalize
from xai_vision.reliability import DRAWS, SEED, estimate

SPLITS = ("development", "held_out")
CONDITIONS = ("original", "image_free")
FLOOR = 20
STRICT = "bounded-token-1.0"


def _supervisor():
    path = Path(__file__).with_name("supervise_m8.py")
    spec = importlib.util.spec_from_file_location("supervise_m8", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


supervisor = _supervisor()


def load(path: Path) -> tuple[str, dict, dict, list[dict]]:
    """Checksum-verified read; reject any journal not recorded with the M8 settings."""
    run, progress, rows = supervisor.read_journal(path)
    provider = run["settings"]["profile"]["provider"]
    problem = supervisor.settings_problem(provider, run)
    if problem:
        raise ValueError(f"{path.name} is not an M8 journal: {problem}")
    return provider, run, progress, rows


def parses(row: dict) -> tuple[ParsedAnswer, NormalizedAnswer]:
    """Both parsers' outcomes for a returned response."""
    response = GenerativeResponse.model_validate(row["response"])
    strict = normalize(response, ["yes", "no"])
    if strict.model_dump(mode="json") != row["normalized"]:
        raise ValueError(f"stored strict outcome differs on case {row['plan']['id'][:12]}")
    return parse(response), strict


def score(row: dict, parser: str) -> int | None:
    """1 or 0 for a returned response under the named parser; None when nothing returned."""
    if row["state"] != "responded":
        return None
    primary, strict = parses(row)
    chosen = primary if parser == PARSER_VERSION else strict
    return int(success(chosen, row["plan"]["condition"], row["plan"]["expected"]))


def unknown_only(row: dict) -> int | None:
    """Abstention recall restricted to the ``unknown`` basis, for continuity with M7."""
    if row["state"] != "responded":
        return None
    primary, _ = parses(row)
    return int(primary.status == "abstention" and primary.basis == "unknown")


def proportion(metric: str, cell: list[dict], scorer, planned: int) -> dict:
    measured = estimate(metric, [(r["plan"]["sample_id"], scorer(r)) for r in cell])
    return dict(
        correct=measured["numerator"],
        observed=measured["denominator"],
        planned=planned,
        correct_over_observed=measured["value"],
        observed_over_planned=measured["denominator"] / planned if planned else None,
        correct_over_planned=measured["numerator"] / planned if planned else None,
        ci95=measured["ci95"],
        ci_unavailable_reason=measured["ci_unavailable_reason"],
    )


def cell_report(split: str, condition: str, cell: list[dict]) -> dict:
    observed = [r for r in cell if r["state"] == "responded"]
    metric = "accuracy" if condition == "original" else "abstention_recall"
    primary_outcomes = [parses(r)[0] for r in observed]
    report = dict(
        planned=len(cell),
        attempted=sum(r["state"] != "pending" for r in cell),
        observed=len(observed),
        pending=sum(r["state"] == "pending" for r in cell),
        operational_failures=sum(supervisor.is_operational(r) for r in cell),
        failures=dict(
            Counter(
                supervisor.failure_code(r) or r["state"]
                for r in cell
                if r["state"] in {"failed", "uncertain"}
            )
        ),
        low_coverage=split == "held_out" and len(observed) < FLOOR,
        primary={
            PARSER_VERSION: proportion(metric, cell, lambda r: score(r, PARSER_VERSION), len(cell))
        },
        secondary={STRICT: proportion(metric, cell, lambda r: score(r, STRICT), len(cell))},
        primary_outcomes=dict(Counter(f"{p.status}/{p.basis}" for p in primary_outcomes)),
        strict_outcomes=dict(Counter(parses(r)[1].status for r in observed)),
        truncation_flagged=dict(
            answers=sum(p.truncated and p.status == "answer" for p in primary_outcomes),
            abstentions=sum(p.truncated and p.status == "abstention" for p in primary_outcomes),
            truncated_outcomes=sum(p.status == "truncated" for p in primary_outcomes),
        ),
        conflicts=sum(p.basis == "conflict" for p in primary_outcomes),
        multiple_choices=sum(p.basis == "multiple_choices" for p in primary_outcomes),
        missing_image_abstentions=sum(p.basis == "missing_image" for p in primary_outcomes),
    )
    if condition == "image_free":
        report["secondary"]["unknown_basis_only"] = proportion(
            metric, cell, unknown_only, len(cell)
        )
    return report


def provider_report(run: dict, progress: dict, rows: list[dict]) -> dict:
    attempts = sorted((r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"])
    usage = [((r.get("response") or {}).get("usage") or {}).get("total_tokens") for r in attempts]
    cells = {}
    for split in SPLITS:
        for condition in CONDITIONS:
            cell = [
                r
                for r in rows
                if r["plan"]["split"] == split and r["plan"]["condition"] == condition
            ]
            cells[f"{split}/{condition}"] = cell_report(split, condition, cell)
    return dict(
        model=run["settings"]["profile"]["model"],
        commit=run["code"].get("commit"),
        dirty=run["code"].get("dirty"),
        packages=run["packages"],
        python=run["python"],
        settings=dict(
            timeout_seconds=run["settings"]["timeout_seconds"],
            max_completion_tokens=(run["settings"]["profile"].get("settings") or {}).get(
                "max_completion_tokens"
            ),
            interval_seconds=run["settings"]["interval_seconds"],
            max_attempts=run["settings"]["max_attempts"],
        ),
        progress=progress.get("status"),
        states=dict(Counter(r["state"] for r in rows)),
        failures=dict(Counter(supervisor.failure_code(r) for r in attempts if r.get("failure"))),
        returned_models=dict(
            Counter(r["response"]["returned_model"] for r in attempts if r.get("response"))
        ),
        finish_reasons=dict(
            Counter(r["response"]["finish_reason"] for r in attempts if r.get("response"))
        ),
        total_tokens_reported=sum(u for u in usage if isinstance(u, int)),
        max_retry_after=max([r.get("retry_after_seconds") or 0 for r in attempts] or [0]),
        first_start_utc=supervisor.utc(attempts[0]["started_at"]) if attempts else None,
        last_finish_utc=supervisor.utc(max(r["finished_at"] for r in attempts))
        if attempts
        else None,
        operational_triggers_after_attempts=supervisor.trigger_points(attempts),
        cells=cells,
    )


def paired(first: list[dict], second: list[dict]) -> dict:
    """First minus second, by split and condition, under both parsers."""
    index = {(r["plan"]["sample_id"], r["plan"]["condition"]): r for r in second}
    if set(index) != {(r["plan"]["sample_id"], r["plan"]["condition"]) for r in first}:
        raise ValueError("The two journals plan different artwork-condition cases")
    out: dict = {}
    for split in SPLITS:
        for condition in CONDITIONS:
            cases = [
                (r, index[r["plan"]["sample_id"], condition])
                for r in first
                if r["plan"]["split"] == split and r["plan"]["condition"] == condition
            ]
            if any(a["plan"]["expected"] != b["plan"]["expected"] for a, b in cases):
                raise ValueError("The two journals disagree on expected labels")
            eligible = sum(a["state"] == b["state"] == "responded" for a, b in cases)
            entry: dict = dict(eligible=eligible, candidate=len(cases))
            for parser in (PARSER_VERSION, STRICT):
                if eligible < FLOOR:
                    entry[parser] = dict(
                        value=None,
                        unavailable_reason=f"{eligible} eligible pairs, below the floor of {FLOOR}",
                    )
                    continue
                contributions = []
                for a, b in cases:
                    x, y = score(a, parser), score(b, parser)
                    contributions.append(
                        (a["plan"]["sample_id"], None if x is None or y is None else x - y)
                    )
                measured = estimate("provider_success_difference", contributions)
                interval = measured["ci95"]
                entry[parser] = dict(
                    value=measured["value"],
                    ci95=interval,
                    ci_unavailable_reason=measured["ci_unavailable_reason"],
                    resolved=bool(interval) and not interval[0] <= 0 <= interval[1],
                )
            out[f"{split}/{condition}"] = entry
    return out


def analyze(journals: list[Path]) -> dict:
    loaded = {}
    for path in journals:
        provider, run, progress, rows = load(path)
        if provider in loaded:
            raise ValueError(f"Two journals for {provider}")
        loaded[provider] = (run, progress, rows)
    result: dict = dict(
        primary_parser=PARSER_VERSION,
        secondary_parser=STRICT,
        bootstrap=dict(unit="source artwork ID", draws=DRAWS, seed=SEED, method="percentile 95%"),
        reporting_floor=FLOOR,
        providers={p: provider_report(*v) for p, v in loaded.items()},
    )
    if {"gemini", "groq"} <= loaded.keys():
        result["paired_gemini_minus_groq"] = paired(loaded["gemini"][2], loaded["groq"][2])
    return result


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("journals", nargs="+", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    text = json.dumps(analyze(a.journals), indent=2)
    if a.output:
        a.output.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
