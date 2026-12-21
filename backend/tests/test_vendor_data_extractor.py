
from app.ai.extraction.vendor_data_extractor import extract_vendor_data


sample_document = """
[Page 1]

DELL TECHNOLOGIES
COMMERCIAL QUOTATION

Quotation Number: DELL-2026-101

Supplier: Dell Technologies
Customer: ABC Enterprises

Product: Dell Latitude Business Laptop

Processor: Intel Core i7-1365U
Memory: 16 GB DDR5 RAM
Storage: 512 GB SSD
Display: 14 inch FHD
Operating System: Windows 11 Pro

Unit Price: INR 65,000
Discount: INR 2,000
GST: 18%

Warranty: 3 Years
Delivery Period: 15 Days
Delivery Location: Bengaluru

Payment Terms: 30 days from invoice
Advance Payment: 20%
"""

result = extract_vendor_data(sample_document)

print("Vendor:", result.vendor_name)
print("Document Type:", result.document_type)

for field in result.extracted_fields:
    print(f"\nField: {field.field_name}")
    print(f"Extracted Value: {field.extracted_value}")
    print(f"Normalized Value: {field.normalized_value}")
    print(f"Unit: {field.unit}")
    print(f"Measurement Type: {field.measurement_type}")
    print(f"Confidence: {field.confidence_score}")
    print(f"Evidence: {field.evidence_text}")
    print(f"Page: {field.page_number}")
