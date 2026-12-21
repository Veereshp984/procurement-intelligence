
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AnalysisSessionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None


class AnalysisSessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    status: str | None = None


class AnalysisSessionResponse(BaseModel):
    id: int
    title: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
