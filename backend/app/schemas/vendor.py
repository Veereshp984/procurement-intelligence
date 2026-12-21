
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class VendorCreate(BaseModel):
    company_name: str
    registration_number: str
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None


class VendorUpdate(BaseModel):
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    status: Optional[str] = None



class VendorResponse(BaseModel):
    id: int
    session_id: int
    vendor_name: str
    normalized_name: str
    created_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }