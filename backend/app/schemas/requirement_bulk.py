
from pydantic import BaseModel

from app.schemas.procurement_requirement import (
    ProcurementRequirementCreate
)


class RequirementBulkCreate(BaseModel):
    requirements: list[ProcurementRequirementCreate]
