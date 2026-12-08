"""Pre-registered M9 estimates from private journals, as specified in docs/m9-protocol.md.

  python -I scripts/analyze_m9.py <gemini journal> <groq journal> [--output results.json]

The estimates, parsers, bootstrap and paired comparison are those of M8, reused unchanged
from ``analyze_m8.py``. M9 adds:
- the leading-choice rate by cell: observed responses whose primary outcome has basis
  ``leading_answer`` or ``unknown``, over observed responses (counts, no interval);
- the run's sessions, replayed from the journal by ``supervise_m9.py``;
- when a provider was resumed, a first-session sensitivity analysis: the primary estimates
  with the resumed session's attempts treated as unobserved.
Only journals recorded with the M9 settings are accepted. Prints aggregates only; raw model
text never leaves the journal.
"""

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path

from xai_vision.answer_parsing import PARSER_VERSION
from xai_vision.reliability import DRAWS, SEED


def _script(name: str):
    path = Path(__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m8 = _script("analyze_m8")
supervisor = _script("supervise_m9")

SPLITS, CONDITIONS, FLOOR, STRICT = m8.SPLITS, m8.CONDITIONS, m8.FLOOR, m8.STRICT
LEADING_BASES = frozenset({"leading_answer", "unknown"})


def load(path: Path) -> tuple[str, dict, dict, list[dict]]:
    """Checksum-verified read; reject any journal not recorded with the M9 settings."""
    run, progress, rows = supervisor.read_journal(path)
    provider = run["settings"]["profile"]["provider"]
    problem = supervisor.settings_problem(provider, run)
    if problem:
        raise ValueError(f"{path.name} is not an M9 journal: {problem}")
    return provider, run, progress, rows


def leading_choice(row: dict) -> int | None:
    """1 when a returned reply begins with an answer word, whatever its correctness."""
    if row["state"] != "responded":
        return None
    primary, _ = m8.parses(row)
    return int(primary.basis in LEADING_BASES)


def leading_choice_rate(cell: list[dict]) -> dict:
    scores = [s for s in map(leading_choice, cell) if s is not None]
    return dict(
        leading=sum(scores),
        observed=len(scores),
        rate=sum(scores) / len(scores) if scores else None,
    )


def cell_report(split: str, condition: str, cell: list[dict]) -> dict:
    report = m8.cell_report(split, condition, cell)
    report["secondary"]["leading_choice_rate"] = leading_choice_rate(cell)
    return report


def cells_of(rows: list[dict]) -> dict[str, list[dict]]:
    return {
        f"{split}/{condition}": [
            r for r in rows if r["plan"]["split"] == split and r["plan"]["condition"] == condition
        ]
        for split in SPLITS
        for condition in CONDITIONS
    }


def first_session_only(rows: list[dict], later: set[str]) -> dict:
    """Primary estimates with the resumed session's attempts treated as unobserved."""
    out = {}
    for name, cell in cells_of(rows).items():
        metric = "accuracy" if name.endswith("/original") else "abstention_recall"

        def scorer(r: dict) -> int | None:
            return None if r["plan"]["id"] in later else m8.score(r, PARSER_VERSION)

        out[name] = m8.proportion(metric, cell, scorer, len(cell))
    return out


def provider_report(run: dict, progress: dict, rows: list[dict]) -> dict:
    attempts = sorted((r for r in rows if r["state"] != "pending"), key=lambda r: r["started_at"])
    usage = [((r.get("response") or {}).get("usage") or {}).get("total_tokens") for r in attempts]
    sessions = supervisor.split_sessions(attempts)
    later = {r["plan"]["id"] for s in sessions[1:] for r in s["attempts"]}
    report = dict(
        model=run["settings"]["profile"]["model"],
        commit=run["code"].get("commit"),
        dirty=run["code"].get("dirty"),
        packages=run["packages"],
        python=run["python"],
        settings=dict(
            prompt_version=run["settings"]["protocol"]["prompt_version"],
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
        sessions=[
            dict(
                info,
                operational_triggers_after_attempts=supervisor.trigger_points(s["attempts"]),
            )
            for info, s in zip(supervisor.session_info(sessions), sessions, strict=True)
        ],
        cells={name: cell_report(*name.split("/"), cell) for name, cell in cells_of(rows).items()},
    )
    if later:
        report["first_session_sensitivity"] = first_session_only(rows, later)
    return report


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
        prompt_version=supervisor.PROMPT_VERSION,
        bootstrap=dict(unit="source artwork ID", draws=DRAWS, seed=SEED, method="percentile 95%"),
        reporting_floor=FLOOR,
        providers={p: provider_report(*v) for p, v in loaded.items()},
    )
    if {"gemini", "groq"} <= loaded.keys():
        result["paired_gemini_minus_groq"] = m8.paired(loaded["gemini"][2], loaded["groq"][2])
    return result


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("journals", nargs="+", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    text = json.dumps(analyze(a.journals), indent=2)
    if a.output:
        a.output.write_bytes((text + "\n").encode("utf-8"))
    print(text)


if __name__ == "__main__":
    main()
