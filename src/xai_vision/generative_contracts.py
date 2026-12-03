"""M2 contracts: scientific outcomes are separate from request failures."""

from typing import Literal, Self

from pydantic import Field, model_validator

from xai_vision.contracts import Box, Record

Task = Literal["color", "count", "spatial"]
ConditionKind = Literal[
    "original",
    "relevant",
    "irrelevant",
    "image_free",
    "counterfactual",
    "relevant_large",
    "irrelevant_large",
    "blur",
    "noise",
    "segmentation",
]


class GenerationSettings(Record):
    temperature: float = Field(default=0, ge=0, le=2)
    max_completion_tokens: int = Field(default=128, ge=8, le=1024)


class GenerativeModel(Record):
    provider: Literal["mock", "openai", "groq", "gemini", "anthropic"] = "mock"
    model: str = Field(default="mock-pixels", min_length=1, max_length=150)
    settings: GenerationSettings = Field(default_factory=GenerationSettings)

    @model_validator(mode="after")
    def supported(self) -> Self:
        supported = {
            "mock": {"mock-pixels", "mock-abstain", "mock-constant"},
            "groq": {"qwen/qwen3.8-27b"},
            "gemini": {"gemini-3.1-flash-lite"},
            "openai": {"gpt-4.1-mini"},
            "anthropic": {"claude-haiku-4-5-20251001"},
        }
        if self.model not in supported[self.provider]:
            raise ValueError("Model has no declared M2 capability profile")
        if self.provider == "anthropic" and self.settings.temperature > 1:
            raise ValueError("Anthropic temperature must be at most 1")
        return self


class RequestPolicy(Record):
    allow_external: bool = False
    free_tier_confirmed: bool = False
    max_spend_usd: float = Field(default=0, ge=0, le=10)
    # Conservative caller-supplied reservation, including input/image/output tokens.
    cost_bound_per_attempt_usd: float | None = Field(default=None, gt=0, le=10)
    pricing_provenance: str | None = None
    max_attempts: int = Field(default=2, ge=1, le=3)
    max_requests: int = Field(default=300, ge=1, le=1000)
    timeout_seconds: float = Field(default=30, ge=1, le=120)
    deadline_seconds: float = Field(default=3600, ge=1, le=14400)
    interval_seconds: float = Field(default=0, ge=0, le=120)
    max_retry_delay_seconds: float = Field(default=60, ge=0, le=120)
    concurrency: Literal[1] = 1


class MultimodalConfig(Record):
    model: GenerativeModel = Field(default_factory=GenerativeModel)
    policy: RequestPolicy = Field(default_factory=RequestPolicy)
    seed: int = Field(default=20261128, ge=0, le=2**32 - 1)
    repeat_count: int = Field(default=2, ge=1, le=5)
    selection: Literal["all", "pilot"] = "all"
    output: str = "results/m2-mock"
    protocol: Literal["synthetic-evidence-1.0", "controlled-evidence-1.0"] = (
        "synthetic-evidence-1.0"
    )

    @model_validator(mode="after")
    def authorization(self) -> Self:
        p = self.policy
        if self.model.provider != "mock" and p.allow_external:
            if p.free_tier_confirmed:
                if self.model.provider not in {"groq", "gemini"} or p.max_spend_usd != 0:
                    raise ValueError("Free-tier profile requires Groq/Gemini and zero paid budget")
            elif not (p.max_spend_usd and p.cost_bound_per_attempt_usd and p.pricing_provenance):
                raise ValueError("Paid calls require a budget, per-attempt bound and provenance")
        return self


class InterventionEvidence(Record):
    version: Literal["1.0"] = "1.0"
    status: Literal["retained", "removed", "uncertain", "altered"]
    rationale: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    seed: int = Field(ge=0, le=2**32 - 1)
    operation: str
    parameters: dict
    support: str
    support_sha256: str
    changed_support: str
    changed_support_sha256: str
    evidence_support: str
    evidence_support_sha256: str
    area_fraction: float = Field(ge=0, le=1)
    matched_to: str | None = None
    pair_id: str


