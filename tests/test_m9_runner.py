"""M9 runner spacing, supervisor stop rules and resume terms, and analysis, offline only.

Everything here uses the mock provider, a scripted in-process adapter or synthetic rows.
No test contacts a provider.
"""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

import xai_vision.benchmark_runner as benchmark_runner
from xai_vision.benchmark import PROMPT_INSTRUCTIONS
from xai_vision.benchmark_runner import execute
from xai_vision.generative_adapters import MockGenerative, ProviderError
from xai_vision.generative_contracts import GenerativeModel, GenerativeResponse, RequestFailure
from xai_vision.generative_metrics import normalize

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"
VERSION = "answer-first-1.0"
HOUR = 3600.0


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


supervise = load("supervise_m9")
analyze = load("analyze_m9")
PROMPT = supervise.expected_prompt()


class FakeLive(MockGenerative):
    """A live-looking profile answered locally; never touches the network."""

    def __init__(self) -> None:
        super().__init__(GenerativeModel(model="mock-abstain"))

    def describe(self) -> dict:
        return dict(super().describe(), provider="groq", model="qwen/qwen3.8-27b")


# Runner and CLI


def test_prompt_constant_matches_the_benchmark():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert PROMPT == f"{manifest['question']} {PROMPT_INSTRUCTIONS[VERSION]}"


def test_live_spacing_is_recorded_and_applied(tmp_path):
    database = tmp_path / "spaced.sqlite"
    execute(
        MANIFEST, database, FakeLive(), free_tier_confirmed=True, max_new=1,
        interval_seconds=15.0, prompt_version=VERSION,
    )  # fmt: skip
    run, progress, rows = supervise.read_journal(database)
    assert run["settings"]["interval_seconds"] == 15
    (done,) = [r for r in rows if r["state"] != "pending"]
    assert progress["next_allowed"] == pytest.approx(done["started_at"] + 15)
    # The M5 to M8 default is unchanged, and a journal can't resume with other spacing.
    default = tmp_path / "default.sqlite"
    execute(MANIFEST, default, FakeLive(), free_tier_confirmed=True, max_new=0)
    assert supervise.read_journal(default)[0]["settings"]["interval_seconds"] == 6
    with pytest.raises(ValueError, match="settings changed"):
        execute(
            MANIFEST, database, FakeLive(), free_tier_confirmed=True, max_new=0,
            prompt_version=VERSION,
        )  # fmt: skip


@pytest.mark.parametrize("bad", [5, 5.9, 61])
def test_live_spacing_bounds(tmp_path, bad):
    with pytest.raises(ValueError, match="between 6 and 60"):
        execute(
            MANIFEST, tmp_path / "x.sqlite", FakeLive(), free_tier_confirmed=True,
            interval_seconds=bad,
        )  # fmt: skip


def test_mock_rejects_live_spacing(tmp_path):
    mock = MockGenerative(GenerativeModel(model="mock-abstain"))
    with pytest.raises(ValueError, match="live providers"):
        execute(MANIFEST, tmp_path / "x.sqlite", mock, interval_seconds=15)


def test_benchmark_command_passes_spacing():
    result = subprocess.run(
        [
            sys.executable, "-m", "xai_vision.cli", "benchmark", "--manifest", str(MANIFEST),
            "--database", "unused.sqlite", "--max-new", "0", "--interval-seconds", "15",
        ],
        capture_output=True, text=True, check=False, cwd=ROOT,
    )  # fmt: skip
    # The mock refuses live spacing, which shows the flag reached the runner.
    assert result.returncode == 1 and "live providers" in result.stderr
    assert not (ROOT / "unused.sqlite").exists()


def test_runner_command_adds_m9_flags():
    live = supervise.runner_command(ROOT, Path("j.sqlite"), "groq", 1)
    assert live[live.index("--prompt-version") + 1] == VERSION
    assert live[live.index("--interval-seconds") + 1] == "15"
    assert live[live.index("--max-completion-tokens") + 1] == "512"
    assert live[live.index("--timeout-seconds") + 1] == "60"
    assert "--confirm-free-tier" in live
    mock = supervise.runner_command(ROOT, Path("j.sqlite"), "mock", 1)
    assert "--interval-seconds" not in mock and VERSION in mock


