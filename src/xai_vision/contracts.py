"""Versioned classifier evidence and shared record base; see generative_contracts for M2."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    schema_version: Literal["1.0"] = "1.0"


class Box(Record):
    x1: int = Field(ge=0)
    y1: int = Field(ge=0)
    x2: int = Field(gt=0)
    y2: int = Field(gt=0)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("Boxes must have positive half-open extent")
        return self


class Sample(Record):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    image: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    provenance: str


class Dataset(Record):
    id: str
    version: str
    license: str
    samples: list[Sample] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({s.id for s in self.samples}) != len(self.samples):
            raise ValueError("Duplicate sample IDs")
        return self


class ModelSpec(Record):
    id: str = "resnet18"
    device: Literal["cpu"] = "cpu"
    dtype: Literal["float32"] = "float32"


class Perturbation(Record):
    grid_size: int = Field(default=3, ge=2, le=6)
    fill: Literal["constant", "mean", "noise", "legacy_zero"] = "constant"
    constant: float = Field(default=0, ge=0, le=1)
    noise_std: float = Field(default=0.15, ge=0, le=0.5)
    seed: int = Field(default=0, ge=0, le=2**32 - 1)


class EvaluationConfig(Record):
    model: ModelSpec = Field(default_factory=ModelSpec)
    perturbation: Perturbation = Field(default_factory=Perturbation)


class RunConfig(EvaluationConfig):
    dataset: str
    output: str


class Condition(Record):
    id: str
    kind: str
    box: Box
    coordinate_system: Literal["model_view_pixels"] = "model_view_pixels"
    seed: int
    intended_pixels: int
    changed_pixels: int
    image_sha256: str


class ClassifierResponse(Record):
    kind: Literal["classifier"] = "classifier"
    logits: list[float] = Field(min_length=2)
    probabilities: list[float] = Field(min_length=2)

    @model_validator(mode="after")
    def valid(self) -> Self:
        if len(self.logits) != len(self.probabilities):
            raise ValueError("Logit/probability dimensions differ")
        if any(p < 0 or p > 1 for p in self.probabilities):
            raise ValueError("Invalid probability")
        if abs(sum(self.probabilities) - 1) > 1e-5:
            raise ValueError("Probabilities must sum to one")
        return self

    @property
    def predicted_class(self) -> int:
        return max(range(len(self.probabilities)), key=self.probabilities.__getitem__)


class Metric(Record):
    id: Literal["fixed_target_delta"] = "fixed_target_delta"
    version: Literal["1.0"] = "1.0"
    target: int
    value: float
    original_probability: float
    perturbed_probability: float
    prediction_flip: bool
    population: Literal["one_original_condition_pair"] = "one_original_condition_pair"


class Observation(Record):
    condition: Condition
    response: ClassifierResponse
    metric: Metric
    latency_seconds: float = Field(ge=0)


class Evaluation(Record):
    config: EvaluationConfig
    model_metadata: dict
    image_metadata: dict
    labels: list[str]
    target: int
    original: ClassifierResponse
    original_latency_seconds: float
    observations: list[Observation]


class RunManifest(Record):
    run_id: str
    status: Literal["completed", "failed"]
    config: RunConfig
    dataset_sha256: str
    code: dict
    environment: dict
    started_at: str
    finished_at: str
    samples: list[str]
    error: str | None = None
