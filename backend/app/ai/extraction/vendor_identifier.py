
import json
import logging
from groq import Groq
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.llm_service import create_chat_completion

class VendorIdentificationResult(BaseModel):
    vendor_name: str | None = None
    customer_name: str | None = None
    identification_evidence: str | None = None
    confidence: float = Field(ge=0, le=1)


client = Groq(api_key=settings.GROQ_API_KEY)



logger = logging.getLogger(__name__)


def identify_vendor(document_text: str) -> VendorIdentificationResult:
    """
    Identify the company issuing a procurement quotation.

    Returns:
        VendorIdentificationResult containing:
        - vendor_name
        - customer_name
        - identification_evidence
        - confidence
    """

    if not document_text or not document_text.strip():
        raise ValueError("Document text is empty")

    logger.info(
        "Starting vendor identification. Document text length: %d",
        len(document_text)
    )

    prompt = f"""
You are a precise vendor identification system for procurement documents.

Your task is to identify the company that ISSUED the quotation
and is acting as the SELLER or SUPPLIER.

IMPORTANT RULES:

1. Examine the beginning of the document carefully.
2. The company name in the quotation letterhead or supplier
   header is usually the vendor.
3. Give strong priority to company names appearing at the
   beginning of the document.
4. Distinguish the supplier from the buyer, customer,
   quotation recipient, and delivery address.
5. Do not select a company merely because its name appears
   in the document.
6. Never select a buyer or customer as the vendor.
7. The vendor_name must match the actual company identified
   in the document.
8. identification_evidence must contain the exact text
   supporting the vendor_name.
9. If the vendor cannot be identified reliably, return null.
10. Never invent a company name.
11. Return confidence as a numeric value between 0.0 and 1.0.
12. Return customer_name as null if the buyer cannot be identified.
13. Do not confuse quotation recipient details with supplier details.

Return valid JSON:
{{
    "vendor_name": "Supplier company name or null",
    "customer_name": "Buyer company name or null",
    "identification_evidence": "Exact supporting text",
    "confidence": 0.0
}}

DOCUMENT:
{document_text}
"""

    try:
        # Step 1: Call Groq API
        logger.info("Calling Groq for vendor identification")

        response = create_chat_completion(
            client,
            model="openai/gpt-oss-20b",
            messages=[
                {
                "role": "user",
                "content": prompt
                }
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        logger.info("Groq API call successful")

        # Step 2: Validate API response
        if not response.choices:
            raise ValueError("Groq returned no response choices")

        choice = response.choices[0]

        if choice.finish_reason == "length":
            raise ValueError(
                "Groq response was truncated due to token limit"
            )

        response_content = choice.message.content

        if not response_content:
            raise ValueError("Groq returned an empty response")

        logger.info(
            "Vendor identification response received. Finish reason: %s",
            choice.finish_reason
        )

        # Step 3: Parse JSON response
        try:
            result = json.loads(response_content)

        except json.JSONDecodeError as error:
            logger.error(
                "Invalid JSON returned by Groq: %s",
                error
            )
            raise ValueError(
                "Groq returned invalid JSON for vendor identification"
            ) from error

        if not isinstance(result, dict):
            raise ValueError(
                "Vendor identification response must be a JSON object"
            )

        logger.info(
            "LLM JSON parsed successfully. Fields returned: %s",
            list(result.keys())
        )

        # Step 4: Validate Pydantic response
        try:
            validated_result = VendorIdentificationResult.model_validate(
                result
            )

        except Exception as error:
            logger.exception(
                "Vendor identification Pydantic validation failed"
            )
            raise ValueError(
                f"Invalid vendor identification response: {error}"
            ) from error

        # Step 5: Validate confidence
        if not 0.0 <= validated_result.confidence <= 1.0:
            raise ValueError(
                "Vendor identification confidence must be between 0 and 1"
            )

        # Step 6: Log identification result
        logger.info(
            "Vendor identification completed. Vendor: %s, Confidence: %.2f",
            validated_result.vendor_name,
            validated_result.confidence
        )

        return validated_result

    except Exception:
        logger.exception(
            "Vendor identification failed inside identify_vendor()"
        )
        raise
