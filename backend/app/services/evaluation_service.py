
import re
import math
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from app.models.analysis_session import AnalysisSession
from app.models.session_vendor import SessionVendor
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement
from app.models.extracted_vendor_data import ExtractedVendorData
from app.models.requirement_evaluations import Evaluation
from app.models.requirement_evaluation import RequirementEvaluation
from app.services.normalization_service import normalize_unit

# ============================================================
# 1. GENERAL TEXT AND FIELD MATCHING UTILITIES
# ============================================================

def normalize_name(value: str | None) -> str:
    if not value:
        return ""

    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "_", value)

    return value.strip("_")


def normalize_text(value: str | None) -> str:
    if not value:
        return ""

    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)

    return " ".join(value.split())


# Generic aliases. These describe common procurement concepts,
# not a specific product category.

FIELD_SYNONYMS = {
    "quantity": {
        "quantity", "order_quantity", "number_of_units",
        "units_offered", "quantity_offered",
    },
    "price": {
        "price", "unit_price", "price_per_unit",
        "per_unit_price", "item_price", "cost",
    },
    "total_amount": {
        "total_amount", "total_price", "grand_total",
        "quotation_amount",
    },
    "delivery_duration": {
        "delivery_duration",
        "delivery_deadline",
        "delivery_period",
        "delivery_time",
        "lead_time",
    },
    "installation_completion_time": {
        "installation_completion_time",
        "installation_completion_period",
        "installation_time",
        "installation_period",
        "installation_commissioning_period",
        "installation_commissioning",
        "commissioning_period",
    },
    "warranty_duration": {
        "warranty", "warranty_duration",
        "warranty_period", "warranty_term",
    },
    "payment_terms": {
        "payment_terms", "payment_conditions",
        "payment_schedule",
    },
    "duration": {
        "duration", "period", "time",
    },
    "response_time": {
        "response_time", "warranty_response_time",
        "support_response_time",
    },
    "resolution_time": {
        "resolution_time", "warranty_resolution_time",
        "issue_resolution_time",
    },
    "capacity": {
        "capacity", "storage_capacity", "memory_capacity",
    },
    "weight": {
        "weight", "mass",
    },
    "payment_terms": {
    "payment_terms",
    "payment_conditions",
    "payment_schedule",
    "payment_deadline",
},
    "dimensions": {
        "dimensions", "size",
    },
}

# Vendor extraction scores below 0.60 are labeled weak evidence. Scores from
# 0.60 through 0.79 remain eligible, but conflicting tied candidates are
# unresolved by select_primary_candidate(). Missing confidence preserves the
# prior behavior for legacy records.
MIN_EXTRACTION_CONFIDENCE = 0.60

# This is a field-name relevance threshold, separate from extraction confidence.
MIN_CANDIDATE_RELEVANCE = 0.60

def get_field_aliases(name: str) -> set[str]:
    normalized = normalize_name(name)
    aliases = {normalized}

    for canonical, synonyms in FIELD_SYNONYMS.items():
        if normalized == canonical or normalized in synonyms:
            aliases.update(synonyms)
            aliases.add(canonical)

    return aliases


def is_measurement_compatible(requirement, field) -> bool:
    requirement_type = (
        getattr(requirement, "value_type", None) or "text"
    ).lower()

    measurement_type = (
        getattr(field, "measurement_type", None) or ""
    ).lower()

    compatibility = {
        "numeric": {
            "capacity", "quantity", "rate", "dimensions",
            "weight", "frequency", "power",
            "monetary", "percentage", "specification", "duration",
        },
        "duration": {"duration", "specification"},
        "boolean": {"specification"},
        "set": {"specification"},
        "range": {
            "capacity", "quantity", "rate", "dimensions",
            "weight", "frequency", "power", "duration",
            "monetary", "percentage", "specification",
        },
        "compound": {"specification", "dimensions"},
        "structured": {"specification"},
    }

    allowed_types = compatibility.get(requirement_type)

    if not allowed_types:
        return True

    return measurement_type in allowed_types

def find_extracted_field(requirement, extracted_fields):
    requirement_concept = normalize_name(
        getattr(requirement, "concept", None)
    )
    requirement_name = normalize_name(requirement.name)

    search_names = [
        name for name in (requirement_concept, requirement_name)
        if name
    ]

    aliases = set()

    for name in search_names:
        aliases.update(get_field_aliases(name))

    best_field = None
    best_score = 0.0

    for field in extracted_fields:
        field_name = normalize_name(field.field_name)

        if not field_name:
            continue

        # Prevent matching semantically different concepts.
        requirement_tokens = set(
            "_".join(search_names).split("_")
        )
        field_tokens = set(field_name.split("_"))

        if (
            ("response" in requirement_tokens and "resolution" in field_tokens)
            or ("resolution" in requirement_tokens and "response" in field_tokens)
        ):
            continue
        if not field_name:
            continue

        if not is_measurement_compatible(requirement, field):
            continue

        if field_name in aliases:
            return field

        field_tokens = set(field_name.split("_"))

        for search_name in search_names:
            search_tokens = set(search_name.split("_"))

            if not search_tokens or not field_tokens:
                continue

            overlap = len(search_tokens & field_tokens)

            token_score = overlap / max(
                len(search_tokens),
                len(field_tokens),
            )

            fuzzy_score = SequenceMatcher(
                None,
                search_name,
                field_name,
            ).ratio()

            score = max(token_score, fuzzy_score)

            if score > best_score:
                best_score = score
                best_field = field

    if best_score >= 0.78:
        return best_field

    return None

def find_extracted_candidates(requirement, extracted_fields):
    """
    Retrieve relevant extracted fields without making evaluation decisions.
    """

    requirement_names = [
        normalize_name(getattr(requirement, "concept", None)),
        normalize_name(getattr(requirement, "name", None)),
    ]

    requirement_names = list(dict.fromkeys(
        name for name in requirement_names if name
    ))

    if not requirement_names:
        return []

    search_aliases = set()

    for name in requirement_names:
        search_aliases.update(get_field_aliases(name))

    # Generic words alone cannot establish semantic relevance.
    generic_tokens = {
        "warranty", "vendor", "product", "information",
        "details", "specification", "requirement",
    }

    requirement_tokens = set(
        token
        for name in requirement_names
        for token in name.split("_")
    )

    candidates = []

    for field in extracted_fields:
        field_name = normalize_name(field.field_name)

        if not field_name:
            continue
        # Reject fields with incompatible measurement types.
        if not is_measurement_compatible(requirement, field):
            continue

        field_tokens = set(field_name.split("_"))

        # Keep distinct concepts separate.
        if (
            ("response" in requirement_tokens and "resolution" in field_tokens)
            or ("resolution" in requirement_tokens and "response" in field_tokens)
            or ("coverage" in requirement_tokens and
                {"response", "resolution"} & field_tokens)
        ):
            continue

        best_score = 0.0
        match_type = None
        match_role = None
        qualified_support_match = False

        if field_name in search_aliases:
            is_direct_name_match = field_name in requirement_names
            best_score = 1.0 if is_direct_name_match else 0.95
            match_type = (
                "exact_name" if is_direct_name_match else "exact_alias"
            )
            match_role = "primary"

        else:
            for name in requirement_names:
                name_tokens = set(name.split("_"))
                meaningful_overlap = (
                    name_tokens & field_tokens
                ) - generic_tokens

                if not meaningful_overlap:
                    continue

                overlap_score = (
                    len(meaningful_overlap)
                        / max(
                        len(name_tokens - generic_tokens),
                        len(field_tokens - generic_tokens),
                        1,
                        )
                    )

                meaningful_requirement_tokens = (
                    name_tokens - generic_tokens
                )
                meaningful_field_tokens = field_tokens - generic_tokens
                has_qualified_support = bool(
                    meaningful_requirement_tokens
                    and meaningful_requirement_tokens.issubset(
                        meaningful_field_tokens
                    )
                    and meaningful_field_tokens
                    - meaningful_requirement_tokens
                )
                qualified_support_match = (
                    qualified_support_match or has_qualified_support
                )

                # Use meaningful token overlap for supporting matches.
                # Fuzzy similarity alone must not establish relevance.
                score = overlap_score

                if score > best_score:
                    best_score = score
                    match_type = (
                        "qualified_support"
                        if has_qualified_support
                        else "name_similarity"
                    )
                    match_role = "supporting"

        if (
            best_score >= MIN_CANDIDATE_RELEVANCE
            or qualified_support_match
        ):
            if qualified_support_match and best_score < MIN_CANDIDATE_RELEVANCE:
                match_type = "qualified_support"
                match_role = "supporting"
            candidates.append({
                "field": field,
                "score": round(best_score, 3),
                "match_type": match_type,
                "match_role": match_role,
            })

    candidates.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return candidates


