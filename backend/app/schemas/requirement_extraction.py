
from typing import Literal, Any

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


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


class RequirementExtractionRequest(BaseModel):
    stored_filename: str = Field(min_length=1)



class CompoundComponent(BaseModel):
    name: str = Field(min_length=1)
    type: Literal["numeric", "text"]
    value: str | int | float
    unit: str | None = None
    operator: Literal[
        ">", ">=", "<", "<=", "=", "==", "!=", "contains"
    ]

    @model_validator(mode="after")
    def validate_component_value(self):
        # Numeric component validation
        if self.type == "numeric":
            if isinstance(self.value, bool):
                raise ValueError(
                    "Numeric component cannot have a boolean value"
                )

            try:
                float(self.value)
            except (TypeError, ValueError):
                raise ValueError(
                    "Numeric component must have a numeric value"
                )

            if self.operator == "contains":
                raise ValueError(
                    "Numeric components cannot use contains"
                )

        # Text component validation
        elif self.type == "text":
            if not isinstance(self.value, str):
                raise ValueError(
                    "Text component must have a string value"
                )

            if not self.value.strip():
                raise ValueError(
                    "Text component cannot be empty"
                )

            if self.operator != "contains":
                raise ValueError(
                    "Text components must use contains"
                )

        return self


class CompoundRequirementData(BaseModel):
    components: list[CompoundComponent] = Field(min_length=1)
    match: Literal["all", "any"]


class ExtractedRequirement(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = None
    category: str

    # Semantic identity of the requirement
    concept: str = Field(min_length=2, max_length=150)

    # Comparison configuration
    value_type: ValueType
    comparison_method: ComparisonMethod
    operator: str | None = None

    # Original extracted expectation
    expected_value: str
    expected_value_data: dict[str, Any] | list[Any] | None = None
    unit: str | None = None

    # Requirement importance and evidence
    is_mandatory: bool = True
    weight: float = Field(default=1.0, gt=0)
    evidence_required: bool = True
    evidence_text: str
    page_number: int | None = None

    @field_validator("expected_value", mode="before")
    @classmethod
    def convert_expected_value_to_string(cls, value):
        if value is None:
            raise ValueError("expected_value cannot be empty")
        return str(value)

    @field_validator("concept")
    @classmethod
    def normalize_concept(cls, value):
        return value.strip().lower().replace(" ", "_")

    @field_validator("weight", mode="before")
    @classmethod
    def set_default_weight(cls, value):
        if value is None:
            return 1.0
        return value

    @model_validator(mode="after")
    def validate_compound_data(self):
        if self.comparison_method == "compound":
            if self.value_type != "compound":
                raise ValueError(
                    "Compound comparison requires value_type='compound'"
                )

            if self.expected_value_data is None:
                raise ValueError(
                    "Compound requirements must provide expected_value_data"
                )

            CompoundRequirementData.model_validate(
                self.expected_value_data
            )

        return self


class RequirementExtractionResponse(BaseModel):
    requirements: list[ExtractedRequirement]
    missing_information: list[str] = Field(default_factory=list)
