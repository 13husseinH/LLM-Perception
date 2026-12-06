"""The M7 live-run supervisor stop rules and the exploratory lenient parse."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


analyze = load("analyze_m7")
supervise = load("supervise_m7")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Yes", ("answer", "yes")),
        ("  no. ", ("answer", "no")),
        ("YES!!", ("answer", "yes")),
        ("No, the vessel is wider than it is tall.", ("answer", "no")),
        ("Unknown.", ("abstention", None)),
        ("", ("empty", None)),
        ("nothing", ("invalid", None)),
        ("yesterday", ("invalid", None)),
        ("**Yes**", ("invalid", None)),
        ("The answer is yes", ("invalid", None)),
    ],
)
def test_lenient_parse(text: str, expected: tuple[str, str | None]) -> None:
    assert analyze.lenient({"text": text, "refusal": False}) == expected


def test_lenient_parse_keeps_refusals_unsuccessful() -> None:
    assert analyze.lenient({"text": "Yes", "refusal": True}) == ("refusal", None)


def case(index: int, state: str = "pending", code: str | None = None, model: str = "") -> dict:
    row: dict = {"plan": {"id": f"c{index}"}, "state": state}
    if state != "pending":
        row["started_at"] = 1000.0 + 10 * index
        if code:
            row["failure"] = {"code": code}
        else:
            row["response"] = {"returned_model": model or "gemini-3.1-flash-lite"}
    return row


def stop_reason(
    changes: dict[int, dict], now: float = 1100.0, next_allowed: float = 0
) -> str | None:
    rows = [case(i) for i in range(100)]
    for index, row in changes.items():
        rows[index] = row
    return supervise.assess("gemini", rows, {"next_allowed": next_allowed}, now)[0]


def test_supervisor_continues_after_ordinary_outcomes() -> None:
    assert stop_reason({0: case(0, "responded"), 1: case(1, "uncertain", "timeout")}) is None
    assert stop_reason({0: case(0, "failed", "server")}) is None


def test_supervisor_stops_only_on_three_consecutive_rate_limits() -> None:
    two = {i: case(i, "failed", "rate_limit") for i in range(2)}
    assert stop_reason(two) is None
    assert stop_reason({**two, 2: case(2, "responded"), 3: case(3, "failed", "rate_limit")}) is None
    three = {i: case(i, "failed", "rate_limit") for i in range(3)}
    assert stop_reason(three) == "three consecutive rate limits"


def test_supervisor_stop_conditions() -> None:
    assert "authentication" in str(stop_reason({0: case(0, "failed", "authentication")}))
    assert "invalid_request" in str(stop_reason({0: case(0, "failed", "invalid_request")}))
    assert "model mismatch" in str(stop_reason({0: case(0, "responded", model="other-model")}))
    deadline = 1000.0 + 90 * 60
    assert stop_reason({0: case(0, "responded")}, now=deadline) == "90-minute deadline reached"
    assert "cooldown" in str(stop_reason({0: case(0, "responded")}, next_allowed=deadline + 1))
    claimed = dict(case(0, "responded"), state="claimed")
    assert "claimed" in str(stop_reason({0: claimed}))
    assert stop_reason({i: case(i, "responded") for i in range(100)}) == "finished"
