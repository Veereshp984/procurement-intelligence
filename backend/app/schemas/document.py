
from datetime import datetime

from pydantic import BaseModel, ConfigDict,Field



class DocumentResponse(BaseModel):
    id: int
    session_id: int
    vendor_id: int | None
    document_type: str
    original_filename: str
    stored_filename: str
    file_type: str
    file_size: int
    processing_status: str
    uploaded_at: datetime

    detected_vendor_name: str | None = None
    vendor_identification_status: str = "pending"
    vendor_identification_confidence: float | None = None
    vendor_identification_evidence: str | None = None

    model_config = ConfigDict(from_attributes=True)



class DocumentProcessingResponse(BaseModel):
    id: int
    original_filename: str
    processing_status: str
    extracted_text_length: int
    processed_at: datetime | None
    
    
class VendorIdentificationResponse(BaseModel):
    id: int
    original_filename: str
    detected_vendor_name: str | None
    vendor_identification_status: str
    vendor_identification_confidence: float | None
    vendor_identification_evidence: str | None
    
    
class VendorConfirmationRequest(BaseModel):
    vendor_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=200
    )