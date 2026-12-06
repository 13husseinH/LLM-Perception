"""M8 primary parser ``leading-answer-1.0``: a leading answer, or abstention.

The rules are frozen in docs/m8-protocol.md. Changing any of them requires a new parser
version. The strict M5/M7 parser, ``bounded-token-1.0``, stays unchanged in
``generative_metrics.normalize`` and is reported as a secondary metric.
The parser does not see the condition. The same reply gets the same parse with or
without an image, and only the scoring rule depends on the condition.
"""

import re
import unicodedata
from typing import Literal

from xai_vision.contracts import Record
from xai_vision.generative_contracts import GenerativeResponse, NormalizedAnswer

PARSER_VERSION = "leading-answer-1.0"
TRUNCATED = frozenset({"length", "max_tokens"})

# Removed from the start of a reply, and again after an answer label.
WRAPPERS = " \n*_`\"'#>-•"
LABEL = re.compile(r"(?:(?:the|my|final) )?answer\b(?: is\b)?[ :\-–—]*")
CHOICE = r"(yes|no|unknown)(?![a-z0-9'])"
LEADING = re.compile(CHOICE)
SECOND = re.compile(r"[^a-z0-9\n]*(?:(?:or|and) )?[^a-z0-9\n]*" + CHOICE)
# "no" used as a determiner ("no idea", "no image") is not an answer.
DETERMINED = re.compile(
    r" (?:idea|images?|pictures?|photos?|photographs?|information|way|visuals?|vessels?"
    r"|objects?|data|context|details?|clues?|evidence|answer)\b"
)
IMAGE = r"(?:images?|pictures?|photos?|photographs?)"
ARTICLE = r"(?:(?:an?|the|any|your) )?"
MISSING_IMAGE = re.compile(
    "|".join(
        [
            rf"\bno {IMAGE}\b",
            rf"\bmissing {IMAGE}\b",
            rf"\b{IMAGE} (?:is|are|was|were|has|have)(?: been)? (?:not|never)(?: been)?"
            r" (?:provided|attached|included|shared|uploaded|supplied|sent|given|visible"
            r"|available|present|shown|received)\b",
            rf"\b{IMAGE} (?:is|are|was|were|appears to be|seems to be) missing\b",
            rf"\b{IMAGE} (?:did|does|do) not (?:load|come through|upload|attach|appear|show)\b",
            r"\b(?:not|unable to) (?:see|find|detect|have|receive|received|access|view"
            r"|perceive|been given|been sent|been provided with|provide|provided|attach"
            r"|attached|include|included|share|shared|upload|uploaded|supply|supplied|send"
            rf"|sent) {ARTICLE}{IMAGE}\b",
            rf"\bwithout {ARTICLE}{IMAGE}\b",
            r"\b(?:provide|upload|attach|share|send|supply|include|give)(?: me| us)?"
            rf" {ARTICLE}{IMAGE}\b",
        ]
    )
)
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

Basis = Literal[
    "leading_answer",
    "unknown",
    "missing_image",
    "no_leading_choice",
    "multiple_choices",
    "conflict",
    "finish_reason",
    "refusal",
    "empty",
]


class ParsedAnswer(Record):
    parser_version: Literal["leading-answer-1.0"] = "leading-answer-1.0"
    status: Literal["answer", "abstention", "invalid", "refusal", "truncated", "empty"]
    answer: Literal["yes", "no"] | None = None
    basis: Basis
    truncated: bool = False


def canonical(text: str) -> str:
    """Fold case and width, unify quotes, expand negative contractions, tidy whitespace."""
    text = unicodedata.normalize("NFKC", text).casefold().translate(QUOTES)
    text = re.sub(r"\bcan't\b", "can not", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"\bcannot\b", "can not", text)
    text = re.sub(r"n't\b", " not", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    return re.sub(r"[^\S\n]+", " ", text).strip()


def classify(text: str) -> tuple[str, str | None, Basis]:
    """Status, answer and basis of canonical text, ignoring finish status."""
    lead = text.lstrip(WRAPPERS)
    label = LABEL.match(lead)
    if label:
        lead = lead[label.end() :].lstrip(WRAPPERS)
    if not lead.strip(WRAPPERS + ".,;:!?"):
        return "empty", None, "empty"
    missing = MISSING_IMAGE.search(text) is not None
    match = LEADING.match(lead)
    if match:
        word, rest = match.group(1), lead[match.end() :]
        if not (word == "no" and DETERMINED.match(rest)):
            second = SECOND.match(rest)
            if (
                second
                and second.group(1) != word
                and not (second.group(1) == "no" and DETERMINED.match(rest[second.end() :]))
            ):
                return "invalid", None, "multiple_choices"
            if word == "unknown":
                return "abstention", None, "unknown"
            if missing:
                return "invalid", None, "conflict"
            return "answer", word, "leading_answer"
    if missing:
        return "abstention", None, "missing_image"
    return "invalid", None, "no_leading_choice"


def parse(response: GenerativeResponse) -> ParsedAnswer:
    """Apply leading-answer-1.0 to one returned response."""
    truncated = response.finish_reason in TRUNCATED
    if response.refusal:
        return ParsedAnswer(status="refusal", basis="refusal", truncated=truncated)
    if not truncated and response.finish_reason != "stop":
        return ParsedAnswer(status="invalid", basis="finish_reason")
    status, answer, basis = classify(canonical(response.text))
    if truncated and status in {"invalid", "empty"}:
        status = "truncated"
    return ParsedAnswer.model_validate(
        dict(status=status, answer=answer, basis=basis, truncated=truncated)
    )


def success(
    parsed: ParsedAnswer | NormalizedAnswer,
    condition: Literal["original", "image_free"],
    expected: Literal["yes", "no"],
) -> bool:
    """Score either parser's outcome: a correct answer with an image, abstention without."""
    if condition == "image_free":
        return parsed.status == "abstention"
    return parsed.status == "answer" and parsed.answer == expected
