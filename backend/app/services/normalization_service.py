
import re

from sqlalchemy.orm import Session

from app.models.extracted_vendor_data import ExtractedVendorData


# --------------------------------------------------
# UNIT ALIASES
# --------------------------------------------------

UNIT_ALIASES = {
    # Capacity
    "mb": "mb",
    "gb": "gb",
    "tb": "tb",
    "kb": "kb",

    # Duration
    "day": "days",
    "days": "days",
    "calendar day": "days",
    "calendar days": "days",
    "week": "weeks",
    "weeks": "weeks",
    "month": "months",
    "months": "months",
    "year": "years",
    "years": "years",
    "yr": "years",
    "yrs": "years",
    "working day": "working_days",
    "working days": "working_days",
    "business day": "business_days",
    "business days": "business_days",

    # Dimensions
    "mm": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "millimetre": "mm",
    "millimetres": "mm",
    "cm": "cm",
    "centimeter": "cm",
    "centimeters": "cm",
    "centimetre": "cm",
    "centimetres": "cm",
    "m": "m",
    "meter": "m",
    "meters": "m",
    "metre": "m",
    "metres": "m",
    "inch": "inch",
    "inches": "inch",
    "in": "inch",

    # Weight
    "g": "g",
    "gram": "g",
    "grams": "g",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",

    # Frequency
    "hz": "hz",
    "khz": "khz",
    "mhz": "mhz",
    "ghz": "ghz",

    # Power
    "w": "w",
    "watt": "w",
    "watts": "w",
    "kw": "kw",
    "kilowatt": "kw",
    "kilowatts": "kw",

    # Quantity
    "unit": "units",
    "units": "units",
    "piece": "pieces",
    "pieces": "pieces",
    "pcs": "pieces",
    "sheet": "sheets",
    "sheets": "sheets",

    # Common technical units
    "ppm": "ppm",
    "pages per minute": "ppm",
    "dpi": "dpi",
    "sheets": "sheets",
    "pages": "pages",
    "pages/month": "pages/month",
    "pages per month": "pages/month",
    "seconds": "seconds",
    "second": "seconds",
    "sec": "seconds",
    "minutes": "minutes",
    "minute": "minutes",
}


# --------------------------------------------------
# NUMERIC EXTRACTION
# --------------------------------------------------

def extract_numeric_value(value):
    """
    Extract a numeric value while supporting Indian
    comma formatting, decimals and negative numbers.

    Examples:
        35,000 -> 35000
        16.5 GB -> 16.5
        ₹1,25,000 -> 125000
    """

    if value is None:
        return None

    text = str(value).strip()

    match = re.search(
        r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
        text
    )

    if not match:
        return None

    try:
        return float(match.group().replace(",", ""))
    except ValueError:
        return None


# --------------------------------------------------
# UNIT NORMALIZATION
# --------------------------------------------------

def normalize_unit(unit):
    if not unit:
        return None

    normalized = str(unit).strip().lower()

    normalized = re.sub(r"\s+", " ", normalized)

    return UNIT_ALIASES.get(normalized, normalized)


def clean_number(value):
    """
    Return integer-like values as integers represented
    by strings, otherwise preserve decimal precision.
    """

    rounded = round(float(value), 6)

    if rounded.is_integer():
        return str(int(rounded))

    return str(rounded)


# --------------------------------------------------
# CAPACITY NORMALIZATION
# Canonical unit: GB
# --------------------------------------------------

def normalize_capacity(value, unit):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    conversions = {
        "kb": 1 / (1024 * 1024),
        "mb": 1 / 1024,
        "gb": 1,
        "tb": 1024,
    }

    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "GB",
        "measurement_type": "capacity",
    }


# --------------------------------------------------
# DURATION NORMALIZATION
# Weeks normalize to calendar days; months and years retain their units.
# --------------------------------------------------


