"""M9 answer-first prompt support, offline with the mock provider and synthetic replies."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from xai_vision.answer_parsing import ParsedAnswer, parse
from xai_vision.benchmark import (
    PROMPT_INSTRUCTIONS,
    benchmark_prompt,
    load_benchmark,
    request_plan,
)
from xai_vision.benchmark_runner import execute
from xai_vision.benchmark_state import journal, snapshot
from xai_vision.generative_adapters import MockGenerative
from xai_vision.generative_contracts import GenerativeModel, GenerativeResponse

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks/cma-vessel-v1/manifest.json"
PROTOCOL = ROOT / "docs" / "m9-protocol.md"
VERSION = "answer-first-1.0"
PROFILE = MockGenerative(GenerativeModel(model="mock-abstain")).describe()


class Recording(MockGenerative):
    def __init__(self) -> None:
        super().__init__(GenerativeModel(model="mock-abstain"))
        self.prompts: list[str] = []

    def infer(self, prompt, image, timeout):
        self.prompts.append(prompt)
        return super().infer(prompt, image, timeout)


def section(marker: str) -> str:
    content = PROTOCOL.read_text(encoding="utf-8")
    return content.split(f"<!-- {marker}:start -->")[1].split(f"<!-- {marker}:end -->")[0]


def settings_of(path: Path) -> dict:
    with journal(path) as db:
        meta, _ = snapshot(db)
    return meta["settings"]


@pytest.fixture(scope="module")
def manifest():
    return load_benchmark(MANIFEST)[0]


def test_protocol_quotes_the_implemented_prompt(manifest):
    quoted = section("prompt").strip()
    assert quoted.startswith("> ") and "\n" not in quoted
    assert quoted[2:] == benchmark_prompt(manifest, VERSION)


def test_answer_first_prompt_keeps_the_question(manifest):
    prompt = benchmark_prompt(manifest, VERSION)
    assert prompt == f"{manifest.question} {PROMPT_INSTRUCTIONS[VERSION]}"
    assert prompt.startswith(manifest.question)
    assert manifest.instructions not in prompt
    assert "If no image is provided, answer unknown." in prompt
    assert benchmark_prompt(manifest) == f"{manifest.question} {manifest.instructions}"
    with pytest.raises(ValueError, match="Unknown prompt version"):
        benchmark_prompt(manifest, "answer-first-0.9")


def test_default_plan_is_unchanged(manifest):
    protocol, plan = request_plan(manifest, PROFILE, 0)
    assert "prompt_version" not in protocol
    assert set(protocol) == {
        "dataset", "manifest_sha256", "prompt", "conditions", "parser", "metric_version",
        "replicate",
    }  # fmt: skip
    assert request_plan(manifest, PROFILE, 0, None) == (protocol, plan)


def test_answer_first_plan_keeps_order_and_labels_with_new_identifiers(manifest):
    base_protocol, base = request_plan(manifest, PROFILE, 0)
    protocol, plan = request_plan(manifest, PROFILE, 0, VERSION)
    assert protocol == {
        **base_protocol,
        "prompt": benchmark_prompt(manifest, VERSION),
        "prompt_version": VERSION,
    }

    def key(rows):
        return [(r["sample_id"], r["condition"], r["split"], r["expected"]) for r in rows]

    assert key(plan) == key(base)
    assert [r["image_sha256"] for r in plan] == [r["image_sha256"] for r in base]
    assert not {r["id"] for r in plan} & {r["id"] for r in base}
    assert not {r["fingerprint"] for r in plan} & {r["fingerprint"] for r in base}


def test_runner_sends_and_records_the_prompt_version(tmp_path, manifest):
    database = tmp_path / "m9.sqlite"
    adapter = Recording()
    execute(MANIFEST, database, adapter, max_new=4, prompt_version=VERSION)
    assert adapter.prompts == [benchmark_prompt(manifest, VERSION)] * 4
    protocol = settings_of(database)["protocol"]
    assert protocol["prompt_version"] == VERSION
    # A journal resumes only under the prompt it was recorded with.
    with pytest.raises(ValueError, match="settings changed"):
        execute(MANIFEST, database, Recording(), max_new=1)
    finished = execute(MANIFEST, database, Recording(), prompt_version=VERSION)
    assert finished["states"] == {"responded": 100}
    default = tmp_path / "m8-prompt.sqlite"
    execute(MANIFEST, default, Recording(), max_new=1)
    assert "prompt_version" not in settings_of(default)["protocol"]
    with pytest.raises(ValueError, match="settings changed"):
        execute(MANIFEST, default, Recording(), max_new=1, prompt_version=VERSION)


def cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "xai_vision.cli", "benchmark", "--manifest", str(MANIFEST), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_benchmark_command_selects_the_prompt(tmp_path):
    database = tmp_path / "run.sqlite"
    result = cli("--database", str(database), "--max-new", "1", "--prompt-version", VERSION)
    assert result.returncode == 0, result.stderr
    assert settings_of(database)["protocol"]["prompt_version"] == VERSION
    bad = cli("--database", str(tmp_path / "bad.sqlite"), "--prompt-version", "free-text")
    assert bad.returncode == 2 and "invalid choice" in bad.stderr
    help_text = cli("--help").stdout
    assert all(version in help_text for version in PROMPT_INSTRUCTIONS)


def documented_fixtures() -> list[tuple[str, str, str, str | None, str]]:
    rows = []
    for line in section("m9-fixtures").strip().splitlines()[2:]:
        match = re.fullmatch(r"\| `(.*)` \| (\w+) \| (\w+) \| (\w+|-) \| (\w+) \|", line)
        assert match, line
        text, finish, status, answer, basis = match.groups()
        rows.append(
            (text.replace("\\n", "\n"), finish, status, None if answer == "-" else answer, basis)
        )
    return rows


FIXTURES = documented_fixtures()


def test_fixtures_cover_compliant_and_noncompliant_replies():
    assert len(FIXTURES) >= 12
    assert {f[2] for f in FIXTURES} >= {"answer", "abstention", "invalid", "truncated"}
    assert {f[4] for f in FIXTURES} >= {"leading_answer", "unknown", "missing_image"}


@pytest.mark.parametrize(("text", "finish", "status", "answer", "basis"), FIXTURES)
def test_documented_fixture(text, finish, status, answer, basis):
    response = GenerativeResponse(
        text=text, finish_reason=finish, returned_model="synthetic", raw={}
    )
    assert parse(response) == ParsedAnswer.model_validate(
        dict(status=status, answer=answer, basis=basis, truncated=finish == "length")
    )
