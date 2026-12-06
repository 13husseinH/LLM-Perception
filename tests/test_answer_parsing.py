"""M8 leading-answer-1.0 parser on synthetic replies only (no M7 responses)."""

import re
from pathlib import Path

import pytest

from xai_vision.answer_parsing import ParsedAnswer, canonical, parse, success
from xai_vision.generative_contracts import GenerativeResponse
from xai_vision.generative_metrics import normalize

PROTOCOL = Path(__file__).resolve().parents[1] / "docs" / "m8-protocol.md"


def reply(text: str, finish: str = "stop", refusal: bool = False) -> GenerativeResponse:
    return GenerativeResponse(
        text=text, finish_reason=finish, refusal=refusal, returned_model="synthetic", raw={}
    )


def documented_fixtures() -> list[tuple[str, str, str, str | None, str]]:
    content = PROTOCOL.read_text(encoding="utf-8")
    table = content.split("<!-- fixtures:start -->")[1].split("<!-- fixtures:end -->")[0]
    rows = []
    for line in table.strip().splitlines()[2:]:
        match = re.fullmatch(r"\| `(.*)` \| (\w+) \| (\w+) \| (\w+|-) \| (\w+) \|", line)
        assert match, line
        text, finish, status, answer, basis = match.groups()
        rows.append(
            (text.replace("\\n", "\n"), finish, status, None if answer == "-" else answer, basis)
        )
    return rows


FIXTURES = documented_fixtures()


def test_protocol_documents_enough_fixtures() -> None:
    assert len(FIXTURES) >= 25
    assert {f[2] for f in FIXTURES} >= {"answer", "abstention", "invalid", "truncated", "empty"}


@pytest.mark.parametrize(("text", "finish", "status", "answer", "basis"), FIXTURES)
def test_documented_fixture(
    text: str, finish: str, status: str, answer: str | None, basis: str
) -> None:
    assert parse(reply(text, finish)) == ParsedAnswer.model_validate(
        dict(status=status, answer=answer, basis=basis, truncated=finish == "length")
    )


@pytest.mark.parametrize(
    ("text", "status", "answer", "basis"),
    [
        ("", "empty", None, "empty"),
        ("   \n  ", "empty", None, "empty"),
        ("`no`", "answer", "no", "leading_answer"),
        ("ＹＥＳ", "answer", "yes", "leading_answer"),
        ("> - Yes", "answer", "yes", "leading_answer"),
        ("**Answer:** Yes", "answer", "yes", "leading_answer"),
        ("Final answer - no", "answer", "no", "leading_answer"),
        ("My answer is unknown", "abstention", None, "unknown"),
        ("Yes/no", "invalid", None, "multiple_choices"),
        ("Unknown, yes", "invalid", None, "multiple_choices"),
        ("Yes, yes.", "answer", "yes", "leading_answer"),
        ("nope", "invalid", None, "no_leading_choice"),
        ("nothing", "invalid", None, "no_leading_choice"),
        ("Answers vary.", "invalid", None, "no_leading_choice"),
        ("No\nimage analysis follows.", "answer", "no", "leading_answer"),
        ("No way to tell.", "invalid", None, "no_leading_choice"),
        ("I don’t see an image.", "abstention", None, "missing_image"),
        ("I can't view images.", "abstention", None, "missing_image"),
        ("I am unable to access the image.", "abstention", None, "missing_image"),
        ("It seems the image wasn't attached.", "abstention", None, "missing_image"),
        ("I haven't been given an image.", "abstention", None, "missing_image"),
        ("Could you send me the picture?", "abstention", None, "missing_image"),
        ("The image appears to be missing.", "abstention", None, "missing_image"),
        ("No images were included.", "abstention", None, "missing_image"),
        ("I cannot determine the proportions.", "invalid", None, "no_leading_choice"),
        ("The image shows a squat bowl.", "invalid", None, "no_leading_choice"),
        ("Please provide a clearer image.", "invalid", None, "no_leading_choice"),
        ("No, the image shows a wide bowl.", "answer", "no", "leading_answer"),
        ("Yes.\nNo image needed beyond this one.", "invalid", None, "conflict"),
    ],
)
def test_parse_edge_cases(text: str, status: str, answer: str | None, basis: str) -> None:
    parsed = parse(reply(text))
    assert (parsed.status, parsed.answer, parsed.basis, parsed.truncated) == (
        status,
        answer,
        basis,
        False,
    )


def test_canonical_text() -> None:
    assert (
        canonical("  I Can’t\tSEE  it,\n\n  WON'T  guess ") == "i can not see it,\nwill not guess"
    )
    assert canonical("It isn't; I cannot.") == "it is not; i can not."


@pytest.mark.parametrize(
    ("text", "status", "basis"),
    [
        ("", "truncated", "empty"),
        ("The vessel", "truncated", "no_leading_choice"),
        ("Yes or no, depending on", "truncated", "multiple_choices"),
        ("No, I can't see any image and", "truncated", "conflict"),
        ("Unknown because", "abstention", "unknown"),
    ],
)
def test_truncated_replies(text: str, status: str, basis: str) -> None:
    for finish in ("length", "max_tokens"):
        parsed = parse(reply(text, finish))
        assert (parsed.status, parsed.basis, parsed.truncated) == (status, basis, True)


def test_refusal_and_other_finish_statuses() -> None:
    assert parse(reply("Yes", refusal=True)) == ParsedAnswer(status="refusal", basis="refusal")
    assert parse(reply("", "length", refusal=True)).truncated
    for finish in ("content_filter", "tool_calls", "error"):
        assert parse(reply("Yes", finish)) == ParsedAnswer(status="invalid", basis="finish_reason")


def test_scoring_depends_only_on_condition() -> None:
    answered, missing = parse(reply("No.")), parse(reply("Please upload an image."))
    assert success(answered, "original", "no")
    assert not success(answered, "original", "yes")
    assert not success(answered, "image_free", "no")
    assert success(missing, "image_free", "yes")
    assert not success(missing, "original", "yes")
    assert not success(parse(reply("Yes, the", "length")), "image_free", "yes")
    assert success(parse(reply("Yes, the", "length")), "original", "yes")


def test_strict_parser_is_unchanged_secondary_metric() -> None:
    cases = {
        "yes": ("answer", "answer"),
        "Yes.": ("invalid", "answer"),
        "Answer: no": ("invalid", "answer"),
        "unknown": ("abstention", "abstention"),
        "No image was provided.": ("invalid", "abstention"),
    }
    for text, (strict, primary) in cases.items():
        response = reply(text)
        assert normalize(response, ["yes", "no"]).status == strict
        assert normalize(response, ["yes", "no"]).parser_version == "bounded-token-1.0"
        assert parse(response).status == primary
    strict = normalize(reply("Yes", "length"), ["yes", "no"])
    assert strict.status == "truncated" and not success(strict, "original", "yes")
    assert success(normalize(reply(" YES "), ["yes", "no"]), "original", "yes")