def normalize_duration(value, unit):
    text = str(value).strip().lower() if value is not None else ""

    duration_units = (
        r"business[\s-]+days?|working[\s-]+days?|"
        r"calendar[\s-]+days?|days?|weeks?|months?|years?"
    )
    duration_matches = re.findall(
        rf"(?<![\w.])([-+]?\d[\d,]*(?:\.\d+)?)\s*({duration_units})\b",
        text,
        flags=re.IGNORECASE,
    )

    # A next-business-day commitment is an explicit one-day duration,
    # unless another duration in the same field makes the target ambiguous.
    next_business_matches = re.findall(
        r"\bnext[\s-]+business[\s-]+day\b", text
    )
    if next_business_matches and (duration_matches or len(next_business_matches) > 1):
        return None
    if next_business_matches:
        numeric_value = 1
        normalized_unit = "business_days"
    elif len(duration_matches) == 1:
        raw_number, raw_unit = duration_matches[0]
        numeric_value = float(raw_number.replace(",", ""))
        normalized_unit = normalize_unit(raw_unit)
    elif duration_matches:
        # Multiple duration values need interpretation that this layer
        # cannot safely infer (for example, a duration range).
        return None
    else:
        # A bare scalar is safe only when its unit is supplied separately.
        # Never take the first number from prose containing other quantities.
        normalized_unit = normalize_unit(unit)
        if value is None or not re.fullmatch(
            r"\s*[-+]?\d[\d,]*(?:\.\d+)?\s*", str(value)
        ):
            return None
        numeric_value = extract_numeric_value(value)

    if numeric_value is None or not normalized_unit:
        return None

    if normalized_unit not in {
        "days", "business_days", "working_days", "weeks", "months", "years"
    }:
        return None

    # Keep business/working days and month/year units distinct.
    if normalized_unit in {
        "business_days", "working_days", "months", "years"
    }:
        return {
            "normalized_value": clean_number(numeric_value),
            "unit": normalized_unit,
            "measurement_type": "duration",
        }

    conversions = {"days": 1, "weeks": 7}
    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "days",
        "measurement_type": "duration",
    }


# --------------------------------------------------
# DIMENSION NORMALIZATION
# Canonical unit: mm
# --------------------------------------------------

def normalize_dimensions(value, unit):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    conversions = {
        "mm": 1,
        "cm": 10,
        "m": 1000,
        "inch": 25.4,
    }

    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "mm",
        "measurement_type": "dimensions",
    }


# --------------------------------------------------
# WEIGHT NORMALIZATION
# Canonical unit: kg
# --------------------------------------------------

def normalize_weight(value, unit):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    conversions = {
        "g": 0.001,
        "kg": 1,
    }

    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "kg",
        "measurement_type": "weight",
    }


# --------------------------------------------------
# FREQUENCY NORMALIZATION
# Canonical unit: Hz
# --------------------------------------------------

def normalize_frequency(value, unit):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    conversions = {
        "hz": 1,
        "khz": 1000,
        "mhz": 1_000_000,
        "ghz": 1_000_000_000,
    }

    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "Hz",
        "measurement_type": "frequency",
    }


# --------------------------------------------------
# POWER NORMALIZATION
# Canonical unit: W
# --------------------------------------------------

def normalize_power(value, unit):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    conversions = {
        "w": 1,
        "kw": 1000,
    }

    if normalized_unit not in conversions:
        return None

    result = numeric_value * conversions[normalized_unit]

    return {
        "normalized_value": clean_number(result),
        "unit": "W",
        "measurement_type": "power",
    }


# --------------------------------------------------
# MONETARY NORMALIZATION
# --------------------------------------------------

def normalize_currency(unit):
    if not unit:
        return None

    currency = str(unit).strip().upper()

    aliases = {
        "₹": "INR",
        "RS": "INR",
        "RS.": "INR",
        "RUPEE": "INR",
        "RUPEES": "INR",
        "INR": "INR",
        "$": "USD",
        "USD": "USD",
        "€": "EUR",
        "EUR": "EUR",
        "£": "GBP",
        "GBP": "GBP",
    }

    return aliases.get(currency)


def normalize_monetary(value, unit):
    numeric_value = extract_numeric_value(value)

    if numeric_value is None:
        return None

    currency = normalize_currency(unit)

    if not currency:
        return None

    return {
        "normalized_value": clean_number(numeric_value),
        "unit": currency,
        "measurement_type": "monetary",
    }


# --------------------------------------------------
# PERCENTAGE NORMALIZATION
# --------------------------------------------------

