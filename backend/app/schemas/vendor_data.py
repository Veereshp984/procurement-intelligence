
from pydantic import BaseModel, Field


class ExtractedField(BaseModel):
    field_name: str = Field(min_length=1)

    extracted_value: str | None = None
    normalized_value: str | None = None
    unit: str | None = None
    measurement_type: str | None = None

    confidence_score: float = Field(ge=0, le=1)

    evidence_text: str | None = None
    page_number: int | None = Field(default=None, ge=1)


class VendorDataExtractionResponse(BaseModel):
    vendor_name: str | None = None
    document_type: str | None = None

    extracted_fields: list[ExtractedField] = Field(
        default_factory=list
    )
