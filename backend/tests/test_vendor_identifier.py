
from app.ai.extraction.vendor_identifier import identify_vendor


sample_document = """
QUOTATION

ABC Technologies Private Limited
GSTIN: 29ABCDE1234F1Z5

Quotation To:
XYZ Enterprises

Product: Laptop
Processor: Intel Core i7
RAM: 16 GB
Storage: 512 GB SSD
Price: Rs. 65,000 per unit

Delivery: 15 days
Warranty: 3 years
"""

result = identify_vendor(sample_document)

print("Vendor Name:", result.vendor_name)
print("Customer Name:", result.customer_name)
print("Evidence:", result.identification_evidence)
print("Confidence:", result.confidence)