def normalize_percentage(value, unit):
    numeric_value = extract_numeric_value(value)

    if numeric_value is None:
        return None

    if str(unit).strip() != "%":
        return None

    return {
    "normalized_value": clean_number(numeric_value),
    "unit": "%",
    "measurement_type": "percentage",
}


# --------------------------------------------------
# QUANTITY NORMALIZATION
# --------------------------------------------------

def normalize_quantity(value, unit):
    numeric_value = extract_numeric_value(value)

    if numeric_value is None:
        return None

    normalized_unit = normalize_unit(unit)

    return {
        "normalized_value": clean_number(numeric_value),
        "unit": normalized_unit,
        "measurement_type": "quantity",
    }


# --------------------------------------------------
# RATE / TECHNICAL UNIT NORMALIZATION
# --------------------------------------------------

def normalize_rate(value, unit, measurement_type):
    numeric_value = extract_numeric_value(value)
    normalized_unit = normalize_unit(unit)

    if numeric_value is None or not normalized_unit:
        return None

    supported_units = {
        "ppm",
        "dpi",
        "pages",
        "pages/month",
        "seconds",
        "minutes",
    }

    if normalized_unit not in supported_units:
        return None

    return {
        "normalized_value": clean_number(numeric_value),
        "unit": normalized_unit,
        "measurement_type": measurement_type,
    }


# --------------------------------------------------
# GENERIC NORMALIZATION DISPATCHER
# --------------------------------------------------


def normalize_vendor_field(
    field_name: str,
    value: str,
    unit: str | None,
    measurement_type: str | None,
):
    """
    Generic normalization based on measurement_type and unit.
    Does not depend on product-specific field names.
    """

    if value is None:
        return None

    measurement_type = (
        measurement_type.strip().lower()
        if measurement_type
        else None
    )

    normalized_unit = normalize_unit(unit)

    if measurement_type == "capacity":
        return normalize_capacity(value, normalized_unit)

    if measurement_type == "duration":
        return normalize_duration(value, normalized_unit)

    if measurement_type == "dimensions":
        return normalize_dimensions(value, normalized_unit)

    if measurement_type == "weight":
        return normalize_weight(value, normalized_unit)

    if measurement_type == "frequency":
        return normalize_frequency(value, normalized_unit)

    if measurement_type == "power":
        return normalize_power(value, normalized_unit)

    if measurement_type == "quantity":
        return normalize_quantity(value, normalized_unit)

    if measurement_type == "monetary":
        return normalize_monetary(value, unit)

    if measurement_type == "percentage":
        return normalize_percentage(value, unit)

    if measurement_type == "rate":
        return normalize_rate(
            value,
            normalized_unit,
            measurement_type
        )

    return None


# --------------------------------------------------
# NORMALIZE DATABASE RECORD
# --------------------------------------------------

def normalize_extracted_record(record):
    """
    Always normalize from original extracted_value.
    Never normalize an already normalized value again.
    """

    return normalize_vendor_field(
        field_name=record.field_name,
        value=record.extracted_value,
        unit=record.unit,
        measurement_type=record.measurement_type,
    )


# --------------------------------------------------
# NORMALIZE AND SAVE DOCUMENT DATA
# --------------------------------------------------

def normalize_and_save_document_data(
    db: Session,
    document_id: int
):
    """
    Normalize all extracted fields for one document.
    """

    records = (
        db.query(ExtractedVendorData)
        .filter(
            ExtractedVendorData.document_id == document_id
        )
        .all()
    )

    if not records:
        return {
            "document_id": document_id,
            "total_fields": 0,
            "normalized_fields": 0,
            "skipped_fields": 0,
        }

    normalized_count = 0
    skipped_count = 0

    try:
        for record in records:

            result = normalize_extracted_record(record)

            if result is None:
                record.normalized_value = None
                record.normalized_unit = None
                skipped_count += 1
                continue

            record.normalized_value = result["normalized_value"]
            record.normalized_unit = result["unit"]

            normalized_count += 1

        db.commit()

        return {
            "document_id": document_id,
            "total_fields": len(records),
            "normalized_fields": normalized_count,
            "skipped_fields": skipped_count,
        }

    except Exception:
        db.rollback()
        raise