class SceneCondition(Record):
    sample_id: str
    task: Task
    split: Literal["development", "held_out"]
    kind: ConditionKind
    prompt: str
    choices: list[str]
    answerable: bool | None
    expected: str | None
    image: str | None
    image_sha256: str | None
    evidence_box: Box
    intervention_box: Box | None = None
    intended_pixels: int = Field(default=0, ge=0)
    changed_pixels: int = Field(default=0, ge=0)
    coordinate_system: Literal["canonical_pixels"] = "canonical_pixels"
    annotation: Literal["deterministic_construction"] = "deterministic_construction"
    intervention: InterventionEvidence | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (self.answerable is True) != (self.expected is not None):
            raise ValueError("Answerability and ground truth disagree")
        if self.intervention:
            state = self.intervention.status
            if (state == "uncertain") != (self.answerable is None):
                raise ValueError("Uncertain evidence requires unknown answerability")
            if state == "removed" and self.answerable is not False:
                raise ValueError("Removed evidence must be unanswerable")
            if state in {"retained", "altered"} and self.answerable is not True:
                raise ValueError("Retained or constructed altered evidence must be answerable")
            if self.changed_pixels > self.intended_pixels:
                raise ValueError("Changed support exceeds intended support")
            if (
                abs(
                    self.intervention.area_fraction
                    - self.intended_pixels / (self.intervention.width * self.intervention.height)
                )
                > 1e-12
            ):
                raise ValueError("Area fraction disagrees with support count")
        if self.expected is not None and self.expected not in self.choices:
            raise ValueError("Ground truth outside allowed answers")
        if (self.image is None) != (self.image_sha256 is None):
            raise ValueError("Image and checksum must coexist")
        return self


class GenerativeResponse(Record):
    kind: Literal["generative"] = "generative"
    text: str = Field(max_length=65536)
    finish_reason: str
    refusal: bool = False
    returned_model: str
    usage: dict[str, int] | None = None
    # Raw successful API JSON retained locally, never HTTP headers or error bodies.
    raw: dict


class NormalizedAnswer(Record):
    parser_version: Literal["bounded-token-1.0"] = "bounded-token-1.0"
    status: Literal["answer", "abstention", "invalid", "refusal", "truncated", "empty"]
    answer: str | None = None


class RequestFailure(Record):
    code: Literal[
        "authentication",
        "invalid_request",
        "rate_limit",
        "server",
        "transport",
        "timeout",
        "malformed",
        "resource",
        "budget",
        "cancelled",
        "deadline",
        "not_executed",
    ]
    retryable: bool = False
    uncertain_completion: bool = False


class Attempt(Record):
    number: int = Field(ge=1)
    started_at: str
    latency_seconds: float = Field(ge=0)
    failure: RequestFailure | None = None
    reserved_usd: float = Field(default=0, ge=0)
    retry_after_seconds: float | None = Field(default=None, ge=0)


class GenerativeObservation(Record):
    id: str
    sample_id: str
    condition: ConditionKind
    replicate: int = Field(ge=0)
    request_sha256: str
    attempts: list[Attempt]
    response: GenerativeResponse | None = None
    normalized: NormalizedAnswer | None = None
    failure: RequestFailure | None = None

    @model_validator(mode="after")
    def exclusive(self) -> Self:
        if (self.response is None) == (self.failure is None):
            raise ValueError("Exactly one response or failure is required")
        if (self.response is None) != (self.normalized is None):
            raise ValueError("Only observed responses have scientific outcomes")
        return self


class RateMetric(Record):
    id: str
    version: Literal["1.0", "1.1"] = "1.0"
    population: str
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)
    value: float | None
    unavailable_reason: str | None = None