def select_primary_candidate(candidates):
    """Select a clear primary candidate or report unresolved ambiguity."""

    primary_candidates = [
        candidate
        for candidate in candidates
        if candidate["match_role"] == "primary"
    ]

    reliable_candidates = []
    for candidate in primary_candidates:
        confidence = getattr(candidate["field"], "confidence_score", None)
        if confidence is None:
            reliable_candidates.append(candidate)
            continue

        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            continue

        if (
            0 <= confidence <= 1
            and confidence >= MIN_EXTRACTION_CONFIDENCE
        ):
            reliable_candidates.append(candidate)

    if not reliable_candidates:
        if primary_candidates:
            return None, "Matching vendor evidence has low extraction confidence."
        return None, "No matching primary vendor evidence was found."

    best_score = max(candidate["score"] for candidate in reliable_candidates)
    best_candidates = [
        candidate
        for candidate in reliable_candidates
        if candidate["score"] == best_score
    ]

    if len(best_candidates) > 1:
        signatures = {
            (
                normalize_candidate_value(
                    candidate_value(candidate["field"])
                ),
                normalize_unit(
                    getattr(candidate["field"], "normalized_unit", None)
                    or getattr(candidate["field"], "unit", None)
                ),
                normalize_name(
                    getattr(candidate["field"], "measurement_type", None)
                ),
            )
            for candidate in best_candidates
        }

        if len(signatures) > 1:
            return (
                None,
                "Equally relevant vendor fields contain conflicting values.",
            )

    best_candidates.sort(
        key=lambda candidate: (
            confidence_sort_value(
                getattr(candidate["field"], "confidence_score", None)
            ),
            normalize_name(
                getattr(candidate["field"], "field_name", None)
            ),
            normalize_text(
                getattr(candidate["field"], "evidence_text", None)
            ),
            normalize_candidate_value(
                candidate_value(candidate["field"])
            ),
            getattr(candidate["field"], "id", 0) or 0,
        )
    )
    return best_candidates[0]["field"], None


def candidate_value(field):
    normalized_value = getattr(field, "normalized_value", None)
    measurement_type = normalize_name(
        getattr(field, "measurement_type", None)
    )
    if is_valid_normalized_candidate_value(
        normalized_value, measurement_type
    ):
        return normalized_value
    return getattr(field, "extracted_value", None)


def is_valid_normalized_candidate_value(value, measurement_type):
    if value is None or (isinstance(value, str) and not value.strip()):
        return False

    if isinstance(value, bool):
        return False

    if isinstance(value, (float, Decimal)):
        try:
            if not Decimal(str(value)).is_finite():
                return False
        except InvalidOperation:
            return False

    numeric_measurement_types = {
        "numeric", "range", "duration", "capacity", "quantity", "rate",
        "dimensions", "weight", "frequency", "power", "monetary",
        "percentage",
    }
    if measurement_type in numeric_measurement_types:
        return normalize_candidate_value(value)[0] == "number"

    return True


def normalize_candidate_value(value):
    """Canonicalize bare numeric representations without parsing prose."""

    if value is None or (isinstance(value, str) and not value.strip()):
        return ("missing", None)

    if isinstance(value, bool):
        return ("boolean", value)

    numeric_string_pattern = (
        r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    )
    if isinstance(value, str) and not re.fullmatch(
        numeric_string_pattern, value.strip()
    ):
        return ("text", " ".join(value.split()).casefold())

    if isinstance(value, (str, int, float, Decimal)):
        try:
            number = Decimal(str(value).strip())
        except InvalidOperation:
            return ("text", " ".join(str(value).split()).casefold())

        if number.is_finite():
            return ("number", number.normalize())

    return ("text", " ".join(str(value).split()).casefold())


def confidence_sort_value(confidence):
    if confidence is None:
        return (1, 0.0)
    try:
        return (0, -float(confidence))
    except (TypeError, ValueError):
        return (1, 0.0)


def get_field_aliases(name: str) -> set[str]:
    normalized = normalize_name(name)

    aliases = {normalized}

    for canonical, synonyms in FIELD_SYNONYMS.items():
        if normalized == canonical or normalized in synonyms:
            aliases.update(synonyms)
            aliases.add(canonical)

    return aliases

# ============================================================
# 2. NUMBER AND UNIT UTILITIES
# ============================================================

