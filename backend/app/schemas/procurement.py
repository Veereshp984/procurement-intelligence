
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class ProcurementCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    quantity: int = Field(gt=0)
    budget_per_unit: Decimal = Field(gt=0)
    total_budget: Decimal = Field(gt=0)
    currency: str = "INR"
    deadline: Optional[datetime] = None




class ProcurementUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[int] = Field(default=None, gt=0)
    budget_per_unit: Optional[Decimal] = Field(default=None, gt=0)
    total_budget: Optional[Decimal] = Field(default=None, gt=0)
    currency: Optional[str] = None
    deadline: Optional[datetime] = None