# Supervisor rules on synthetic journals

START = 1_000_000.0
DEADLINE = 150 * 60


def run_meta(provider: str = "gemini", **changes) -> dict:
    settings = dict(
        protocol=dict(
            manifest_sha256=supervise.MANIFEST_SHA256,
            replicate=0,
            prompt=PROMPT,
            prompt_version=VERSION,
        ),
        profile=dict(
            provider=provider,
            model=supervise.EXPECTED_MODEL[provider],
            settings=dict(temperature=0, max_completion_tokens=512),
            sdk_retries=0,
            reasoning_effort=supervise.REASONING_EFFORT.get(provider),
        ),
        timeout_seconds=60,
        interval_seconds=15 if provider != "mock" else 0,
        max_requests=100,
        max_attempts=1,
        concurrency=1,
        max_spend_usd=0,
        free_tier_confirmed=provider != "mock",
    )
    for key, value in changes.items():
        if key in settings["protocol"]:
            settings["protocol"][key] = value
        elif key in settings["profile"]:
            settings["profile"][key] = value
        else:
            settings[key] = value
    return dict(settings=settings)


def attempt(index: int, state: str = "responded", code: str | None = None, at=None) -> dict:
    started = START + 20 * index if at is None else at
    row: dict = dict(
        plan=dict(id=f"case{index:03d}", sample_id=f"s{index}", split="held_out"),
        state=state,
        started_at=started,
        finished_at=started + 2,
    )
    if code:
        row["failure"] = dict(code=code)
    if state == "responded":
        row["response"] = dict(returned_model="gemini-3.1-flash-lite")
    return row


def failures(first: int, count: int, at: float | None = None, code="server") -> list[dict]:
    base = START + 20 * first if at is None else at
    return [attempt(first + i, "failed", code, at=base + 20 * i) for i in range(count)]


def rows_for(attempts: list[dict]) -> list[dict]:
    pending = [
        dict(plan=dict(id=f"pend{i:03d}", sample_id=f"p{i}", split="held_out"), state="pending")
        for i in range(100 - len(attempts))
    ]
    return attempts + pending


def assess(attempts, now=None, resume=False, run=None, next_allowed=0.0):
    last = max((r["finished_at"] for r in attempts), default=START)
    return supervise.assess(
        "gemini",
        run or run_meta(),
        rows_for(attempts),
        dict(next_allowed=next_allowed),
        last + 1 if now is None else now,
        resume,
    )


def test_settings_require_the_m9_prompt_and_spacing():
    assert assess([attempt(0)])[:3] == (None, None, None)
    for change in (
        dict(interval_seconds=6),
        dict(prompt_version=None),
        dict(prompt="Answer yes or no."),
        dict(timeout_seconds=30),
        dict(max_completion_tokens=128),
        dict(model="gemini-other"),
        dict(free_tier_confirmed=False),
    ):
        meta = run_meta()
        if "max_completion_tokens" in change:
            meta["settings"]["profile"]["settings"]["max_completion_tokens"] = 128
            change = {}
        reason, scope, _, _ = assess([attempt(0)], run=run_meta(**change) if change else meta)
        assert scope == "both" and reason.startswith("integrity"), change


def test_first_session_keeps_the_m8_rules():
    rl = failures(0, 3, code="rate_limit")
    assert assess(rl)[:2] == ("three consecutive rate limits", "provider")
    assert "authentication" in assess([attempt(0, "failed", "authentication")])[0]
    assert "model mismatch" in assess([dict(attempt(0), response={"returned_model": "x"})])[0]
    assert assess([attempt(0), attempt(1, "claimed")])[0] == "an unresolved claimed case"
    assert assess([attempt(i) for i in range(100)])[0] == "finished"
    # Pause after the first trigger, then stop at the second; the window isn't reset.
    five = failures(0, 5)
    reason, _, wait, info = assess(five)
    assert reason is None and wait == five[-1]["finished_at"] + 30 * 60
    assert info["sessions"][0]["stop"] is None
    later = failures(5, 1, at=wait)
    reason, scope, _, info = assess(five + later)
    assert (reason, scope, info["resumable"]) == (
        "second operational-failure trigger",
        "provider",
        True,
    )
    early = failures(5, 1, at=wait - 1)
    assert "pause" in assess(five + early)[0]
    # Waits are cut at the deadline.
    assert assess([attempt(0)], next_allowed=START + DEADLINE + HOUR)[2] == START + DEADLINE


