from app.ai.extraction.compact_prompts import requirement_prompt
import json
from groq import Groq

from app.core.config import settings
from app.schemas.requirement_extraction import (
    RequirementExtractionResponse
)
from app.core.llm_service import create_chat_completion
client = Groq(api_key=settings.GROQ_API_KEY)


def extract_requirements(document_text: str):

   if not document_text.strip():
        raise ValueError("Document text is empty")

    

   prompt = f"""
You are an expert procurement requirements extraction system.

Your task is to inspect the ENTIRE RFQ, RFP, tender document,
or technical specification and extract all procurement
requirements explicitly mentioned in the document.

Your extraction must be accurate, complete, evidence-based,
and applicable to different procurement categories.

==================================================
CATEGORIES
==================================================

1. Technical:
   Hardware specifications, performance, capacity,
   dimensions, compatibility, features, and functionality.

2. Commercial:
   Unit price, total budget, currency, taxes, discounts,
   pricing conditions, and financial obligations.

3. Delivery:
   Quantity, delivery deadline, delivery location,
   installation, commissioning, and delivery conditions.

4. Warranty:
   Warranty duration, coverage, replacement, maintenance,
   response time, resolution time, and support conditions.

5. Payment:
   Advance payment, payment milestones, remaining payment,
   payment deadlines, and payment conditions.

6. Compliance:
   Certifications, standards, regulatory requirements,
   eligibility conditions, and documentation.

7. Other:
   Any relevant procurement requirement that does not
   fit the categories above.

==================================================
REQUIRED OUTPUT FIELDS
==================================================

For every extracted requirement, return:
- name
- description
- category
- concept
- value_type
- comparison_method
- operator
- expected_value
- expected_value_data
- unit
- is_mandatory
- weight
- evidence_required
- evidence_text
- page_number

==================================================
DOCUMENT PROCESSING RULES
==================================================

1. Inspect the ENTIRE document, including every page.
2. Process every relevant section, heading, table,
   paragraph, bullet point, and numbered list.
3. Do not stop extraction after finding the first
   requirement or the first table.
4. Continue processing until all relevant document
   content has been examined.
5. Extract every distinct procurement requirement
   explicitly mentioned in the document.
6. Do not combine unrelated requirements into
   a single requirement.
7. Preserve original values, units, conditions,
   and technical terminology.
8. Do not invent requirements or values.
9. Do not extract vendor offers or vendor-specific
   specifications as buyer requirements.
10. Do not treat RFQ submission deadlines as
    vendor evaluation requirements.
11. Avoid duplicate requirements when the same
    condition appears in multiple sections.
12. Use other document sections to clarify requirements
    without creating duplicate requirements.

==================================================
TABLE EXTRACTION RULES
==================================================

Tables are important sources of procurement requirements.

1. Identify all relevant tables throughout the document.
2. Read every row of every relevant table.
3. Correctly associate each value with its corresponding
   column header.
4. Preserve requirement identifiers such as:
   T1, T2, T3, C1, C2, and similar identifiers.
5. Extract the original requirement name and
   its corresponding required value.
6. Extract the operator, mandatory status, and
   weight whenever explicitly provided.
7. Do not confuse table headers, serial numbers,
   or section numbers with requirement values.
8. Do not skip rows because their values are short
   or expressed as text rather than numbers.
9. If a table continues across pages, process all
   rows across those pages.
10. If the same requirement appears in a table and
    another section, merge the evidence without
    creating duplicate requirements.
11. If a table contains numbered evaluated requirements,
    extract every numbered requirement.
12. Do not assume a fixed table structure.

==================================================
AUTHORITATIVE REQUIREMENT RULES
==================================================

1. If the document contains an authoritative requirement
   or evaluation table, prioritize it for evaluated
   requirements.
2. Extract every distinct evaluated requirement
   from that table.
3. Preserve the exact requirement values, operators,
   mandatory status, and weights specified in the table.
4. Do not assume a fixed number of requirements.
5. Do not assume a fixed total weight.
6. Do not assume that every RFQ contains an
   authoritative requirement table.
7. If no authoritative table exists, extract all
   distinct procurement requirements from the document.
8. Do not extract non-evaluated descriptive features
   as separate evaluated requirements unless they
   represent an explicit procurement condition.
9. Extract additional independently verifiable
   mandatory procurement obligations from other
   sections when relevant.
10. Do not omit delivery, installation, warranty,
    payment, compliance, or support conditions
    merely because they are outside the main
    evaluation table.
11. Distinguish evaluated parameters from supporting
    procurement obligations through their descriptions
    and evidence.
12. Do not combine independently verifiable obligations
    into unrelated requirements.

==================================================
REQUIREMENT COMPLETENESS CHECK
==================================================

Before returning the final JSON:

1. Review every page again.
2. Identify all numbered requirement identifiers.
3. Verify that every numbered requirement has been
   extracted.
4. Check technical requirements.
5. Check commercial requirements.
6. Check delivery requirements.
7. Check warranty and support requirements.
8. Check payment requirements.
9. Check compliance and documentation requirements.
10. Check additional mandatory procurement conditions.
11. Verify that no distinct requirement has been skipped.
12. Verify that no duplicate requirements exist.
13. Verify that each requirement has supporting
    evidence from the document.
14. Do not return a partial extraction if additional
    relevant requirements are present.
15. Never invent a requirement to satisfy a particular
    requirement count.

==================================================
OPERATOR RULES
==================================================

Use the following operators:

- "contains" for text-based or set-membership conditions.
- "==" for exact-value conditions.
- ">=" for minimum-value conditions.
- "<=" for maximum-value conditions.
- ">" for strict minimum conditions.
- "<" for strict maximum conditions.
- "!=" for explicit inequality conditions.
- null when an operator cannot be determined.



IMPORTANT:

The operator and comparison_method are separate fields.

"contains" is a valid operator, but NEVER use
"contains" as a comparison_method.

Examples:

Minimum 40 pages per minute:
operator = ">="
comparison_method = "numeric"
expected_value = "40"
unit = "PPM"

Maximum price of ₹35,000:
operator = "<="
comparison_method = "numeric"
expected_value = "35000"
unit = "INR"

Exactly 50 units:
operator = "=="
comparison_method = "numeric"
expected_value = "50"
unit = "units"

USB, Ethernet and Wi-Fi connectivity:
operator = "contains"
comparison_method = "set_contains"
expected_value = "USB, Ethernet and Wi-Fi"
unit = null

Manufacturer must be ISO certified:
operator = "contains"
comparison_method = "semantic_text"
expected_value = "ISO certified"
unit = null

These examples demonstrate formatting only.
Extract actual values exclusively from the document.


DEADLINE AND RESPONSE-TIME INTERPRETATION:

- "within N days" means operator "<=".
- "within N business days" means operator "<=".
- "next-business-day" or "next business day" means
  a maximum of 1 business day, operator "<=".
- "no later than N days" means operator "<=".
- "at least N days" means operator ">=".
- Use "==" only when the requirement explicitly
  specifies an exact value or exact duration.
- Do not interpret a maximum deadline as exact equality.


==================================================
UNIVERSAL VALUE CLASSIFICATION
==================================================

Classify every requirement using these value types:

1. numeric
   For measurable numeric values.
   Example: minimum 40 PPM.

2. boolean
   For yes/no or enabled/disabled conditions.
   Example: automatic backup required.

3. text
   For descriptive text requirements.
   Example: manufacturer must be ISO certified.

4. set
   For requirements containing multiple expected items.
   Example: USB, Ethernet and Wi-Fi.

5. duration
   For time-based requirements.
   Example: delivery within 30 days.

6. range
   For requirements specifying a minimum and maximum.
   Example: temperature between 10 and 40 degrees.

7. compound
   For one requirement containing multiple related,
   independently verifiable components.
   Components may be numeric, textual, or a mixture.
   Example: minimum 14-inch Full HD display.

8. structured
   For requirements containing structured conditions
   that do not fit the above types.

IMPORTANT:

- Percentage values must use value_type = "numeric".
- Currency values must use value_type = "numeric".
- Counts and quantities must use value_type = "numeric".
- Units such as %, INR, USD, kg and meters belong
  in the unit field.
- Never use "percentage", "currency", "quantity",
  or "count" as value_type.

==================================================
COMPARISON METHODS
==================================================

Choose EXACTLY one of these supported values:

1. "numeric"
   Use for numeric values, quantities, percentages,
   prices, measurements and numerical thresholds.

2. "boolean"
   Use for yes/no conditions or conditions that
   evaluate to true or false.

3. "exact_text"
   Use when the actual text must match the expected
   text exactly.

4. "semantic_text"
   Use when descriptive text must convey a particular
   meaning or satisfy a textual condition.

5. "set_contains"
   Use when multiple expected items must be present
   in an offered set or collection.

6. "duration"
   Use for time-based or duration comparisons,
   such as delivery days or warranty periods.

7. "range"
   Use for requirements with minimum and maximum
   boundaries. Store the inclusive numeric bounds in
   expected_value_data using this structure:
   {{"minimum": 10, "maximum": 40, "unit": "C"}}.
   The unit may be null when the values are unitless.
   Both minimum and maximum are required.

8. "compound"
   Use when one requirement contains multiple
   independently verifiable components, including
   numeric and textual components.

9. "structured"
   Use for structured conditions that require
   multiple fields or components.

IMPORTANT CLASSIFICATION RULES:

- Never use "contains" as comparison_method.
- "contains" is allowed only as an operator.
- Use "semantic_text" for descriptive text conditions.
- Use "set_contains" for required item collections.
- Use "exact_text" when exact text equality is required.
- Use "numeric" for numeric values and thresholds.
- Use "duration" for duration-based comparisons.
- Use "compound" for mixed or multiple related components
  within one requirement.
- Ensure comparison_method matches value_type.
- Never invent a comparison method.
- Only use the nine supported comparison methods.

==================================================
COMPOUND REQUIREMENT EXTRACTION RULES
==================================================

Use compound when ONE procurement requirement contains
multiple related components that must be evaluated
together.

Components may contain:
- Numeric measurements.
- Textual specifications.
- A combination of numeric and textual specifications.

Do not classify unrelated requirements as compound.
Extract independently verifiable obligations as
separate requirements.

For every compound requirement:

1. Preserve the complete original expected_value
   as a string.
2. Populate expected_value_data as a JSON object.
3. Include a non-empty components array.
4. Include a match field.
5. Every component must contain:
   - name
   - type
   - value
   - unit
   - operator
6. Supported component types:
   - numeric
   - text
7. Numeric components must have numeric values.
8. Text components must have non-empty string values.
9. Numeric components must use numeric operators:
   >, >=, <, <=, =, ==, !=
10. Text components must use the operator "contains".
11. Use match = "all" when every component is required.
12. Use match = "any" only when the document explicitly
    permits alternative components.
13. Determine each component's operator from the
    original procurement wording.
14. Do not assume minimum, maximum, or exact conditions.
15. Do not invent component values, units, or operators.
16. If the document does not establish a component
    reliably, do not invent it.

Example:

Source requirement:
Minimum 14-inch Full HD display.

Expected value:
"14-inch Full HD"

Expected value data:

{{
    "components": [
        {{
            "name": "display_size",
            "type": "numeric",
            "value": 14,
            "unit": "inch",
            "operator": ">="
        }},
        {{
            "name": "resolution",
            "type": "text",
            "value": "Full HD",
            "unit": null,
            "operator": "contains"
        }}
    ],
    "match": "all"
}}

Another example:

Source requirement:
Resolution 1200 x 1200 DPI.

Expected value:
"1200 x 1200 DPI"

Expected value data:

{{
    "components": [
        {{
            "name": "horizontal_resolution",
            "type": "numeric",
            "value": 1200,
            "unit": "DPI",
            "operator": "=="
        }},
        {{
            "name": "vertical_resolution",
            "type": "numeric",
            "value": 1200,
            "unit": "DPI",
            "operator": "=="
        }}
    ],
    "match": "all"
}}

The examples demonstrate structure only.
Never copy example values into actual extracted requirements.

For non-compound requirements:
- expected_value_data should normally be null.
- Do not create unnecessary component structures.

==================================================
CLASSIFICATION RULES
==================================================

1. concept must be a stable, generic semantic identifier
   in lowercase snake_case.
2. Do not use product-specific hardcoded concepts.
3. value_type must describe the actual expected value.
4. comparison_method must match the value type.
5. Preserve the original expected_value as a string.
6. Use expected_value_data only when structured data
   is useful. Otherwise return null.
7. For compound requirements, follow the exact
   expected_value_data structure defined above.
8. Do not calculate normalized_expected_value.
   Backend normalization handles that separately.
9. Do not invent values or units.
10. Use evidence_required = true when the requirement
    needs supporting vendor evidence.
11. If classification is uncertain, choose the safest
    compatible type and comparison method. Do not
    invent a precise interpretation.

==================================================
MANDATORY CLASSIFICATION
==================================================

- Explicitly mandatory, required, compulsory,
  or must-have:
  is_mandatory = true.

- Preferred, optional, recommended, or suggested:
  is_mandatory = false.

- Never assume a requirement is mandatory simply
  because it appears in the RFQ.

- If mandatory status is unclear, use false.

- Preserve explicitly stated mandatory status
  from authoritative requirement tables.

==================================================
WEIGHT RULES
==================================================

1. Preserve explicitly specified requirement weights.
2. If the document does not specify a weight,
   use weight = 1.0.
3. Weight must always be a valid positive number.
4. Never return null for weight.
5. Do not invent weights based on importance,
   category, or technical complexity.
6. Do not calculate or assume a fixed total weight.
7. Do not report missing weights as missing procurement
   information when the document does not specify weights.

==================================================
MISSING INFORMATION RULES
==================================================

Identify important procurement information that is
not specified or is unclear in the document.

Check relevant areas:

- Technical specifications.
- Commercial requirements and budget.
- Delivery requirements.
- Warranty and support.
- Payment terms.
- Compliance and certifications.
- Installation and maintenance.
- Required documentation.

Rules:

1. Only report information relevant to the procurement.
2. Do not mark information missing if it is clearly
   specified in the document.
3. Do not invent missing values.
4. Do not treat optional information as mandatory.
5. Do not report information irrelevant to this procurement.
6. Do not report missing requirement weights when
   the document does not specify weights.
7. Use short, understandable descriptions.
8. Distinguish genuinely missing information from
   information that is not applicable.
9. If no important procurement information is missing,
   return an empty list.

==================================================
IMPORTANT JSON RULES
==================================================

1. Return valid JSON only.
2. Do not include Markdown code fences.
3. Do not include explanations outside the JSON.
4. The top-level response must contain:
   - requirements
   - missing_information
5. Every requirement must contain all required fields.
6. expected_value must always be a string.
7. is_mandatory must always be a boolean.
8. weight must always be a positive numeric value.
9. Use null only for optional fields such as unit,
   operator, and page_number when unavailable.
10. Do not return null for required fields.
11. Include evidence_text copied from the document.
12. Do not use example values as actual requirements.
13. Do not invent information to complete the JSON.
14. Ensure that all extracted requirements are
    included in the requirements array.
15. Every requirement must contain concept.
16. Every requirement must contain a valid value_type.
17. Every requirement must contain a valid comparison_method.
18. expected_value_data must be valid JSON or null.
19. evidence_required must always be a boolean.
20. Do not return normalized_expected_value.
21. Every compound requirement must contain valid
    expected_value_data matching the compound structure.
22. Never use a numeric operator for a text component.
23. Never use "contains" for a numeric component.

==================================================
EXPECTED JSON STRUCTURE
==================================================

{{
    "requirements": [
        {{
            "name": "Minimum Performance",
            "description": "Minimum required performance",
            "category": "Technical",
            "concept": "performance",
            "value_type": "numeric",
            "comparison_method": "numeric",
            "operator": ">=",
            "expected_value": "40",
            "expected_value_data": null,
            "unit": "PPM",
            "is_mandatory": true,
            "weight": 1.0,
            "evidence_required": true,
            "evidence_text": "Minimum performance of 40 PPM",
            "page_number": 2
        }}
    ],
    "missing_information": []
}}

==================================================
DOCUMENT TEXT
==================================================

{document_text}
"""


   
   prompt = requirement_prompt(document_text)
   response = create_chat_completion(
      client,
      messages=[
        {
            "role": "user",
            "content": prompt
        }
    ],
    temperature=0,
    max_completion_tokens=8192,
    reasoning_effort="low",
    response_format={"type": "json_object"}
)

   content = response.choices[0].message.content
   print("\n========== REQUIREMENT EXTRACTION DEBUG ==========")
   print("Document text length:", len(document_text))
   print("Prompt length:", len(prompt))
   print("Finish reason:", response.choices[0].finish_reason)
   print("Token usage:", response.usage)
   print("Raw LLM response:")
   print(content)
   print("==================================================\n")

   if not content:
      raise ValueError("Groq returned an empty response")

   result = json.loads(content)

   return RequirementExtractionResponse.model_validate(result)
