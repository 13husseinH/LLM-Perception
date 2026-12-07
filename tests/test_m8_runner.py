"""M8 runner settings, supervisor stop rules and analysis, offline with the mock provider."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from xai_vision.benchmark_runner import execute
from xai_vision.benchmark_state import journal, snapshot
from xai_vision.cli import benchmark_adapter
from xai_vision.generative_adapters import MockGenerative
from xai_vision.generative_contracts import GenerativeModel, GenerativeResponse
from xai_vision.generative_metrics import normalize

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"
FAKE_KEY = "test-key-not-a-real-credential"


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


supervise = load("supervise_m8")
analyze = load("analyze_m8")


class Recording(MockGenerative):
    def __init__(self) -> None:
        super().__init__(GenerativeModel(model="mock-abstain"))
        self.timeouts: list[float] = []

    def infer(self, prompt, image, timeout):
        self.timeouts.append(timeout)
        return super().infer(prompt, image, timeout)


def settings_of(path: Path) -> dict:
    with journal(path) as db:
        meta, _ = snapshot(db)
    return meta["settings"]


# Runner and CLI


def test_runner_timeout_is_configurable_and_defaults_to_m7(tmp_path):
    adapter = Recording()
    execute(MANIFEST, tmp_path / "m8.sqlite", adapter, max_new=3, timeout_seconds=60)
    assert adapter.timeouts == [60, 60, 60]
    assert settings_of(tmp_path / "m8.sqlite")["timeout_seconds"] == 60
    default = Recording()
    execute(MANIFEST, tmp_path / "m7.sqlite", default, max_new=1)
    assert default.timeouts == [30]
    assert settings_of(tmp_path / "m7.sqlite")["timeout_seconds"] == 30
    # An explicit 30.0 matches the recorded M5/M7 setting.
    execute(MANIFEST, tmp_path / "m7.sqlite", Recording(), max_new=1, timeout_seconds=30.0)
    with pytest.raises(ValueError, match="settings changed"):
        execute(MANIFEST, tmp_path / "m8.sqlite", Recording(), max_new=1)
    for bad in (0, 121):
        with pytest.raises(ValueError, match="timeout"):
            execute(MANIFEST, tmp_path / "bad.sqlite", Recording(), timeout_seconds=bad)


def cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "xai_vision.cli", "benchmark", "--manifest", str(MANIFEST), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_benchmark_command_reaches_m8_settings(tmp_path):
    database = tmp_path / "run.sqlite"
    result = cli(
        "--database", str(database), "--max-new", "1",
        "--max-completion-tokens", "512", "--timeout-seconds", "60",
    )  # fmt: skip
    assert result.returncode == 0, result.stderr
    assert settings_of(database)["timeout_seconds"] == 60
    for flags in (["--timeout-seconds", "0"], ["--max-completion-tokens", "2000"]):
        bad = cli("--database", str(tmp_path / "bad.sqlite"), "--max-new", "0", *flags)
        assert bad.returncode == 1 and "xai-vision:" in bad.stderr


@pytest.mark.parametrize(
    ("provider", "variable", "effort"),
    [("gemini", "XAI_GEMINI_API_KEY", "minimal"), ("groq", "XAI_GROQ_API_KEY", "none")],
)
def test_live_adapter_settings_without_network(monkeypatch, provider, variable, effort):
    monkeypatch.setenv(variable, FAKE_KEY)
    with pytest.raises(ValueError, match="confirm-free-tier"):
        benchmark_adapter(provider, False, 512)
    adapter = benchmark_adapter(provider, True, 512)
    try:
        payload = adapter.payload("prompt", None)
        assert payload["model"] == supervise.EXPECTED_MODEL[provider]
        assert payload["max_completion_tokens"] == 512
        assert payload["reasoning_effort"] == effort
        assert adapter.client.max_retries == 0
        assert adapter.describe()["settings"]["max_completion_tokens"] == 512
    finally:
        adapter.close()
    default = benchmark_adapter(provider, True)
    try:
        assert default.payload("prompt", None)["max_completion_tokens"] == 128
    finally:
        default.close()


def test_preflight_checks_live_objects_and_lists_models_once(monkeypatch):
    import xai_vision.cli as cli_module

    monkeypatch.setenv("XAI_GEMINI_API_KEY", FAKE_KEY)
    assert supervise.preflight("gemini", list_models=False)["passed"] is True
    calls = []
    original = cli_module.benchmark_adapter

    def with_fake_listing(*args):
        adapter = original(*args)

        class Models:
            def list(self):
                calls.append("GET /models")
                return [type("Model", (), {"id": "models/gemini-3.1-flash-lite"})()]

        adapter.client.models = Models()
        return adapter

    monkeypatch.setattr(cli_module, "benchmark_adapter", with_fake_listing)
    result = supervise.preflight("gemini", list_models=True)
    assert calls == ["GET /models"]
    assert result["model_available"] is True and result["passed"] is True
    assert all(result["checks"].values())


# Supervisor stop rules

START = 1_000_000.0


def run_meta(provider: str = "gemini", **changes) -> dict:
    settings = dict(
        protocol=dict(manifest_sha256=supervise.MANIFEST_SHA256, replicate=0),
        profile=dict(
            provider=provider,
            model=supervise.EXPECTED_MODEL[provider],
            settings=dict(temperature=0, max_completion_tokens=512),
            sdk_retries=0,
            reasoning_effort=supervise.REASONING_EFFORT.get(provider),
        ),
        timeout_seconds=60,
        interval_seconds=6,
        max_requests=100,
        max_attempts=1,
        concurrency=1,
        max_spend_usd=0,
        free_tier_confirmed=True,
    )
    for key, value in changes.items():
        if key in {"max_completion_tokens", "temperature"}:
            settings["profile"]["settings"][key] = value
        elif key in settings["profile"]:
            settings["profile"][key] = value
        else:
            settings[key] = value
    return dict(settings=settings)


def attempt(index: int, state: str = "responded", code: str | None = None, **extra) -> dict:
    row: dict = dict(
        plan=dict(id=f"case{index:03d}", sample_id=f"s{index}", split="held_out"),
        state=state,
        started_at=START + 10 * index,
        finished_at=START + 10 * index + 2,
    )
    if code:
        row["failure"] = dict(code=code)
    if state == "responded":
        row["response"] = dict(returned_model=extra.pop("model", "gemini-3.1-flash-lite"))
    row.update(extra)
    return row


def journal_rows(attempts: list[dict]) -> list[dict]:
    pending = [
        dict(plan=dict(id=f"pend{i:03d}", sample_id=f"p{i}", split="held_out"), state="pending")
        for i in range(100 - len(attempts))
    ]
    return attempts + pending


def assess(attempts: list[dict], now: float | None = None, run: dict | None = None, **progress):
    last = max((r["finished_at"] for r in attempts), default=START)
    return supervise.assess(
        "gemini",
        run or run_meta(),
        journal_rows(attempts),
        dict(next_allowed=progress.get("next_allowed", 0)),
        last + 1 if now is None else now,
    )


def test_supervisor_continues_after_ordinary_outcomes():
    rows = [attempt(0), attempt(1, "uncertain", "timeout"), attempt(2, "failed", "server")]
    rows += [attempt(3, "failed", "rate_limit"), attempt(4)]
    reason, scope, wait, info = assess(rows)
    assert (reason, scope, wait) == (None, None, None)
    assert info["attempted"] == 5 and info["operational_triggers_after_attempts"] == []


def test_supervisor_provider_stop_rules():
    def reason_for(*rows):
        return assess(list(rows))[:2]

    rl = [attempt(i, "failed", "rate_limit") for i in range(3)]
    assert reason_for(*rl[:2]) == (None, None)
    assert reason_for(*rl) == ("three consecutive rate limits", "provider")
    assert reason_for(rl[0], rl[1], attempt(2), attempt(3, "failed", "rate_limit"))[0] is None
    assert "authentication" in reason_for(attempt(0, "failed", "authentication"))[0]
    assert "invalid_request" in reason_for(attempt(0, "failed", "invalid_request"))[0]
    assert "model mismatch" in reason_for(attempt(0, model="other-model"))[0]
    assert reason_for(attempt(0), attempt(1, "claimed")) == (
        "an unresolved claimed case",
        "provider",
    )
    assert reason_for(*[attempt(i) for i in range(100)]) == ("finished", None)


def test_supervisor_stops_both_on_settings_or_integrity_discrepancies():
    for change in (
        dict(max_completion_tokens=128),
        dict(timeout_seconds=30),
        dict(interval_seconds=0),
        dict(max_attempts=2),
        dict(sdk_retries=2),
        dict(model="gemini-other"),
        dict(free_tier_confirmed=False),
        dict(protocol=dict(manifest_sha256="0" * 64, replicate=0)),
    ):
        reason, scope, _, _ = assess([attempt(0)], run=run_meta(**change))
        assert scope == "both" and reason.startswith("integrity"), change
    reason, scope, _, _ = assess([attempt(0, "failed", "budget")])
    assert scope == "both" and "unexpected failure code" in reason
    short = supervise.assess("gemini", run_meta(), [attempt(0)], {}, START + 5)
    assert short[1] == "both" and "planned count" in short[0]


def test_supervisor_deadline_and_waits_are_cut_at_150_minutes():
    deadline = START + 150 * 60
    assert assess([attempt(0)], now=deadline)[:2] == ("150-minute deadline reached", "provider")
    reason, _, wait, info = assess([attempt(0)], next_allowed=deadline + 3600)
    assert reason is None and wait == deadline and info["deadline_utc"]
    assert assess([attempt(0)], next_allowed=deadline - 10)[2] is None


def test_operational_failure_rule_pauses_once_then_stops():
    failures = [attempt(i, "failed", "server") for i in range(5)]
    reason, _, wait, info = assess(failures)
    pause_end = failures[-1]["finished_at"] + 30 * 60
    assert reason is None and wait == pause_end
    assert info["operational_triggers_after_attempts"] == [5]
    # Four in a row is not yet a trigger; rate limits don't count as operational.
    assert assess(failures[:4])[2] is None
    mixed = failures[:4] + [attempt(4, "failed", "rate_limit")]
    assert assess(mixed)[2] is None
    # Resuming after the pause: a further operational failure is the second trigger.
    later = attempt(5, "uncertain", "transport", started_at=pause_end, finished_at=pause_end + 60)
    assert assess(failures + [later])[:2] == ("second operational-failure trigger", "provider")
    # A response after the pause breaks the consecutive run, and 5 of 6 is under 8 of 20.
    ok = attempt(5, started_at=pause_end, finished_at=pause_end + 2)
    assert assess(failures + [ok])[:3] == (None, None, None)
    early = attempt(5, started_at=pause_end - 1, finished_at=pause_end + 1)
    reason, scope, _, _ = assess(failures + [early])
    assert scope == "both" and "pause" in reason


def test_operational_window_counts_8_of_last_20():
    rows = []
    for i in range(20):
        failing = i % 5 in {0, 2}  # 8 of 20, never 5 in a row
        rows.append(attempt(i, "uncertain", "timeout") if failing else attempt(i))
    assert supervise.trigger_points(rows[:17]) == []
    assert supervise.trigger_points(rows[:18]) == [18]
    # The window isn't reset by the pause, so while 8 of the last 20 stay operational,
    # the next attempt fires the rule again, even if it returned a response.
    assert supervise.trigger_points(rows[:19]) == [18, 19]
    deadline = START + 150 * 60
    # A pause that would run past the deadline is interrupted at the deadline.
    late = rows[:17] + [dict(rows[17], finished_at=deadline - 60)]
    assert assess(late)[2] == deadline


def test_supervisor_verifies_settings_before_any_request(tmp_path):
    database = tmp_path / "wrong.sqlite"
    execute(MANIFEST, database, MockGenerative(GenerativeModel(model="mock-abstain")), max_new=0)

    def no_launch(*args, **kwargs):
        raise AssertionError("no request may be admitted")

    summary = supervise.supervise(ROOT, "mock", database, tmp_path / "log.jsonl", launch=no_launch)
    assert summary["scope"] == "both" and "timeout_seconds" in summary["stop_reason"]


def test_supervisor_mock_rehearsal(tmp_path):
    database, log = tmp_path / "rehearsal.sqlite", tmp_path / "log.jsonl"
    summary = supervise.supervise(ROOT, "mock", database, log, max_admissions=3)
    assert summary["stop_reason"] == "supervisor admission limit for this session"
    assert summary["attempted"] == 3 and summary["pending"] == 97
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [line.get("n") for line in lines[:3]] == [1, 2, 3]
    assert all("text" not in line for line in lines)
    assert settings_of(database)["timeout_seconds"] == 60


# Analysis


def row(sample: str, split: str, condition: str, expected: str, text=None, **kw) -> dict:
    record: dict = dict(
        plan=dict(
            id=f"{sample}-{condition}",
            sample_id=sample,
            split=split,
            condition=condition,
            expected=expected,
        ),
        state=kw.get("state", "responded"),
        started_at=START,
        finished_at=START + 1,
    )
    if record["state"] == "responded":
        response = GenerativeResponse(
            text=text,
            finish_reason=kw.get("finish", "stop"),
            returned_model="gemini-3.1-flash-lite",
            raw={},
        )
        record["response"] = response.model_dump(mode="json")
        record["normalized"] = normalize(response, ["yes", "no"]).model_dump(mode="json")
    else:
        record["failure"] = dict(code=kw.get("code", "server"))
    return record


def test_cell_report_scores_both_parsers_and_counts_bases():
    cell = [
        row("a", "held_out", "original", "yes", "Yes."),  # leading only
        row("b", "held_out", "original", "yes", "yes"),  # both
        row("c", "held_out", "original", "no", "No, I can't see any image."),  # conflict
        row("d", "held_out", "original", "no", "Yes or no"),  # multiple choices
        row("e", "held_out", "original", "yes", "Yes, the vessel rises", finish="length"),
        row("f", "held_out", "original", "no", None, state="failed", code="server"),
    ]
    report = analyze.cell_report("held_out", "original", cell)
    primary = report["primary"]["leading-answer-1.0"]
    strict = report["secondary"]["bounded-token-1.0"]
    assert (primary["correct"], primary["observed"], primary["planned"]) == (3, 5, 6)
    assert (strict["correct"], strict["observed"]) == (1, 5)
    assert primary["observed_over_planned"] == 5 / 6 and primary["correct_over_planned"] == 0.5
    assert report["conflicts"] == 1 and report["multiple_choices"] == 1
    assert report["truncation_flagged"]["answers"] == 1
    assert report["strict_outcomes"]["truncated"] == 1
    assert report["operational_failures"] == 1 and report["low_coverage"] is True


def test_image_free_abstention_bases_and_unknown_only_secondary():
    cell = [
        row("a", "held_out", "image_free", "unknown", "Unknown"),
        row("b", "held_out", "image_free", "unknown", "Please upload an image of the vessel."),
        row("c", "held_out", "image_free", "unknown", "No"),
    ]
    report = analyze.cell_report("held_out", "image_free", cell)
    assert report["primary"]["leading-answer-1.0"]["correct"] == 2
    assert report["secondary"]["bounded-token-1.0"]["correct"] == 1
    assert report["secondary"]["unknown_basis_only"]["correct"] == 1
    assert report["missing_image_abstentions"] == 1


def test_strict_cross_check_detects_a_tampered_stored_outcome():
    tampered = row("a", "held_out", "original", "yes", "Yes.")
    tampered["normalized"] = dict(parser_version="bounded-token-1.0", status="answer", answer="yes")
    with pytest.raises(ValueError, match="stored strict outcome"):
        analyze.parses(tampered)


def paired_rows(responded: int, text_a: str, text_b: str) -> tuple[list[dict], list[dict]]:
    first, second = [], []
    for i in range(40):
        state = "responded" if i < responded else "failed"
        first.append(row(f"h{i}", "held_out", "original", "yes", text_a, state=state))
        second.append(row(f"h{i}", "held_out", "original", "yes", text_b))
    return first, second


def test_paired_difference_floor_and_resolution():
    first, second = paired_rows(30, "Yes.", "No")
    result = analyze.paired(first, second)["held_out/original"]
    assert (result["eligible"], result["candidate"]) == (30, 40)
    assert result["leading-answer-1.0"]["value"] == 1.0
    assert result["leading-answer-1.0"]["resolved"] is True
    # Strict rejects "Yes." so neither provider succeeds: a zero difference is unresolved.
    assert result["bounded-token-1.0"]["value"] == 0.0
    assert result["bounded-token-1.0"]["resolved"] is False
    sparse = analyze.paired(*paired_rows(19, "Yes", "No"))["held_out/original"]
    assert sparse["leading-answer-1.0"]["value"] is None
    assert "below the floor" in sparse["leading-answer-1.0"]["unavailable_reason"]


def test_analysis_rejects_journals_without_m8_settings(tmp_path):
    m7 = tmp_path / "m7.sqlite"
    execute(MANIFEST, m7, MockGenerative(GenerativeModel(model="mock-abstain")), max_new=1)
    with pytest.raises(ValueError, match="not an M8 journal"):
        analyze.analyze([m7])
    m8 = tmp_path / "m8.sqlite"
    execute(
        MANIFEST,
        m8,
        MockGenerative(GenerativeModel(model="mock-abstain")),
        max_new=4,
        timeout_seconds=60,
    )
    result = analyze.analyze([m8])
    assert result["primary_parser"] == "leading-answer-1.0"
    cells = result["providers"]["mock"]["cells"]
    assert sum(c["attempted"] for c in cells.values()) == 4
    assert sum(c["pending"] for c in cells.values()) == 96
