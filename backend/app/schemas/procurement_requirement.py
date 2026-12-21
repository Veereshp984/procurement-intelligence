
from typing import Literal, Any

from pydantic import BaseModel, ConfigDict, Field


ValueType = Literal[
    "numeric",
    "boolean",
    "text",
    "set",
    "duration",
    "range",
    "compound",
    "structured",
]

ComparisonMethod = Literal[
    "numeric",
    "boolean",
    "exact_text",
    "semantic_text",
    "set_contains",
    "duration",
    "range",
    "compound",
    "structured",
]


class ProcurementRequirementCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = None
    category: str = Field(max_length=50)

    concept: str | None = Field(default=None, max_length=150)
    value_type: ValueType = "text"
    comparison_method: ComparisonMethod = "semantic_text"

    operator: str | None = Field(default=None, max_length=30)
    expected_value: str = Field(min_length=1, max_length=255)
    expected_value_data: dict[str, Any] | list[Any] | None = None
    unit: str | None = Field(default=None, max_length=50)

    is_mandatory: bool = True
    weight: float = Field(default=1.0, gt=0)
    evidence_required: bool = True


class ProcurementRequirementUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    category: str | None = Field(default=None, max_length=50)

    concept: str | None = Field(default=None, max_length=150)
    value_type: ValueType | None = None
    comparison_method: ComparisonMethod | None = None

    operator: str | None = Field(default=None, max_length=30)
    expected_value: str | None = Field(default=None, min_length=1, max_length=255)
    expected_value_data: dict[str, Any] | list[Any] | None = None
    unit: str | None = Field(default=None, max_length=50)

    is_mandatory: bool | None = None
    weight: float | None = Field(default=None, gt=0)
    evidence_required: bool | None = None


class ProcurementRequirementResponse(BaseModel):
    id: int
    session_id: int
    name: str
    description: str | None
    category: str

    concept: str | None
    value_type: str
    comparison_method: str

    operator: str | None
    expected_value: str
    expected_value_data: dict[str, Any] | list[Any] | None
    unit: str | None

    is_mandatory: bool
    weight: float
    evidence_required: bool

    model_config = ConfigDict(from_attributes=True)