def extract_numbers(value):
    """
    Extract numeric measurement values while ignoring
    recognizable date expressions.

    Examples:
        "1200 x 1200 dpi" -> [1200.0, 1200.0]
        "45 ppm" -> [45.0]
        "90 days from 21 December 2026" -> [90.0]
        "Valid until 2026-12-21" -> []
    """

    if value is None:
        return []

    text = str(value)
        # Interpret explicit next-business-day wording as one business day.
    text = re.sub(
        r"\bnext[\s-]+business[\s-]+day\b",
        "1 business day",
        text,
        flags=re.IGNORECASE,
    )

    # Remove dates written as DD Month YYYY or DD Mon YYYY.
    text = re.sub(
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{4}\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Remove dates written as YYYY-MM-DD or DD/MM/YYYY.
    text = re.sub(
        r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|"
        r"\d{1,2}[-/]\d{1,2}[-/]\d{4})\b",
        " ",
        text,
    )

    text = text.replace(",", "")

    matches = re.findall(
        r"-?\d+(?:\.\d+)?",
        text,
    )

    return [float(item) for item in matches]


def extract_duration_number(value):
    """
    Extract the numeric value associated with a duration unit.

    Examples:
        "100% within 45 days" -> 45.0
        "2 business days at Pune" -> 2.0
        "Next-business-day response" -> 1.0
        "30 calendar days from PO" -> 30.0
    """

    if value is None:
        return None

    text = str(value)

    # Handle next-business-day wording.
    text = re.sub(
        r"\bnext[\s-]+business[\s-]+day\b",
        "1 business day",
        text,
        flags=re.IGNORECASE,
    )

    # Remove recognizable dates before extracting durations.
    cleaned_text = re.sub(
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{4}\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    cleaned_text = re.sub(
        r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|"
        r"\d{1,2}[-/]\d{1,2}[-/]\d{4})\b",
        " ",
        cleaned_text,
    )

    duration_pattern = (
        r"(-?\d+(?:\.\d+)?)\s*"
        r"(business[\s-]+days?|working\s+days?|"
        r"calendar\s+days?|days?|weeks?|months?|years?)"
    )

    matches = re.findall(
        duration_pattern,
        cleaned_text,
        flags=re.IGNORECASE,
    )

    if len(matches) != 1:
        return None

    return float(matches[0][0])

def extract_number(value):
    numbers = extract_numbers(value)

    if not numbers:
        return None

    return numbers[0]


# def normalize_unit(unit):
#     if not unit:
#         return None

#     unit = str(unit).strip().lower()

#     aliases = {
#         "inr": "inr",
#         "₹": "inr",
#         "rs": "inr",
#         "rupees": "inr",

#         "ppm": "ppm",
#         "pages per minute": "ppm",
#         "page per minute": "ppm",
#         "pages/minute": "ppm",

#         "dpi": "dpi",
#         "sheets": "sheets",
#         "sheet": "sheets",

#         "pages": "pages",
#         "page": "pages",

#         "units": "units",
#         "unit": "units",
#         "pieces": "pieces",
#         "piece": "pieces",

#         "days": "days",
#         "day": "days",
#         "calendar days": "days",

#         "years": "years",
#         "year": "years",

#         "months": "months",
#         "month": "months",

#         "working days": "working_days",
#         "working day": "working_days",
#         "business days": "business_days",
#         "business day": "business_days",

#         "gb": "gb",
#         "tb": "tb",
#         "mb": "mb",

#         "inch": "inch",
#         "inches": "inch",
#         "in": "inch",

#         "%": "%",
#         "percent": "%",
#         "percentage": "%",

#         "ghz": "ghz",
#         "hz": "hz",
#         "w": "w",
#         "kw": "kw",
#     }

#     return aliases.get(unit, unit)


def infer_unit_from_text(value):
    """
    Infer a unit only when it is explicitly identifiable
    from the vendor's extracted value.
    """

    text = str(value or "").lower()

    patterns = [
    (r"\bworking\s+days?\b", "working_days"),
    (r"\bbusiness[\s-]+days?\b", "business_days"),
    (r"\bcalendar\s+days?\b", "days"),
    (r"\bdays?\b", "days"),
    (r"\byears?\b", "years"),
    (r"\bmonths?\b", "months"),
    (r"\binch(?:es)?\b", "inch"),
    (r"\bppm\b", "ppm"),
    (r"\bdpi\b", "dpi"),
    (r"\bsheets?\b", "sheets"),
    (r"\bpages?\s*/\s*month\b", "pages/month"),
    (r"\bpages?\s+per\s+month\b", "pages/month"),
    (r"\bpages?\b", "pages"),
    (r"\bgb\b", "gb"),
    (r"\btb\b", "tb"),
    (r"\bmb\b", "mb"),
    (r"\bghz\b", "ghz"),
    (r"\bhz\b", "hz"),
    (r"\bkw\b", "kw"),
    (r"\bw\b", "w"),
    (r"%", "%"),
]
    for pattern, unit in patterns:
        if re.search(pattern, text):
            return normalize_unit(unit)

    if "₹" in text or re.search(r"\binr\b", text):
        return "inr"

    return None


# ============================================================
# 3. UNIT CONVERSIONS
# ============================================================

def convert_to_common_unit(value, unit):
    """
    Convert supported units into a common comparison unit.

    Returns:
        (converted_value, common_unit)

    Unsupported units remain unchanged.
    """

    unit = normalize_unit(unit)

    if unit is None:
        return value, None

    # Capacity -> GB
    capacity_factors = {
        "mb": 1 / 1024,
        "gb": 1,
        "tb": 1024,
    }
    dimension_factors = {
        "mm": 1,
        "cm": 10,
        "m": 1000,
        "inch": 25.4,
    }

    if unit in capacity_factors:
        return value * capacity_factors[unit], "gb"

    # Dimensions -> mm
    if unit in dimension_factors:
        converted_value = round(value * dimension_factors[unit], 10)
        return converted_value, "mm"
    # Weeks and calendar days share a common unit. Month/year durations
    # retain their original units because their lengths are not fixed.
    duration_factors = {"days": 1, "weeks": 7}

    if unit in duration_factors:
        return value * duration_factors[unit], "days"

    return value, unit


# ============================================================
# 4. TEXT COMPARISON
# ============================================================
def extract_required_terms(value):
    """
    Extract meaningful terms from comma-separated
    or natural-language requirements.
    """

    text = str(value or "").lower()

    # Normalize common connectivity spelling variations.
    text = re.sub(r"\bwi[\s-]?fi\b", "wifi", text)

    text = normalize_text(text)

    # Remove common connecting words.
    text = re.sub(
        r"\b(and|or|the|with|including|required)\b",
        " ",
        text
    )

    return {
        token
        for token in text.split()
        if len(token) > 1
    }

def normalize_boolean(value):
    if value is None:
        return None

    text = normalize_text(value)

    true_values = {
        "true", "yes", "1", "enabled", "supported"
    }

    false_values = {
        "false", "no", "0", "disabled", "unsupported"
    }

    if text in true_values:
        return True

    if text in false_values:
        return False

    # Check negative expressions first.
    negative_patterns = [
        r"\bnot\s+supported\b",
        r"\bnot\s+enabled\b",
        r"\bnot\s+available\b",
        r"\bdoes\s+not\s+support\b",
        r"\bwithout\s+support\b",
    ]

    for pattern in negative_patterns:
        if re.search(pattern, text):
            return False

    if re.search(r"\b(no|disabled|unsupported)\b", text):
        return False

    if re.search(r"\b(yes|enabled|supported)\b", text):
        return True

    return None


def find_negated_required_terms(actual, expected):
    """
    Identify required terms explicitly negated in vendor evidence.
    Negation should apply to the relevant term, not nearby terms.
    """

    actual_tokens = normalize_text(actual).split()
    required_terms = extract_required_terms(expected)

    negated_terms = set()

    for index, token in enumerate(actual_tokens):
        if token not in required_terms:
            continue

        previous = actual_tokens[max(0, index - 2):index]
        following = actual_tokens[index + 1:index + 4]

        # Examples: "not comprehensive", "without onsite"
        if previous and previous[-1] in {
            "not", "no", "without", "excluding",
        }:
            negated_terms.add(token)
            continue

        # Examples: "comprehensive not included",
        # "warranty is not comprehensive" is handled
        # when the negation precedes the target term.
        if following and following[0] in {
            "excluded", "unavailable", "unsupported",
        }:
            negated_terms.add(token)
            continue

        if any(
            following[position:position + 2] in (["not", "available"], ["not", "included"], ["not", "supported"], ["not", "provided"])
            for position in range(max(0, len(following) - 1))
        ):
            negated_terms.add(token)
            continue

        if (
            len(following) >= 2
            and following[0] in {"is", "are", "was", "were"}
            and following[1] in {"not", "never"}
        ):
            negated_terms.add(token)

    return negated_terms


def compare_text(actual, expected, operator):
    """
    Compare textual and boolean vendor evidence against
    procurement requirements.

    Results:
        pass    - Requirement is established.
        fail    - Explicit mismatch or contradiction.
        unknown - Evidence is missing or insufficient.
    """

    expected = re.sub(
        r"\s+or\s+(?:an?\s+)?equivalent\b", "", str(expected or ""),
        flags=re.IGNORECASE,
    )

    actual_text = normalize_text(actual)
    expected_text = normalize_text(expected)

    if not actual_text or not expected_text:
        return "unknown", "Text evidence is missing"

    size = r"(\d+)\s*[x×]\s*(\d+)\s*dpi"
    wanted = re.search(size, expected, re.IGNORECASE)
    offered = re.findall(size, str(actual), re.IGNORECASE)
    if operator in ("contains", "semantic_equivalent") and wanted and len(set(offered)) == 1:
        if all(int(a) >= int(e) for a, e in zip(offered[0], wanted.groups())):
            return "pass", "Vendor resolution meets the required resolution."
        return "fail", "Vendor resolution is below the required resolution."

    # Boolean-aware comparison.
    actual_bool = normalize_boolean(actual)
    expected_bool = normalize_boolean(expected)

    if actual_bool is not None and expected_bool is not None:
        if operator in ("=", "==", "semantic_equivalent"):
            passed = actual_bool == expected_bool

        elif operator == "!=":
            passed = actual_bool != expected_bool

        else:
            return "unknown", (
                f"Unsupported boolean operator: {operator}"
            )

        if passed:
            return (
                "pass",
                "Vendor's boolean offer matches the requirement"
            )

        return (
            "fail",
            "Vendor's boolean offer does not match the requirement"
        )

    # Exact text comparison.
    if operator in ("=", "==", "semantic_equivalent"):
        negated_terms = find_negated_required_terms(actual, expected)
        if negated_terms:
            return (
                "fail",
                "Vendor explicitly contradicts required terms: "
                + ", ".join(sorted(negated_terms)),
            )

        if expected_text in actual_text:
            return (
                "pass",
                "Vendor's textual offer matches the requirement"
            )

        actual_codes = re.findall(
            r"\b([a-z]+)(\d+[a-z0-9]*)\b", actual_text
        )
        expected_codes = re.findall(
            r"\b([a-z]+)(\d+[a-z0-9]*)\b", expected_text
        )
        actual_words = set(actual_text.split())
        expected_words = set(expected_text.split())
        code_words = {
            prefix + suffix
            for prefix, suffix in actual_codes + expected_codes
        }
        shared_context = (actual_words & expected_words) - code_words

        if (
            actual_codes
            and len(actual_codes) == len(expected_codes)
            and shared_context
            and all(
                actual_prefix == expected_prefix
                for (actual_prefix, _), (expected_prefix, _) in zip(
                    actual_codes, expected_codes
                )
            )
            and any(
                actual_code != expected_code
                for (_, actual_code), (_, expected_code) in zip(
                    actual_codes, expected_codes
                )
            )
        ):
            return (
                "fail",
                "Vendor evidence specifies a different model identifier",
            )

        return (
            "unknown",
            "Vendor evidence does not establish the expected text"
        )

    elif operator == "!=":
        if expected_text in actual_text:
            return (
                "fail",
                "Vendor's textual offer matches the excluded value"
            )

        return (
            "pass",
            "Vendor's textual offer differs from the requirement"
        )

    # Required-term comparison.
    elif operator == "contains":
        required_terms = extract_required_terms(expected)
        actual_terms = extract_required_terms(actual)

        if not required_terms:
            return "unknown", "No meaningful required terms found"

        # Check for explicit contradictions first.
        negated_terms = find_negated_required_terms(
            actual,
            expected,
        )

        if negated_terms:
            return (
                "fail",
                "Vendor explicitly contradicts required terms: "
                + ", ".join(sorted(negated_terms))
            )

        # Check whether all required terms are present.
        missing_terms = required_terms - actual_terms

        if not missing_terms:
            return (
                "pass",
                "Vendor evidence contains all required terms."
            )

        if re.search(r"\bonly\b", str(actual), re.IGNORECASE):
            return (
                "fail",
                "Vendor states these only; missing: "
                + ", ".join(sorted(missing_terms)),
            )

        return (
            "unknown",
            "Evidence does not establish all required terms. "
            "Missing information: "
            + ", ".join(sorted(missing_terms))
        )

    return "unknown", f"Unsupported text operator: {operator}"

# ============================================================
# 5. NUMERIC AND COMPOUND COMPARISON
# ============================================================


def compare_numeric(
    actual,
    expected,
    operator,
    actual_unit=None,
    expected_unit=None,
    measurement_type=None,
):
    actual_unit = normalize_unit(
        actual_unit or infer_unit_from_text(actual)
    )

    expected_unit = normalize_unit(
        expected_unit or infer_unit_from_text(expected)
    )

    # Duration comparison: extract the number associated with
    # the duration unit, not unrelated numbers such as percentages.
    if measurement_type == "duration":
        def duration_number_or_plain_scalar(value):
            number = extract_duration_number(value)
            if number is not None:
                return number

            text = str(value).strip() if value is not None else ""
            if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", text):
                return float(text)
            return None

        actual_number = duration_number_or_plain_scalar(actual)
        expected_number = duration_number_or_plain_scalar(expected)

        if actual_number is None or expected_number is None:
            return "unknown", "Duration values could not be extracted"

        actual_numbers = [actual_number]
        expected_numbers = [expected_number]

    else:
        actual_numbers = extract_numbers(actual)
        expected_numbers = extract_numbers(expected)

        if not actual_numbers or not expected_numbers:
            return "unknown", "Numeric values could not be extracted"

    # Compound comparison: for example 1200 x 1200 DPI.
    if len(actual_numbers) > 1 or len(expected_numbers) > 1:

        if len(actual_numbers) != len(expected_numbers):
            return (
                "unknown",
                "Compound measurements have different dimensions"
            )

        if actual_unit != expected_unit:
            return (
                "unknown",
                f"Unit mismatch: {actual_unit} vs {expected_unit}"
            )

        comparisons = [
            compare_single_numbers(a, e, operator)
            for a, e in zip(actual_numbers, expected_numbers)
        ]

        if any(result is None for result in comparisons):
            return "unknown", "Unsupported compound comparison operator"

        passed = all(comparisons)

        if passed:
            return (
                "pass",
                f"Vendor's compound value {actual} satisfies "
                f"{operator} {expected}."
            )

        return (
            "fail",
            f"Vendor's compound value {actual} does not satisfy "
            f"{operator} {expected}."
        )

    actual_number = actual_numbers[0]
    expected_number = expected_numbers[0]

    # Validate and convert units.
    if expected_unit:
        if not actual_unit:
            return "unknown", "Vendor measurement unit is missing"

        actual_number, actual_unit = convert_to_common_unit(
            actual_number,
            actual_unit
        )

        expected_number, expected_unit = convert_to_common_unit(
            expected_number,
            expected_unit
        )

        if actual_unit != expected_unit:
            return (
                "unknown",
                f"Unit mismatch: vendor has {actual_unit}, "
                f"requirement expects {expected_unit}"
            )

    passed = compare_single_numbers(
        actual_number,
        expected_number,
        operator
    )

    if passed is None:
        return "unknown", f"Unsupported numeric operator: {operator}"

    if passed:
        return (
            "pass",
            f"Vendor offers {actual} and satisfies "
            f"the requirement {operator} {expected}."
        )

    return (
        "fail",
        f"Vendor offers {actual}, which does not satisfy "
        f"the requirement {operator} {expected}."
    )


def compare_single_numbers(actual, expected, operator):
    comparisons = {
        ">": actual > expected,
        ">=": actual >= expected,
        "<": actual < expected,
        "<=": actual <= expected,
        "=": actual == expected,
        "==": actual == expected,
        "!=": actual != expected,
    }

    return comparisons.get(operator)


def compare_range(
    actual,
    expected_data,
    actual_unit=None,
    expected_unit=None,
    measurement_type=None,
):
    """Evaluate an inclusive numeric range from structured requirement data."""

    if actual is None:
        return "unknown", "Vendor value is missing for range comparison"

    if not isinstance(expected_data, dict):
        return "unknown", "Range configuration is missing or invalid"

    if "minimum" not in expected_data or "maximum" not in expected_data:
        return "unknown", "Range configuration requires minimum and maximum"

    minimum = expected_data["minimum"]
    maximum = expected_data["maximum"]

    def parse_bound(value):
        if isinstance(value, bool) or value is None:
            return None
        numbers = extract_numbers(value)
        if len(numbers) != 1:
            return None
        return numbers[0]

    minimum_number = parse_bound(minimum)
    maximum_number = parse_bound(maximum)
    if minimum_number is None or maximum_number is None:
        return "unknown", "Range bounds must each contain one numeric value"

    range_unit = expected_data.get("unit") or expected_unit
    minimum_unit = normalize_unit(range_unit or infer_unit_from_text(minimum))
    maximum_unit = normalize_unit(range_unit or infer_unit_from_text(maximum))

    if bool(minimum_unit) != bool(maximum_unit):
        return "unknown", "Range bounds use incompatible units"

    if minimum_unit:
        minimum_number, common_minimum_unit = convert_to_common_unit(
            minimum_number, minimum_unit
        )
        maximum_number, common_maximum_unit = convert_to_common_unit(
            maximum_number, maximum_unit
        )
        if common_minimum_unit != common_maximum_unit:
            return "unknown", "Range bounds use incompatible units"
    elif actual_unit or infer_unit_from_text(actual):
        return "unknown", "Range unit is missing for a unit-bearing vendor value"

    if minimum_number > maximum_number:
        return "unknown", "Range minimum exceeds maximum"

    lower_result, lower_explanation = compare_numeric(
        actual=actual,
        expected=minimum,
        operator=">=",
        actual_unit=actual_unit,
        expected_unit=minimum_unit,
        measurement_type=measurement_type,
    )
    upper_result, upper_explanation = compare_numeric(
        actual=actual,
        expected=maximum,
        operator="<=",
        actual_unit=actual_unit,
        expected_unit=maximum_unit,
        measurement_type=measurement_type,
    )

    if "unknown" in {lower_result, upper_result}:
        return "unknown", f"Range comparison is indeterminate: {lower_explanation}; {upper_explanation}"
    if lower_result == "pass" and upper_result == "pass":
        return "pass", f"Vendor value {actual} is within the inclusive configured range."
    return "fail", f"Vendor value {actual} is outside the inclusive configured range."


def compare_compound(actual, expected_data):
    """
    Evaluate independently verifiable components of a
    compound procurement requirement.
    """

    if not isinstance(expected_data, dict):
        return "unknown", "Compound requirement data is missing or invalid"

    components = expected_data.get("components")
    match = expected_data.get("match")

    if not isinstance(components, list) or not components:
        return "unknown", "Compound requirement has no valid components"

    if match not in {"all", "any"}:
        return "unknown", "Unsupported compound matching rule"

    component_results = []

    for component in components:
        component_type = component.get("type")
        value = component.get("value")
        operator = component.get("operator")
        name = component.get("name", "unnamed component")

        if component_type == "numeric":
            result, explanation = compare_numeric(
                actual=actual,
                expected=value,
                operator=operator,
                actual_unit=infer_unit_from_text(actual),
                expected_unit=component.get("unit"),
            )

        elif component_type == "text":
            result, explanation = compare_text(
                actual,
                value,
                operator,
            )

        else:
            result = "unknown"
            explanation = f"Unsupported component type: {component_type}"

        component_results.append((name, result, explanation))

    statuses = [item[1] for item in component_results]

    if match == "all":
        if "fail" in statuses:
            overall = "fail"
        elif "unknown" in statuses:
            overall = "unknown"
        else:
            overall = "pass"

    else:
        if "pass" in statuses:
            overall = "pass"
        elif "unknown" in statuses:
            overall = "unknown"
        else:
            overall = "fail"

    details = "; ".join(
        f"{name}: {status} ({explanation})"
        for name, status, explanation in component_results
    )

    return overall, f"Compound comparison ({match}): {details}"

# ============================================================
# 6. MAIN VALUE COMPARISON
# ============================================================

def compare_values(
    actual,
    expected,
    operator,
    actual_unit=None,
    expected_unit=None,
    force_text=False,
):
    operator = (operator or "=").strip().lower()

    if actual is None or expected is None:
        return "unknown", "Actual or expected value is missing"

    if force_text or operator in ("contains", "semantic_equivalent"):
        return compare_text(actual, expected, operator)

    # Exact equality can be numeric or textual.
    if operator in ("=", "==", "!="):
        actual_numbers = extract_numbers(actual)
        expected_numbers = extract_numbers(expected)

        if not actual_numbers or not expected_numbers:
            return compare_text(actual, expected, operator)

    return compare_numeric(
        actual,
        expected,
        operator,
        actual_unit,
        expected_unit,
    )


# ============================================================
# 7. REQUIREMENT EVALUATION
# ============================================================

def get_actual_value(field):
    """
    Prefer normalized values for scalar numeric measurements.

    Preserve original values for descriptive and compound
    specifications.
    """

    measurement_type = (
        (field.measurement_type or "").lower()
    )

    if measurement_type == "duration":
        source_unit = normalize_unit(
            infer_unit_from_text(field.extracted_value) or field.unit
        )
        if source_unit in {"months", "years"}:
            # Historical rows may store a fixed-day normalized value. Use the
            # original value for month/year fields rather than mislabeling it.
            return field.extracted_value

    if (
        field.normalized_value is not None
        and measurement_type in {
            "capacity",
            "quantity",
            "rate",
            "duration",
            "dimensions",
            "weight",
            "frequency",
            "power",
            "monetary",
            "percentage",
        }
    ):
        return field.normalized_value

    return field.extracted_value


def get_actual_unit(field):
    # Explicit units in the original extracted text take priority.
    # This prevents stale database metadata from overriding
    # clearly stated business/working/calendar days.
    inferred_unit = infer_unit_from_text(field.extracted_value)

    if (field.measurement_type or "").lower() == "duration":
        source_unit = normalize_unit(inferred_unit or field.unit)
        if source_unit in {"months", "years"}:
            return source_unit

        # For canonicalized week/day values, use the unit paired with the
        # normalized numeric value (for example, 2 weeks -> 14 days).
        if field.normalized_unit:
            return normalize_unit(field.normalized_unit)

    if inferred_unit:
        return normalize_unit(inferred_unit)

    actual_unit = field.normalized_unit or field.unit

    if actual_unit:
        return normalize_unit(actual_unit)

    field_name = normalize_name(field.field_name)

    if (
        field_name in {"quantity", "quantity_offered"}
        and field.measurement_type == "quantity"
    ):
        return "units"

    return None


def find_source_line(document_text, value):
    """Return the first document line that contains the value verbatim."""
    wanted = " ".join(str(value or "").split()).casefold()
    if not wanted:
        return None

    pattern = re.compile(rf"(?<![\w.,]){re.escape(wanted)}(?![\w])")
    for line in str(document_text or "").splitlines():
        if pattern.search(" ".join(line.split()).casefold()):
            return line.strip()

    return None


def evidence_supports_extracted_value(field):
    """Check that stored evidence text supports the extracted field value."""

    evidence = getattr(field, "evidence_text", None)
    extracted_value = getattr(field, "extracted_value", None)
    if not isinstance(evidence, str) or not evidence.strip():
        return False
    if extracted_value is None or not str(extracted_value).strip():
        return False

    measurement_type = normalize_name(
        getattr(field, "measurement_type", None)
    )
    numeric_types = {
        "numeric", "range", "duration", "capacity", "quantity", "rate",
        "dimensions", "weight", "frequency", "power", "monetary",
        "percentage",
    }

    if measurement_type in numeric_types:
        expected_unit = normalize_unit(
            infer_unit_from_text(extracted_value)
            or getattr(field, "unit", None)
            or getattr(field, "normalized_unit", None)
        )
        return evidence_supports_numeric_value(
            evidence=evidence,
            extracted_value=extracted_value,
            expected_unit=expected_unit,
            measurement_type=measurement_type,
        )

    expected_text = normalize_evidence_phrase(extracted_value)
    evidence_text = normalize_evidence_phrase(evidence)
    if not expected_text:
        return False

    expected_tokens = set(expected_text.split())
    negative_terms = {"not", "no", "without", "excluding", "unavailable", "unsupported", "excluded"}
    if not (expected_tokens & negative_terms):
        if (
            find_negated_required_terms(evidence, extracted_value)
            or evidence_explicitly_negates_value(evidence, extracted_value)
        ):
            return False

    return expected_text in evidence_text


def normalize_evidence_phrase(value):
    text = str(value or "").lower()
    text = re.sub(r"\bwi[\s-]?fi\b", "wifi", text)
    return normalize_text(text)


def extract_evidence_numeric_measurements(evidence):
    number = r"([+-]?(?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?)"
    unit = (
        r"(business[\s-]+days?|working[\s-]+days?|calendar[\s-]+days?|"
        r"days?|weeks?|months?|years?|kb|mb|gb|tb|mm|cm|inches?|inch|"
        r"kg|grams?|g|khz|mhz|ghz|hz|kw|watts?|w|ppm|dpi|"
        r"pages?\s*/\s*month|pages?\s+per\s+month|sheets?|pages?|"
        r"seconds?|minutes?|units?|pieces?|pcs|licenses?|inr|usd|eur|gbp|percent|%)"
    )
    pattern = re.compile(
        rf"(?<![\w.]){number}\s*{unit}(?![a-z])",
        flags=re.IGNORECASE,
    )

    measurements = []
    for match in pattern.finditer(str(evidence or "")):
        raw_value, raw_unit = match.groups()
        normalized_unit = normalize_unit(raw_unit)
        if normalized_unit:
            measurements.append({
                "value": float(raw_value.replace(",", "")),
                "unit": normalized_unit,
                "start": match.start(),
                "end": match.end(),
            })

    # Currency symbols precede their numeric value in common source text.
    prefix_pattern = re.compile(
        rf"(₹|\$|€|£)\s*{number}",
        flags=re.IGNORECASE,
    )
    prefix_units = {"₹": "inr", "$": "usd", "€": "eur", "£": "gbp"}
    for match in prefix_pattern.finditer(str(evidence or "")):
        symbol, raw_value = match.groups()
        measurements.append({
            "value": float(raw_value.replace(",", "")),
            "unit": prefix_units[symbol],
            "start": match.start(),
            "end": match.end(),
        })

    return sorted(measurements, key=lambda item: item["start"])


def measurement_labels(evidence, measurement):
    """Return the descriptive words in the clause holding a measurement."""
    separator = re.compile(r"[;|\n+]|[,.](?=\s)|\band\b", re.IGNORECASE)
    text = str(evidence or "")
    start, end = 0, len(text)
    for match in separator.finditer(text):
        if match.end() <= measurement["start"]:
            start = match.end()
        elif match.start() >= measurement["end"]:
            end = match.start()
            break

    clause = (
        text[start:measurement["start"]] + " " + text[measurement["end"]:end]
    )
    filler = {"is", "are", "the", "of", "with", "a", "an", "up", "to"}
    return set(re.findall(r"[a-z]+", clause.lower())) - filler


def evidence_supports_numeric_value(
    evidence,
    extracted_value,
    expected_unit,
    measurement_type,
):
    expected_numbers = (
        [extract_duration_number(extracted_value)]
        if measurement_type == "duration"
        else extract_numbers(extracted_value)
    )
    stated = [
        item["value"]
        for item in extract_evidence_numeric_measurements(extracted_value)
    ]
    if measurement_type != "duration" and len(stated) == 1:
        expected_numbers = stated

    if len(expected_numbers) != 1 or expected_numbers[0] is None:
        return False

    number = expected_numbers[0]
    if measurement_type == "quantity" and number.is_integer() and re.search(
        rf"\b(?:quantity|qty|supply of)\s*:?\s*{int(number)}(?![\w.,/-])",
        str(evidence),
        re.IGNORECASE,
    ):
        return True

    if measurement_type == "monetary" and re.fullmatch(
        r"\s*[\d,]+(?:\.\d+)?\s*", str(evidence)
    ):
        return extract_numbers(evidence) == [number]

    # Price: the currency is often in the column header, as in "Price (INR)".
    if measurement_type == "monetary" and re.search(
        r"₹|\$|€|£|\b(?:inr|rs|usd|eur|gbp)\b", str(evidence), re.IGNORECASE
    ):
        return set(extract_numbers(evidence)) == {expected_numbers[0]}

    if expected_unit:
        measurements = [
            item
            for item in extract_evidence_numeric_measurements(evidence)
            if convert_to_common_unit(1, item["unit"])[1]
            == convert_to_common_unit(1, expected_unit)[1]
        ]
        offered = [
            item for item in measurements
            if not re.search(
                r"\b(?:minimum|maximum|required|at least)\s*:?\s*$",
                str(evidence)[:item["start"]],
                re.IGNORECASE,
            )
        ]
        measurements = offered or measurements
        if not measurements:
            return False

        comparisons = []
        for item in measurements:
            result, _ = compare_numeric(
                actual=item["value"],
                expected=expected_numbers[0],
                operator="==",
                actual_unit=item["unit"],
                expected_unit=expected_unit,
                measurement_type=measurement_type,
            )
            comparisons.append((item, result))

        # Source text often lists other values in the same unit (RAM and
        # storage in GB). A different figure is a conflict only if it is
        # unlabelled or shares a label with the supporting figure.
        supporting = [item for item, result in comparisons if result == "pass"]
        if not supporting:
            return False

        supporting_labels = set().union(
            *(measurement_labels(evidence, item) for item in supporting)
        )
        return all(
            result == "pass"
            or (
                measurement_labels(evidence, item)
                and not measurement_labels(evidence, item) & supporting_labels
            )
            for item, result in comparisons
        )

    measurements = extract_numbers(evidence)
    if len(measurements) != 1:
        return False
    result, _ = compare_numeric(
        actual=measurements[0],
        expected=extracted_value,
        operator="==",
        measurement_type=measurement_type,
    )
    return result == "pass"


def evidence_explicitly_negates_value(evidence, extracted_value):
    evidence_tokens = normalize_text(evidence).split()
    value_tokens = normalize_text(extracted_value).split()
    if not value_tokens:
        return False

    before_negations = {
        "not", "no", "without", "excluding", "exclude", "excludes", "lack", "lacks"
    }
    after_negations = {"unavailable", "unsupported", "excluded", "absent"}

    for start in range(len(evidence_tokens) - len(value_tokens) + 1):
        if evidence_tokens[start:start + len(value_tokens)] != value_tokens:
            continue

        before = evidence_tokens[max(0, start - 4):start]
        after = evidence_tokens[start + len(value_tokens):start + len(value_tokens) + 4]
        immediate_negation = bool(before and before[-1] in before_negations)
        scoped_negation = any(
            before[index:index + 2] in (
                ["does", "not"], ["do", "not"], ["not", "include"],
                ["not", "offer"], ["not", "provide"], ["not", "support"],
            )
            for index in range(max(0, len(before) - 1))
        )
        if immediate_negation or scoped_negation or after_negations & set(after):
            return True

        if any(
            after[index:index + 2] in (["not", "available"], ["not", "included"], ["not", "supported"], ["not", "provided"])
            for index in range(max(0, len(after) - 1))
        ):
            return True

    return False


PAYMENT_CLAUSE = re.compile(
    r"(\d+(?:\.\d+)?)\s*%\s*(within|after)\s+(\d+)\s*days",
    re.IGNORECASE,
)


def evaluate_payment_term(expected_value, document_text):
    """
    Compare a "90% within 30 days" style requirement with the vendor's terms.

    Returns None when the requirement or the document has no such clause.
    """

    def clauses(text):
        return {
            (float(percent), word.lower(), int(days))
            for percent, word, days in PAYMENT_CLAUSE.findall(
                " ".join(str(text or "").split())
            )
        }

    required = clauses(expected_value)
    offered = clauses(document_text)
    if len(required) != 1 or not offered:
        return None

    percent, word, days = next(iter(required))
    same_timing = {item for item in offered if item[1] == word}

    if same_timing == {(percent, word, days)}:
        result = "pass"
        note = "Percentage and timing match. Check any other conditions."
    elif len(same_timing) == 1 or any(item[0] == 100 for item in offered):
        result = "fail"
        note = "Vendor's payment percentage or timing differs."
    else:
        return None

    terms = "; ".join(
        f"{p:g}% {w} {d} days" for p, w, d in sorted(same_timing or offered)
    )
    return {"result": result, "actual_value": terms, "explanation": note}


def evaluate_requirement(requirement, extracted_fields):
    """
    Evaluate a requirement using its primary extracted field
    and relevant supporting evidence.

    Supporting fields enrich textual comparisons only.
    Numeric comparisons always use the primary measurement.
    """
    # Exclude evidence explicitly rejected during review.
    # Pending evidence remains eligible for automated evaluation.
    extracted_fields = [
        field
        for field in extracted_fields
        if (
            getattr(field, "verification_status", "pending") or "pending"
        ).lower() != "rejected"
    ]
    candidates = find_extracted_candidates(
        requirement,
        extracted_fields,
    )

    primary, selection_issue = select_primary_candidate(candidates)

    if primary is None:
        return {
            "result": "unknown",
            "actual_value": None,
            "explanation": selection_issue,
            "evidence_text": None,
            "extracted_data_id": None,
        }

    actual_value = get_actual_value(primary)
    actual_unit = get_actual_unit(primary)

    expected_value = requirement.expected_value
    expected_unit = requirement.unit

    comparison_method = (
        getattr(requirement, "comparison_method", None)
        or "semantic_text"
    ).lower()

    operator = requirement.operator or "="

    # Threshold operators only make sense as numeric comparisons.
    if comparison_method == "semantic_text" and operator in {">", ">=", "<", "<="}:
        comparison_method = "numeric"

    # Supporting evidence is used only for textual comparisons.
    textual_methods = {
        "exact_text",
        "set_contains",
    }

    evidence_candidates = [primary]

    if comparison_method in textual_methods:
        evidence_candidates.extend(
            candidate["field"]
            for candidate in candidates
            if candidate["match_role"] == "supporting"
        )

    # Build traceable evidence without duplicating identical text.
    evidence_parts = []
    comparison_parts = []
    seen_evidence = set()
    seen_values = set()

    for field in evidence_candidates:
        field_name = normalize_name(field.field_name)

        field_value = field.extracted_value
        field_evidence = field.evidence_text

        if field_value is not None:
            value_text = str(field_value).strip()

            if value_text and value_text.lower() not in seen_values:
                comparison_parts.append(value_text)
                seen_values.add(value_text.lower())

        if field_evidence:
            evidence = str(field_evidence).strip()

            if evidence and evidence.lower() not in seen_evidence:
                evidence_parts.append(
                    f"{field_name}: {evidence}"
                )
                comparison_parts.append(evidence)
                seen_evidence.add(evidence.lower())

    evidence_text = "\n".join(evidence_parts) or None

    # Required evidence must be present and support each contributing field.
    if requirement.evidence_required:
        inconsistent_evidence = any(
            not evidence_supports_extracted_value(field)
            for field in evidence_candidates
        )
        if inconsistent_evidence:
            return {
                "result": "unknown",
                "actual_value": str(actual_value)[:255]
                if actual_value is not None else None,
                "explanation": (
                    "Required evidence is missing, ambiguous, or does not "
                    "support the extracted vendor value."
                ),
                "evidence_text": evidence_text,
                "extracted_data_id": primary.id,
            }

    if actual_value is None:
        result, explanation = (
            "unknown",
            "Vendor's extracted value is missing."
        )

    elif comparison_method == "compound":
        result, explanation = compare_compound(
            actual=primary.extracted_value,
        expected_data=requirement.expected_value_data,
    )

    elif comparison_method in {"numeric", "duration"}:
        result, explanation = compare_numeric(
        actual=actual_value,
        expected=expected_value,
        operator=operator,
        actual_unit=actual_unit,
        expected_unit=expected_unit,
        measurement_type=requirement.value_type,
    )

    elif comparison_method == "range":
        result, explanation = compare_range(
            actual=actual_value,
            expected_data=requirement.expected_value_data,
            actual_unit=actual_unit,
            expected_unit=expected_unit,
            measurement_type=requirement.value_type,
        )

    elif comparison_method == "boolean":
        result, explanation = compare_text(
            actual_value,
            expected_value,
            operator,
        )

    elif comparison_method == "exact_text":
        combined_actual = " ".join(comparison_parts)

        result, explanation = compare_text(
            combined_actual,
            expected_value,
            operator,
        )

    elif comparison_method == "set_contains":
        combined_actual = " ".join(comparison_parts)

        result, explanation = compare_text(
            combined_actual,
            expected_value,
            "contains",
        )

    elif comparison_method == "semantic_text":
        result, explanation = compare_text(
            actual_value,
            expected_value,
            operator,
        )

    else:
        result, explanation = (
            "unknown",
            f"Unsupported comparison method: {comparison_method}"
        )

    display_value = (
        " ".join(comparison_parts)
        if comparison_method in textual_methods
        else actual_value
    )

    return {
        "result": result,
        "actual_value": str(display_value)[:255]
        if display_value is not None else None,
        "explanation": explanation,
        "evidence_text": evidence_text,
        "extracted_data_id": primary.id,
    }


# ============================================================
# 8. CATEGORY SCORING
# ============================================================

def _requirement_weight(requirement) -> float:
    """Return a validated non-negative weight for scoring calculations."""
    raw_weight = getattr(requirement, "weight", None)
    if raw_weight is None:
        raw_weight = 1.0

    if isinstance(raw_weight, bool):
        raise ValueError("Requirement weight must be a finite non-negative number")

    try:
        weight = float(raw_weight)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(
            "Requirement weight must be a finite non-negative number"
        ) from error

    if not math.isfinite(weight) or weight < 0:
        raise ValueError("Requirement weight must be a finite non-negative number")

    return weight


def calculate_category_scores(requirements, results):
    category_scores = {}

    for requirement in requirements:
        category = normalize_text(requirement.category) or "other"

        if category not in category_scores:
            category_scores[category] = {
                "passed_weight": 0.0,
                "total_weight": 0.0,
            }

        weight = _requirement_weight(requirement)

        category_scores[category]["total_weight"] += weight

        if results.get(requirement.id) == "pass":
            category_scores[category]["passed_weight"] += weight

    return category_scores


def calculate_overall_score(requirements, results):
    weights = {
        requirement.id: _requirement_weight(requirement)
        for requirement in requirements
    }
    total_weight = sum(weights.values())
    if total_weight <= 0:
        return None

    passed_weight = sum(
        weight
        for requirement_id, weight in weights.items()
        if results.get(requirement_id) == "pass"
    )
    return passed_weight / total_weight * 100


def get_standard_category_score(scores, keywords):
    matching_categories = [
        values
        for category, values in scores.items()
        if any(keyword in category for keyword in keywords)
    ]

    total_weight = sum(
        values["total_weight"]
        for values in matching_categories
    )

    passed_weight = sum(
        values["passed_weight"]
        for values in matching_categories
    )

    if total_weight <= 0:
        return None

    return passed_weight / total_weight * 100


# ============================================================
# 9. EVALUATE COMPLETE PROCUREMENT SESSION
# ============================================================

def evaluate_session(db: Session, session_id: int):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        return None

    requirements = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.session_id == session_id
    ).order_by(
        ProcurementRequirement.id.asc()
    ).all()

    vendors = db.query(SessionVendor).filter(
        SessionVendor.session_id == session_id
    ).all()

    if not requirements:
        raise ValueError(
            "Add procurement requirements before evaluation"
        )

    if not vendors:
        raise ValueError(
            "No vendors found in this analysis session"
        )

    try:
        for vendor in vendors:

            documents = db.query(Document).filter(
                Document.session_id == session_id,
                Document.vendor_id == vendor.id
            ).all()

            document_ids = [
                document.id for document in documents
            ]

            extracted_fields = []

            if document_ids:
                extracted_fields = db.query(
                    ExtractedVendorData
                ).filter(
                    ExtractedVendorData.document_id.in_(
                        document_ids
                    )
                ).order_by(
                    ExtractedVendorData.id.asc()
                ).all()

            document_texts = {
                document.id: document.extracted_text
                for document in documents
            }
            for field in extracted_fields:
                if not (field.evidence_text or "").strip():
                    field.evidence_text = find_source_line(
                        document_texts.get(field.document_id),
                        field.extracted_value,
                    )

            evaluation = db.query(Evaluation).filter(
                Evaluation.session_id == session_id,
                Evaluation.vendor_id == vendor.id
            ).first()

            if not evaluation:
                evaluation = Evaluation(
                    session_id=session_id,
                    vendor_id=vendor.id,
                )

                db.add(evaluation)
                db.flush()

            else:
                db.query(RequirementEvaluation).filter(
                    RequirementEvaluation.evaluation_id
                    == evaluation.id
                ).delete(synchronize_session=False)

            requirement_statuses = {}

            passed_count = 0
            failed_count = 0
            unknown_count = 0

            mandatory_failure = False

            # Evaluate each requirement.
            for requirement in requirements:

                outcome = evaluate_requirement(
                    requirement,
                    extracted_fields
                )

                payment = evaluate_payment_term(
                    requirement.expected_value,
                    "\n".join(text or "" for text in document_texts.values()),
                )
                if payment:
                    outcome.update(payment)

                result = outcome["result"]

                requirement_statuses[requirement.id] = result

                if result == "pass":
                    passed_count += 1

                elif result == "fail":
                    failed_count += 1

                else:
                    unknown_count += 1

                if requirement.is_mandatory and result == "fail":
                    mandatory_failure = True

                db.add(RequirementEvaluation(
                    evaluation_id=evaluation.id,
                    requirement_id=requirement.id,
                    extracted_data_id=outcome["extracted_data_id"],
                    result=result,
                    expected_value=requirement.expected_value,
                    actual_value=outcome["actual_value"],
                    explanation=outcome["explanation"],
                    evidence_text=outcome["evidence_text"],
                ))

            # Category scores.
            category_scores = calculate_category_scores(
                requirements,
                requirement_statuses
            )

            technical_score = get_standard_category_score(
                category_scores,
                ["technical"]
            )

            commercial_score = get_standard_category_score(
                category_scores,
                ["commercial", "payment"]
            )

            delivery_score = get_standard_category_score(
                category_scores,
                ["delivery"]
            )

            warranty_score = get_standard_category_score(
                category_scores,
                ["warranty"]
            )

            # UNKNOWN remains in the denominator and receives no numerator credit.
            overall_score = calculate_overall_score(
                requirements,
                requirement_statuses,
            )

            evaluation.technical_score = technical_score
            evaluation.commercial_score = commercial_score
            evaluation.delivery_score = delivery_score
            evaluation.warranty_score = warranty_score
            evaluation.overall_score = overall_score

            evaluation.summary = (
                f"{passed_count} passed, "
                f"{failed_count} failed, "
                f"{unknown_count} unknown"
            )

            # Recommendation.
            if mandatory_failure:
                evaluation.recommendation = "Disqualified"

            elif any(
                requirement.is_mandatory
                and requirement_statuses.get(requirement.id) == "unknown"
                for requirement in requirements
            ):
                evaluation.recommendation = "Insufficient Data"

            elif failed_count:
                evaluation.recommendation = "Needs Review"

            elif unknown_count:
                evaluation.recommendation = "Insufficient Data"

            else:
                evaluation.recommendation = "Meets Requirements"

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_comparison(db, session_id)


# ============================================================
# 10. COMPARISON RESPONSE
# ============================================================


def _serialize_requirement_result(item, requirement, extracted_data, document):
    """Serialize an evaluation with its currently linked source record."""
    return {
        "requirement_id": item.requirement_id,
        "result": item.result,
        "expected_value": item.expected_value,
        "actual_value": item.actual_value,
        "explanation": item.explanation,
        # Existing combined evidence can include supporting candidates too.
        "evidence_text": item.evidence_text,
        "extracted_data_id": item.extracted_data_id,
        "extracted_value": getattr(extracted_data, "extracted_value", None),
        "normalized_value": getattr(extracted_data, "normalized_value", None),
        "unit": getattr(extracted_data, "unit", None),
        "normalized_unit": getattr(extracted_data, "normalized_unit", None),
        "measurement_type": getattr(extracted_data, "measurement_type", None),
        "source_evidence_text": getattr(extracted_data, "evidence_text", None),
        "page_number": getattr(extracted_data, "page_number", None),
        "source_document_id": getattr(document, "id", None),
        "original_filename": getattr(document, "original_filename", None),
        "operator": getattr(requirement, "operator", None),
        "comparison_method": getattr(requirement, "comparison_method", None),
        "requirement_unit": getattr(requirement, "unit", None),
        "expected_value_data": getattr(requirement, "expected_value_data", None),
    }


def get_comparison(db: Session, session_id: int):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        return None

    vendors = db.query(SessionVendor).filter(
        SessionVendor.session_id == session_id
    ).order_by(
        SessionVendor.id.asc()
    ).all()

    requirements = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.session_id == session_id
    ).order_by(
        ProcurementRequirement.id.asc()
    ).all()

    vendor_results = []

    for vendor in vendors:

        evaluation = db.query(Evaluation).filter(
            Evaluation.session_id == session_id,
            Evaluation.vendor_id == vendor.id
        ).first()

        documents = db.query(Document).filter(
            Document.session_id == session_id,
            Document.vendor_id == vendor.id
        ).all()

        document_ids = [
            document.id for document in documents
        ]

        fields = []

        if document_ids:
            fields = db.query(ExtractedVendorData).filter(
                ExtractedVendorData.document_id.in_(document_ids)
            ).order_by(
                ExtractedVendorData.id.asc()
            ).all()

        requirement_results = []

        if evaluation:
            linked_results = db.query(
                RequirementEvaluation,
                ExtractedVendorData,
                Document,
            ).outerjoin(
                ExtractedVendorData,
                RequirementEvaluation.extracted_data_id == ExtractedVendorData.id,
            ).outerjoin(
                Document,
                ExtractedVendorData.document_id == Document.id,
            ).filter(
                RequirementEvaluation.evaluation_id == evaluation.id
            ).all()

            requirements_by_id = {
                requirement.id: requirement for requirement in requirements
            }
            requirement_results = [
                _serialize_requirement_result(
                    item,
                    requirements_by_id.get(item.requirement_id),
                    extracted_data,
                    document,
                )
                for item, extracted_data, document in linked_results
            ]

        # --------------------------------------------------------
        # EVIDENCE COVERAGE AND EVALUATED PASS RATE
        # --------------------------------------------------------

        requirement_weights = {
            requirement.id: _requirement_weight(requirement)
            for requirement in requirements
        }
        total_weight = sum(requirement_weights.values())

        passed_weight = 0.0
        evaluated_weight = 0.0

        results_by_requirement = {
            item["requirement_id"]: item["result"]
            for item in requirement_results
        }

        for requirement in requirements:

            result = results_by_requirement.get(
                requirement.id, "unknown"
            )

            weight = requirement_weights[requirement.id]

            if result == "pass":
                passed_weight += weight
                evaluated_weight += weight

            elif result == "fail":
                evaluated_weight += weight

        evidence_coverage = (
            evaluated_weight / total_weight * 100
            if total_weight else None
        )

        evaluated_pass_rate = (
            passed_weight / evaluated_weight * 100
            if evaluated_weight else None
        )

        vendor_results.append({
            "vendor_id": vendor.id,
            "vendor_name": vendor.vendor_name,

            "overall_score": (
                evaluation.overall_score if evaluation else None
            ),

            "evidence_coverage": (
                evidence_coverage if evaluation else None
            ),

            "evaluated_pass_rate": (
                evaluated_pass_rate if evaluation else None
            ),

            "technical_score": (
                evaluation.technical_score if evaluation else None
            ),

            "commercial_score": (
                evaluation.commercial_score if evaluation else None
            ),

            "delivery_score": (
                evaluation.delivery_score if evaluation else None
            ),

            "warranty_score": (
                evaluation.warranty_score if evaluation else None
            ),

            "summary": (
                evaluation.summary if evaluation else None
            ),

            "recommendation": (
                evaluation.recommendation
                if evaluation else "Not Evaluated"
            ),

            "extracted_data": [
                {
                    "field_name": field.field_name,
                    "value": field.extracted_value,
                    "normalized_value": field.normalized_value,
                    "unit": field.unit,
                    "normalized_unit": field.normalized_unit,
                    "measurement_type": field.measurement_type,
                    "confidence_score": field.confidence_score,
                    "evidence_text": field.evidence_text,
                    "page_number": field.page_number,
                }
                for field in fields
            ],

            "requirement_results": requirement_results,
        })

    # --------------------------------------------------------
    # MANDATORY REQUIREMENT ELIGIBILITY
    # --------------------------------------------------------

    mandatory_requirements = [
        requirement
        for requirement in requirements
        if requirement.is_mandatory
    ]

    eligible_vendors = []
    vendor_issues = []

    for vendor in vendor_results:

        if vendor["recommendation"] == "Not Evaluated":
            vendor["eligibility_status"] = "Not Evaluated"
            vendor["rank"] = None
            vendor["ranking_reason"] = (
                "Vendor has not been evaluated."
            )
            continue

        results_by_requirement = {
            item["requirement_id"]: item
            for item in vendor["requirement_results"]
        }

        mandatory_failures = []
        mandatory_unknowns = []

        issues = []

        for requirement in mandatory_requirements:

            result = results_by_requirement.get(requirement.id)

            status = (
                result["result"]
                if result else "unknown"
            )

            if status == "fail":
                mandatory_failures.append(requirement.name)

            elif status != "pass":
                mandatory_unknowns.append(requirement.name)

            if status != "pass":
                issues.append({
                    "requirement": requirement.name,
                    "status": (
                        "Failed"
                        if status == "fail"
                        else "Insufficient Data"
                    ),
                    "expected_value": (
                        result["expected_value"]
                        if result else requirement.expected_value
                    ),
                    "actual_value": (
                        result["actual_value"]
                        if result else None
                    ),
                    "explanation": (
                        result["explanation"]
                        if result else "No evaluation result available."
                    ),
                    "action": (
                        f"Verify or resolve the requirement: "
                        f"{requirement.name}."
                    ),
                })

        if mandatory_failures:
            vendor["eligibility_status"] = "Disqualified"
            vendor["rank"] = None

            vendor["ranking_reason"] = (
                "Failed mandatory requirements: "
                + ", ".join(mandatory_failures)
            )

        elif mandatory_unknowns:
            vendor["eligibility_status"] = "Insufficient Data"
            vendor["rank"] = None

            vendor["ranking_reason"] = (
                "Mandatory requirements need verification: "
                + ", ".join(mandatory_unknowns)
            )

        else:
            vendor["eligibility_status"] = "Eligible"

            vendor["ranking_reason"] = (
                "Passed all mandatory requirements."
            )

            eligible_vendors.append(vendor)

        if issues:
            vendor_issues.append({
                "vendor_id": vendor["vendor_id"],
                "vendor_name": vendor["vendor_name"],
                "eligibility_status": vendor["eligibility_status"],
                "issues": issues,
            })

    # --------------------------------------------------------
    # RANK ELIGIBLE VENDORS
    # --------------------------------------------------------

    eligible_vendors.sort(
        key=lambda item: (
            item["overall_score"] is not None,
            item["overall_score"] if item["overall_score"] is not None else 0,
        ),
        reverse=True
    )

    numeric_rank = 0
    for vendor in eligible_vendors:
        if vendor["overall_score"] is None:
            vendor["rank"] = None
            vendor["ranking_reason"] = (
                "Eligible, but cannot be ranked because no positive-weight "
                "scoring criteria are available."
            )
            continue

        numeric_rank += 1
        vendor["rank"] = numeric_rank

    # --------------------------------------------------------
    # PROCUREMENT RECOMMENDATION
    # --------------------------------------------------------

    ranked_eligible_vendors = [
        vendor
        for vendor in eligible_vendors
        if vendor["overall_score"] is not None
    ]

    if ranked_eligible_vendors:
        best_vendor = ranked_eligible_vendors[0]

        procurement_recommendation = {
            "status": "vendor_available",

            "message": (
                f"{best_vendor['vendor_name']} is the highest-ranked "
                f"eligible vendor with an overall score of "
                f"{best_vendor['overall_score']:.2f}."
            ),

            "recommended_vendor": {
                "vendor_id": best_vendor["vendor_id"],
                "vendor_name": best_vendor["vendor_name"],
                "overall_score": best_vendor["overall_score"],
                "rank": best_vendor["rank"],
            },

            "vendor_issues": vendor_issues,
        }

    elif eligible_vendors:
        procurement_recommendation = {
            "status": "eligible_but_unranked",
            "message": (
                "Eligible vendors are available, but they cannot be ranked "
                "because there are no positive-weight scoring criteria."
            ),
            "recommended_vendor": None,
            "vendor_issues": vendor_issues,
        }

    else:
        procurement_recommendation = {
            "status": "no_eligible_vendor",

            "message": (
                "No vendor currently satisfies all mandatory "
                "procurement requirements with sufficient evidence."
            ),

            "recommended_vendor": None,

            "vendor_issues": vendor_issues,
        }

    # Nobody is eligible yet: name the closest vendor that has failed no
    # mandatory requirement and passed more than half of them.
    if not eligible_vendors:
        mandatory_ids = {item.id for item in mandatory_requirements}
        candidates = [
            vendor for vendor in vendor_results
            if vendor["eligibility_status"] == "Insufficient Data"
            and vendor["overall_score"] is not None
            and sum(
                1 for item in vendor["requirement_results"]
                if item["requirement_id"] in mandatory_ids
                and item["result"] == "pass"
            ) * 2 > len(mandatory_ids)
        ]
        best_score = max(
            (vendor["overall_score"] for vendor in candidates), default=None
        )
        leaders = [
            vendor for vendor in candidates
            if vendor["overall_score"] == best_score
        ]

        # A tie is left for the buyer to decide.
        if len(leaders) == 1:
            leader = leaders[0]
            pending = next(
                [issue["requirement"] for issue in entry["issues"]]
                for entry in vendor_issues
                if entry["vendor_id"] == leader["vendor_id"]
            )
            procurement_recommendation.update({
                "status": "conditional_recommendation",
                "message": (
                    f"Conditionally recommended: {leader['vendor_name']}, "
                    f"pending confirmation of: {', '.join(pending)}. "
                    "Not yet eligible."
                ),
                "conditional_vendor": {
                    "vendor_id": leader["vendor_id"],
                    "vendor_name": leader["vendor_name"],
                    "overall_score": leader["overall_score"],
                    "pending": pending,
                },
            })

    eligible_numeric_vendors = [
        vendor for vendor in eligible_vendors
        if vendor["overall_score"] is not None
    ]
    eligible_unranked_vendors = [
        vendor for vendor in eligible_vendors
        if vendor["overall_score"] is None
    ]
    insufficient_data_vendors = [
        vendor for vendor in vendor_results
        if vendor["eligibility_status"] == "Insufficient Data"
    ]
    disqualified_vendors = [
        vendor for vendor in vendor_results
        if vendor["eligibility_status"] == "Disqualified"
    ]
    not_evaluated_vendors = [
        vendor for vendor in vendor_results
        if vendor["eligibility_status"] == "Not Evaluated"
    ]
    ordered_vendor_results = (
        eligible_numeric_vendors
        + eligible_unranked_vendors
        + insufficient_data_vendors
        + disqualified_vendors
        + not_evaluated_vendors
    )

    # --------------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------------

    return {
        "session_id": session_id,

        "requirements": [
            {
                "id": requirement.id,
                "name": requirement.name,
                "category": requirement.category,
                "expected_value": requirement.expected_value,
                "operator": requirement.operator,
                "comparison_method": requirement.comparison_method,
                "unit": requirement.unit,
                "expected_value_data": requirement.expected_value_data,
                "weight": requirement.weight,
                "is_mandatory": requirement.is_mandatory,
            }
            for requirement in requirements
        ],

        "vendors": ordered_vendor_results,

        "procurement_recommendation": procurement_recommendation,
    }
