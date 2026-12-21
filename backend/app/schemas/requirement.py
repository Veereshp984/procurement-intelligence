
from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal


class RequirementCreate(BaseModel):
    name: str
    description: Optional[str] = None
    category: str = "technical"
    operator: str = ">="
    expected_value: str
    unit: Optional[str] = None
    is_mandatory: bool = True
    weight: Decimal = Field(default=1, gt=0)


class RequirementUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    operator: Optional[str] = None
    expected_value: Optional[str] = None
    unit: Optional[str] = None
    is_mandatory: Optional[bool] = None
    weight: Optional[Decimal] = Field(default=None, gt=0)