def stopped_by_second_trigger() -> tuple[list[dict], float]:
    five = failures(0, 5)
    pause_end = five[-1]["finished_at"] + 30 * 60
    rows = five + failures(5, 1, at=pause_end)
    return rows, rows[-1]["finished_at"]


def test_resume_waits_24_hours_and_needs_authorization():
    rows, stopped = stopped_by_second_trigger()
    assert assess(rows, now=stopped + 25 * HOUR)[0] == "second operational-failure trigger"
    reason, scope, _, _ = assess(rows, now=stopped + 23 * HOUR, resume=True)
    assert scope == "provider" and reason.startswith("resume refused: not allowed before")
    reason, scope, wait, info = assess(rows, now=stopped + 24 * HOUR, resume=True)
    assert (reason, scope, wait, info["resumed"]) == (None, None, None, True)
    # Resume is refused while the first session is still running.
    assert assess([attempt(0)], resume=True)[0].startswith("resume refused: the first session")


def test_resumed_session_has_fresh_counters_and_no_pause():
    rows, stopped = stopped_by_second_trigger()
    resumed_at = stopped + 24 * HOUR
    # Four failures: with the first session's six they'd be 10 of 20, but the window is new.
    session2 = failures(6, 4, at=resumed_at)
    reason, _, wait, info = assess(rows + session2, resume=True)
    assert (reason, wait) == (None, None)
    assert [s["attempts"] for s in info["sessions"]] == [6, 4]
    assert info["operational_triggers_after_attempts"] == []
    assert info["deadline_utc"] == supervise.utc(resumed_at + DEADLINE)
    # Without --resume a resumed session can't continue.
    assert "needs the owner's --resume" in assess(rows + session2)[0]
    # The fifth consecutive failure stops it at once, with no pause, and that stop is final.
    fifth = failures(10, 1, at=resumed_at + 80)
    reason, scope, wait, _ = assess(rows + session2 + fifth, resume=True)
    expected = "operational-failure trigger in the resumed session (final)"
    assert (reason, scope, wait) == (expected, "provider", None)
    # Its deadline counts from its own first request, and is final too.
    reason, _, _, _ = assess(rows + session2, now=resumed_at + DEADLINE, resume=True)
    assert reason == "150-minute deadline reached (final)"


def test_rate_limit_count_restarts_in_the_resumed_session():
    rl = failures(0, 3, code="rate_limit")
    stopped = rl[-1]["finished_at"]
    assert assess(rl)[0] == "three consecutive rate limits"
    one_more = failures(3, 1, at=stopped + 24 * HOUR, code="rate_limit")
    reason, _, _, info = assess(rl + one_more, resume=True)
    assert reason is None and info["trailing_rate_limits"] == 1
    three = failures(3, 3, at=stopped + 24 * HOUR, code="rate_limit")
    assert assess(rl + three, resume=True)[0] == "three consecutive rate limits (final)"


def test_deadline_stop_is_resumable():
    rows = [attempt(0)]
    deadline = START + DEADLINE
    reason, _, _, info = assess(rows, now=deadline)
    assert (reason, info["resumable"]) == ("150-minute deadline reached", True)
    assert assess(rows, now=deadline + 23 * HOUR, resume=True)[0].startswith("resume refused")
    assert assess(rows, now=deadline + 24 * HOUR, resume=True)[:3] == (None, None, None)
    resumed = [attempt(1, at=deadline + 24 * HOUR)]
    reason, _, _, info = assess(rows + resumed, resume=True)
    assert reason is None and [s["stop"] for s in info["sessions"]] == [
        "150-minute deadline reached",
        None,
    ]


def test_journal_breaches_of_the_resume_terms_stop_both():
    rows, stopped = stopped_by_second_trigger()
    too_soon = [attempt(6, at=stopped + HOUR)]
    reason, scope, _, _ = assess(rows + too_soon, resume=True)
    assert scope == "both" and "within 24 hours" in reason
    resumed_at = stopped + 24 * HOUR
    after_final = failures(6, 5, at=resumed_at) + [attempt(11, at=resumed_at + 200)]
    reason, scope, _, _ = assess(rows + after_final, resume=True)
    assert scope == "both" and "after the resumed session stopped" in reason


