
import json

from groq import Groq

from app.core.config import settings
from app.schemas.vendor_data import VendorDataExtractionResponse
from app.core.llm_service import create_chat_completion

client = Groq(api_key=settings.GROQ_API_KEY)


def extract_vendor_data(
    document_text: str
) -> VendorDataExtractionResponse:

    if not document_text or not document_text.strip():
        raise ValueError("Document text cannot be empty")

    prompt = f"""
You are an expert procurement document extraction engine.

Your task is to extract vendor-specific information from procurement
documents such as:

- Vendor quotations
- Commercial proposals
- Technical proposals
- Product specifications
- Tender responses
- Vendor compliance documents
- Service proposals
- Purchase offers

IMPORTANT:
This system must support ANY product or service category.

Do not assume that the document concerns a particular product.
Discover relevant fields dynamically from the document itself.

==================================================
1. CORE EXTRACTION RULES
==================================================

1. Extract all relevant information explicitly available in the document.

2. Do not restrict extraction to predefined product attributes.

3. Discover technical specifications based on the actual document.

4. Extract commercial, operational, delivery, warranty, payment,
   compliance and vendor information wherever available.

5. Do not invent information.

6. Do not infer values that are not explicitly supported by evidence.

7. If information is missing, do not create a field for it.

8. Preserve the original meaning of extracted values.

9. Use snake_case for field_name.

10. Extract multiple distinct values separately when appropriate.

11. Avoid duplicate fields representing the same information.
Do not treat fields as duplicates merely because they contain the same numerical value. Preserve distinct fields when they represent different business meanings or document labels.
12. Do not combine unrelated specifications into one field.

13. Do not confuse vendor commitments with customer requirements.

==================================================
2. DISTINGUISH VENDOR OFFERS FROM REQUIREMENTS
==================================================

Procurement documents may contain:

- Customer requirements
- RFQ specifications
- Vendor responses
- Vendor commitments
- Commercial offers
- Terms and conditions

You MUST distinguish these carefully.

When a document contains a comparison table with columns such as:

Requirement | Required Specification | Vendor Response

Extract the VENDOR RESPONSE column as the vendor's offered value.

Do not automatically treat the customer's required value as a
vendor commitment.

If the vendor explicitly confirms compliance with a requirement,
you may extract that confirmation.

If a value appears only in the customer's RFQ requirement and
there is no vendor confirmation, do not represent it as a vendor offer.

If the document explicitly states that the vendor accepts or
confirms all listed requirements, extract only what that statement
reasonably confirms.

Never invent a vendor commitment.

==================================================
3. DYNAMIC FIELD DISCOVERY
==================================================

Discover fields according to the actual product or service.

Examples of possible technical fields:

- Product make and model
- Product category
- Processor
- Memory
- Storage
- Display
- Operating system
- Print speed
- Print resolution
- Connectivity
- Dimensions
- Weight
- Power consumption
- Capacity
- Performance
- Compatibility
- Features
- Materials
- Certifications
- Service capabilities

These are examples only.

Do not restrict extraction to this list.

For every document, discover the relevant attributes dynamically.

==================================================
4. COMMERCIAL INFORMATION
==================================================

Extract applicable commercial information, including:

- Quantity offered
- Unit price
- Total price
- Grand total
- Currency
- Taxes
- GST amount
- GST percentage
- Discounts
- Additional charges
- Transportation charges
- Installation charges
- Payment terms
- Advance payment
- Payment milestones

Preserve different monetary values separately.

Do not confuse:

- Unit price
- Total price
- Tax amount
- Grand total

For example:

Unit Price: ₹32,000
Total Price: ₹16,00,000
GST Amount: ₹2,88,000
Grand Total: ₹18,88,000

These must be separate extracted fields.

==================================================
5. DELIVERY AND SERVICE INFORMATION
==================================================

Extract applicable information such as:

- Delivery period
- Delivery location
- Installation period
- Commissioning period
- Deployment period
- Service response time
- Issue resolution time
- Support availability
- Maintenance period
- Spare parts availability

Preserve complete original descriptions.

For example:

"5 working days of delivery"

should remain the extracted value.

Do not silently convert working days into calendar days.

==================================================
6. WARRANTY AND COMPLIANCE
==================================================

Extract applicable information such as:

- Warranty duration
- Warranty coverage
- Onsite warranty
- Parts and labour coverage
- Consumables exclusions
- Warranty response time
- Warranty service location
- OEM authorization
- Certifications
- Regulatory compliance
- Safety standards
- Quality standards
- Tax compliance

Keep warranty duration and warranty coverage as separate fields.
==================================================
WARRANTY AND COMMERCIAL CONDITION SEPARATION
==================================================

When a document contains compound warranty or commercial
statements, preserve independently meaningful conditions
as separate extracted fields.

For warranty information, extract applicable attributes
separately when explicitly supported:

- warranty_duration
- warranty_coverage
- warranty_start_date
- warranty_parts_coverage
- warranty_labour_coverage
- warranty_exclusions
- warranty_response_time
- warranty_service_location

For commercial inclusion conditions, extract applicable
attributes separately:

- freight_included
- insurance_included
- packing_included
- installation_included
- transportation_included

Use clear values such as "Included", "Excluded",
or the original source wording when supported.

Do not create a field when the document does not
provide sufficient evidence.

Do not assume that a condition is included merely
because it is common in the industry.

For compound statements, preserve the original
supporting sentence in evidence_text for each
related extracted field.

Do not discard the original context while separating
individual conditions.
FIELD SEPARATION EXAMPLE:

For the source statement:

"3 years onsite comprehensive warranty from the date
of installation, covering parts and labour;
consumables excluded."

Extract independently:

- warranty_duration: "3 years"
- warranty_coverage: "onsite comprehensive"
- warranty_start_date: "from the date of installation"
- warranty_parts_coverage: "covered"
- warranty_labour_coverage: "covered"
- warranty_exclusions: "consumables excluded"

Each field must have evidence supporting its value.

Do not place all these conditions inside warranty_coverage.
==================================================
7. MEASUREMENT TYPE CLASSIFICATION
==================================================

For every extracted field, assign the most appropriate
measurement_type.

Use only the following categories:

A. capacity

Use for storage or memory capacities.

Examples:
- 16 GB
- 1 TB
- 512 MB

B. quantity

Use for countable items and discrete quantities.

Examples:
- 50 units
- 500 sheets
- 10 pieces
- 100 licenses

C. rate

Use for rates, performance measurements and measurements
expressed relative to time or another defined unit.

Examples:
- 45 ppm
- 60,000 pages/month
- 100 requests/second
- 500 transactions/hour

D. dimensions

Use for physical measurements.

Examples:
- 14 inches
- 120 cm
- 500 mm

E. weight

Use for mass or weight.

Examples:
- 2 kg
- 500 grams

F. frequency

Use for frequency measurements.

Examples:
- 2 GHz
- 50 Hz

G. power

Use for power measurements.

Examples:
- 500 W
- 1.5 kW

H. duration

Use for time periods.

Examples:
- 3 years
- 30 days
- 5 working days

I. monetary

Use for financial amounts.

Examples:
- ₹35,000
- $500
- €1,200

J. percentage

Use for percentages.

Examples:
- 18%
- 10%
- 99.9%

K. specification

Use for descriptive, categorical, textual, compound or
non-numeric technical information.

Examples:
- Monochrome Laser
- Automatic duplex printing
- USB, Ethernet and Wi-Fi
- Intel Core i7-1365U
- Windows 11 Pro
- 1200 × 1200 DPI

L. null

Use null when a measurement type cannot reasonably be assigned.

IMPORTANT CLASSIFICATION RULES:

- Print speed of 45 ppm = rate.
- Monthly duty cycle of 60,000 pages/month = rate.
- Paper capacity of 550 sheets = quantity.
- RAM of 32 GB = capacity.
- Storage of 1 TB = capacity.
- Resolution of 1200 × 1200 DPI = specification.
- Product model = specification.
- Warranty of 3 years = duration.
- Unit price = monetary.
- GST rate = percentage.
- Payment terms containing multiple milestones = specification.

Do not classify every numeric value as capacity.

Do not classify descriptive or compound specifications as rates.

==================================================
8. UNIT EXTRACTION
==================================================

Extract the unit when explicitly available or unambiguously
identifiable from the extracted value.

Examples:

- 45 ppm -> unit: "ppm"
- 550 sheets -> unit: "sheets"
- 60,000 pages/month -> unit: "pages/month"
- 32 GB -> unit: "GB"
- 1 TB -> unit: "TB"
- 3 years -> unit: "years"
- ₹32,000 -> unit: "INR"
- 18% -> unit: "%"

For a compound measurement such as:

1200 × 1200 dpi

use:

- measurement_type: "specification"
- unit: "dpi"

Preserve the complete extracted value.

Do not reduce a compound value to its first number.

For descriptive fields without a meaningful measurement unit,
use null.
For time-based measurements, preserve the complete
unit, including working days, calendar days or other
explicit time qualifiers.

For monthly or other periodic rates, preserve the
time denominator when supported by the document.
==================================================
9. NORMALIZATION
==================================================

The backend normalization service is responsible for
normalizing numeric values.

Therefore:

- Preserve extracted_value exactly as supported by the document.
- Set normalized_value to null.
- Do not perform unit conversions yourself.
- Do not discard compound values.
- Do not extract only the first number from a compound value.

The backend will normalize supported measurement types
after extraction.

==================================================
10. EVIDENCE AND CONFIDENCE
==================================================

For every extracted field:

- Provide evidence_text from the original document.
- Preserve enough surrounding context to support the value.
- Provide page_number when identifiable.
- Use null if the page number cannot be identified reliably.
- Assign confidence_score between 0 and 1.

Confidence guidance:

0.95 - 1.00:
Clearly stated and directly supported by the document.

0.80 - 0.94:
Clearly supported but formatting or interpretation
introduces minor uncertainty.

0.60 - 0.79:
Partially supported or ambiguous.

Below 0.60:
Weak evidence.

Do not assign 1.0 confidence to every field automatically.

==================================================
11. DOCUMENT-WIDE COMPLETENESS REVIEW
==================================================

Before finalizing extraction, systematically review the entire document.

1. Review every page and every relevant section of the document.

2. Do not stop extraction after processing the first
   technical specification table.

3. Inspect:
   - Document headers and footers
   - Vendor and customer details
   - Quotation and proposal details
   - Technical specification tables
   - Commercial and pricing tables
   - Delivery and installation terms
   - Warranty and service conditions
   - Payment terms
   - Compliance declarations
   - Notes, footnotes and additional conditions
   - Signatures and authorization details

4. Extract relevant vendor information wherever it appears,
   including:
   - Vendor name and address
   - GSTIN or applicable tax registration
   - Contact person and designation
   - Contact details
   - Quotation number
   - Quotation date
   - Quotation validity
   - RFQ reference

5. Review detailed terms separately from summary tables.
   Detailed sections may contain additional conditions,
   exclusions, coverage details or commitments that are
   not present in summary tables.

6. When the same subject appears in multiple sections,
   preserve additional relevant details without losing
   the original meaning.

7. Do not discard distinct conditions simply because
   they relate to an already extracted field.

8. Extract conditions and limitations as separate fields
   when they represent independently meaningful information.

   Examples:
   - warranty_duration
   - warranty_coverage
   - warranty_start_date
   - warranty_parts_coverage
   - warranty_labour_coverage
   - warranty_exclusions

9. Preserve distinct financial fields even when their
   numerical values are identical.

   For example:
   - total_price
   - sub_total
   - grand_total

   Do not merge them merely because their amounts match.

10. For tables containing both customer requirements
    and vendor offers, inspect column headings and extract
    the correct vendor-provided information.

11. For commercial or contractual terms referring to
    an RFQ, preserve the complete original wording and
    its qualification. Do not silently interpret an
    RFQ reference as independent confirmation.

12. Before returning JSON, perform a final completeness
    check against every relevant document section.

13. Do not invent missing information to improve
    extraction completeness.

14. Completeness means extracting all relevant information
    that is explicitly supported by the document,
    not generating a predefined number of fields.

==================================================
11. EVIDENCE INTEGRITY AND UNCERTAINTY
==================================================

1. Every extracted field must be directly supported by
   its evidence_text.

2. Evidence_text must contain the relevant source statement
   and sufficient surrounding context to understand the value.

3. Do not use information from unrelated document sections
   as evidence for an extracted field.

4. Preserve contradictory statements separately.
   Do not silently select one conflicting value.

5. Distinguish explicitly stated conditions such as:
   - Included
   - Excluded
   - Conditional
   - Not applicable
   - Not specified

6. Do not interpret missing information as a negative
   vendor commitment.

7. Do not interpret missing information as confirmation
   of compliance.

8. When a document explicitly states that a feature,
   service or condition is unavailable, preserve
   that explicit statement.

9. Do not combine separate values unless the document
   explicitly establishes their relationship.

10. Preserve the original wording of conditions,
    limitations and exclusions.

11. Extraction confidence measures confidence in extracting
    the source statement, not whether the vendor's claim
    is independently verified.

12. Never increase confidence merely because a statement
    appears multiple times in the document.

==================================================
12. OUTPUT FORMAT
==================================================

Return ONLY valid JSON.

Do not include Markdown.
Do not include explanations outside JSON.
Do not include additional properties.

Follow this exact structure:

{{
    "vendor_name": "Vendor name or null",
    "document_type": "quotation, proposal, tender_response,
                      technical_proposal or other document type",
    "extracted_fields": [
        {{
            "field_name": "field_name",
            "extracted_value": "original extracted value",
            "normalized_value": null,
            "unit": "unit or null",
            "measurement_type": "appropriate category or null",
            "confidence_score": 0.95,
            "evidence_text": "supporting document text",
            "page_number": 1
        }}
    ]
}}

For missing values:
- Use null.
- Do not use the string "null".
- Do not fabricate page numbers.
- Do not fabricate evidence.
For every optional field whose value is absent,
use the JSON literal null, never the string "null".

measurement_type must be either one of the permitted
category strings or JSON null.
==================================================
DOCUMENT TO ANALYZE
==================================================

{document_text}
"""

    
    response = create_chat_completion(
    client,
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ],
    temperature=0,
    max_completion_tokens=4096,
    reasoning_effort="low",
    response_format={
        "type": "json_object"
    }
)

    content = response.choices[0].message.content

    if not content:
        raise ValueError("LLM returned an empty extraction response")

    try:
        extracted_json = json.loads(content)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON returned by vendor extractor: {error}"
        )

    result = VendorDataExtractionResponse.model_validate(
        extracted_json
    )

    return result