def test_final_stops_are_not_resumable():
    auth = [attempt(0), attempt(1, "failed", "authentication")]
    assert "authentication" in assess(auth, now=START + 48 * HOUR, resume=True)[0]
    assert "resumable" not in assess(auth)[3]


def test_environment_must_match_the_journal():
    import platform
    from importlib.metadata import version

    run = dict(python=platform.python_version(), packages={"pydantic": version("pydantic")})
    assert supervise.environment_problem(run) is None
    assert "Python" in supervise.environment_problem(dict(run, python="0.0.1"))
    assert "pydantic" in supervise.environment_problem(dict(run, packages={"pydantic": "0.1"}))


# Supervisor sessions end to end, with a scripted adapter and a fake clock


class Clock:
    def __init__(self) -> None:
        self.now = START

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(seconds, 0.01)


class Scripted(MockGenerative):
    def __init__(self, clock: Clock) -> None:
        super().__init__(GenerativeModel(model="mock-abstain"))
        self.clock = clock
        self.script: list[str] = []
        self.sent = 0

    def infer(self, prompt, image, timeout):
        assert prompt == PROMPT
        self.sent += 1
        self.clock.now += 2
        outcome = self.script.pop(0) if self.script else "ok"
        if outcome != "ok":
            raise ProviderError(RequestFailure(code=outcome))
        return super().infer(prompt, image, timeout)


def test_supervised_stop_resume_and_final_stop(tmp_path, monkeypatch):
    clock = Clock()
    adapter = Scripted(clock)
    monkeypatch.setattr(benchmark_runner, "time", clock)
    database, log = tmp_path / "m9.sqlite", tmp_path / "log.jsonl"

    def launch(command, **kwargs):
        def flag(name: str) -> str:
            return command[command.index(name) + 1]

        execute(
            MANIFEST, database, adapter, max_new=int(flag("--max-new")),
            prompt_version=flag("--prompt-version"),
            timeout_seconds=float(flag("--timeout-seconds")),
        )  # fmt: skip
        return subprocess.CompletedProcess(command, 0, "", "")

    def session(**kw):
        return supervise.supervise(
            ROOT, "mock", database, log, clock=clock.time, sleep=clock.sleep, launch=launch, **kw
        )

    # Session 1: five server errors pause it for 30 minutes; one more stops it.
    adapter.script = ["server"] * 6
    summary = session()
    assert summary["stop_reason"] == "second operational-failure trigger"
    assert summary["resumable"] is True and summary["attempted"] == 6
    stopped = clock.now
    # The single resume is refused before 24 hours, and nothing is sent.
    clock.now = stopped + HOUR
    assert session(resume=True)["stop_reason"].startswith("resume refused: not allowed")
    assert adapter.sent == 6
    # Session 2: four failures and two responses; the window started afresh.
    clock.now = stopped + 24 * HOUR + 1
    adapter.script = ["server"] * 4
    summary = session(resume=True, max_admissions=6)
    assert summary["stop_reason"] == "supervisor admission limit for this session"
    assert [s["attempts"] for s in summary["sessions"]] == [6, 6]
    # Four more failures make 8 of the session's last 20: the first trigger in the resumed
    # session stops it with no pause, and the stop is final.
    adapter.script = ["server"] * 5
    summary = session(resume=True)
    assert summary["stop_reason"] == "operational-failure trigger in the resumed session (final)"
    assert summary["attempted"] == 16 and summary["pending"] == 84
    assert session(resume=True)["stop_reason"].endswith("(final)")
    assert adapter.sent == 16
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert all("text" not in line for line in lines)
    sessions = [line["resume"] for line in lines if line.get("event") == "session"]
    assert sessions == [False, True, True, True, True]

    # The analysis replays the same sessions and adds the first-session sensitivity.
    report = analyze.analyze([database])["providers"]["mock"]
    assert [s["attempts"] for s in report["sessions"]] == [6, 10]
    assert report["sessions"][1]["operational_triggers_after_attempts"] == [10]
    assert report["sessions"][0]["operational_triggers_after_attempts"] == [5, 6]
    assert report["settings"]["prompt_version"] == VERSION
    assert "first_session_sensitivity" in report
    responded = sum(c["observed"] for c in report["cells"].values())
    first_only = sum(c["observed"] for c in report["first_session_sensitivity"].values())
    assert (responded, first_only) == (2, 0)


def test_supervisor_mock_rehearsal(tmp_path):
    database, log = tmp_path / "rehearsal.sqlite", tmp_path / "log.jsonl"
    summary = supervise.supervise(ROOT, "mock", database, log, max_admissions=3)
    assert summary["stop_reason"] == "supervisor admission limit for this session"
    assert summary["attempted"] == 3
    run, _, _ = supervise.read_journal(database)
    assert run["settings"]["protocol"]["prompt_version"] == VERSION
    assert supervise.settings_problem("mock", run) is None


def test_supervisor_refuses_a_non_m9_journal_before_any_request(tmp_path):
    database = tmp_path / "m8.sqlite"
    execute(MANIFEST, database, MockGenerative(GenerativeModel(model="mock-abstain")), max_new=0)

    def no_launch(*args, **kwargs):
        raise AssertionError("no request may be admitted")

    summary = supervise.supervise(ROOT, "mock", database, tmp_path / "l.jsonl", launch=no_launch)
    assert summary["scope"] == "both" and "timeout_seconds" in summary["stop_reason"]
    resumed = supervise.supervise(
        ROOT, "mock", tmp_path / "none.sqlite", tmp_path / "l.jsonl", resume=True,
        launch=no_launch,
    )  # fmt: skip
    assert resumed["stop_reason"] == "resume refused: no journal to resume"


# Analysis


def row(sample: str, condition: str, text: str | None, state: str = "responded") -> dict:
    record: dict = dict(
        plan=dict(
            id=f"{sample}-{condition}",
            sample_id=sample,
            split="held_out",
            condition=condition,
            expected="yes" if condition == "original" else "unknown",
        ),
        state=state,
        started_at=START,
        finished_at=START + 1,
    )
    if state == "responded":
        response = GenerativeResponse(
            text=text, finish_reason="stop", returned_model="gemini-3.1-flash-lite", raw={}
        )
        record["response"] = response.model_dump(mode="json")
        record["normalized"] = normalize(response, ["yes", "no"]).model_dump(mode="json")
    else:
        record["failure"] = dict(code="server")
    return record


def test_leading_choice_rate_counts_replies_that_start_with_an_answer_word():
    cell = [
        row("a", "original", "Yes. The lid makes it taller."),
        row("b", "original", "No, it is wider."),
        row("c", "original", "The vessel is taller. Yes."),
        row("d", "original", "No, I can't see any image."),
        row("e", "original", None, state="failed"),
    ]
    report = analyze.cell_report("held_out", "original", cell)
    assert report["secondary"]["leading_choice_rate"] == dict(leading=2, observed=4, rate=0.5)
    assert report["primary"]["leading-answer-1.0"]["correct"] == 1
    controls = [
        row("a", "image_free", "Unknown. No image was provided."),
        row("b", "image_free", "No image was attached."),
    ]
    rate = analyze.cell_report("held_out", "image_free", controls)["secondary"]
    assert rate["leading_choice_rate"] == dict(leading=1, observed=2, rate=0.5)
    assert analyze.leading_choice_rate([]) == dict(leading=0, observed=0, rate=None)


def test_analysis_rejects_non_m9_journals(tmp_path):
    database = tmp_path / "m8-settings.sqlite"
    execute(MANIFEST, database, MockGenerative(GenerativeModel(model="mock-abstain")), max_new=0)
    with pytest.raises(ValueError, match="not an M9 journal"):
        analyze.analyze([database])


def test_protocol_prompt_is_the_supervised_prompt():
    text = (ROOT / "docs/m9-protocol.md").read_text(encoding="utf-8")
    quoted = re.search(r"<!-- prompt:start -->\n> (.*)\n<!-- prompt:end -->", text)
    assert quoted and quoted.group(1) == PROMPT
    assert supervise.INTERVAL_SECONDS == 15
