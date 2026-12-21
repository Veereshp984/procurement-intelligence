
import pytest
from types import SimpleNamespace

from app.services.evaluation_service import (
    compare_values,
    compare_text,
    evaluate_requirement,
    infer_unit_from_text,
    get_actual_unit,
    compare_range,
)
from app.services.normalization_service import normalize_unit

# ============================================================
# 1. BASIC TEXT COMPARISON TESTS
# ============================================================

def test_processor_matching():
    result, explanation = compare_values(
        "Intel Core i7-1365U, 10 cores",
        "Intel Core i7-1365U",
        "=",
        force_text=True,
    )

    assert result == "pass"


def test_processor_mismatch():
    result, explanation = compare_values(
        "Intel Core i5-1345U",
        "Intel Core i7-1365U",
        "=",
        force_text=True,
    )

    assert result == "fail"


def test_text_exact_match_passes():
    result, _ = compare_text(
        "ISO certified by the manufacturer",
        "ISO certified",
        "=",
    )

    assert result == "pass"


def test_text_semantic_equivalent_uses_existing_phrase_match():
    result, _ = compare_text(
        "ISO certified by the manufacturer",
        "ISO certified",
        "semantic_equivalent",
    )

    assert result == "pass"


def test_text_explicit_contradiction_fails():
    result, explanation = compare_text(
        "Onsite support is not available",
        "onsite support",
        "=",
    )

    assert result == "fail"
    assert "contradicts" in explanation


def test_text_missing_evidence_is_unknown():
    result, _ = compare_text(None, "onsite support", "=")

    assert result == "unknown"


def test_text_partial_evidence_is_unknown():
    result, explanation = compare_text(
        "Onsite service is available",
        "onsite support",
        "contains",
    )

    assert result == "unknown"
    assert "support" in explanation


def test_text_ambiguous_evidence_is_unknown():
    result, _ = compare_text(
        "Support may be available on request",
        "onsite support",
        "semantic_equivalent",
    )

    assert result == "unknown"


def test_text_not_equal_fails_when_excluded_text_is_present():
    result, _ = compare_text(
        "ISO certified",
        "ISO certified",
        "!=",
    )

    assert result == "fail"


def test_text_not_equal_passes_when_excluded_text_is_absent():
    result, _ = compare_text(
        "Vendor offers a different certification",
        "ISO certified",
        "!=",
    )

    assert result == "pass"


# ============================================================
# 2. NUMERIC COMPARISON TESTS
# ============================================================

def test_ram_comparison():
    result, explanation = compare_values(
        32, 32, ">=",
        actual_unit="GB",
        expected_unit="GB",
    )

    assert result == "pass"


def test_storage_comparison():
    result, explanation = compare_values(
        1024, 1024, ">=",
        actual_unit="GB",
        expected_unit="GB",
    )

    assert result == "pass"


def test_warranty_comparison():
    result, explanation = compare_values(
        730, 730, ">=",
        actual_unit="days",
        expected_unit="days",
    )

    assert result == "pass"


def test_unit_conversion():
    result, explanation = compare_values(
        1024, 1024, ">=",
        actual_unit="TB",
        expected_unit="GB",
    )

    assert result == "pass"


@pytest.mark.parametrize(
    "actual, expected_result",
    [
        (10, "pass"),
        (20, "pass"),
        (15, "pass"),
        (9, "fail"),
        (21, "fail"),
    ],
)
def test_inclusive_range_comparison(actual, expected_result):
    result, _ = compare_range(
        actual,
        {"minimum": 10, "maximum": 20},
    )

    assert result == expected_result


def test_range_comparison_missing_vendor_value_is_unknown():
    result, _ = compare_range(
        None,
        {"minimum": 10, "maximum": 20},
    )

    assert result == "unknown"


def test_range_comparison_unit_mismatch_is_unknown():
    result, explanation = compare_range(
        15,
        {"minimum": 10, "maximum": 20, "unit": "GB"},
        actual_unit="cm",
    )

    assert result == "unknown"
    assert "Unit mismatch" in explanation


@pytest.mark.parametrize(
    "range_data",
    [
        None,
        [],
        {"minimum": 10},
        {"maximum": 20},
        {"minimum": "ten", "maximum": 20},
        {"minimum": 21, "maximum": 20},
    ],
)
def test_invalid_or_incomplete_range_is_unknown(range_data):
    result, _ = compare_range(15, range_data)

    assert result == "unknown"


def test_range_comparison_is_used_by_requirement_evaluator():
    requirement = SimpleNamespace(
        id=301,
        name="Temperature range",
        concept="temperature",
        expected_value="10 to 20 cm",
        expected_value_data={
            "minimum": 10,
            "maximum": 20,
            "unit": "cm",
        },
        unit="cm",
        value_type="range",
        comparison_method="range",
        operator=None,
        evidence_required=False,
    )
    field = SimpleNamespace(
        id=401,
        field_name="temperature",
        extracted_value="15 cm",
        normalized_value="150",
        normalized_unit="mm",
        unit="cm",
        measurement_type="dimensions",
        evidence_text="Temperature: 15 cm",
        verification_status="pending",
    )

    outcome = evaluate_requirement(requirement, [field])

    assert outcome["result"] == "pass"


def test_range_requirement_without_vendor_evidence_is_unknown():
    requirement = SimpleNamespace(
        id=302,
        name="Temperature range",
        concept="temperature",
        expected_value="10 to 20",
        expected_value_data={"minimum": 10, "maximum": 20},
        unit=None,
        value_type="range",
        comparison_method="range",
        operator=None,
        evidence_required=False,
    )

    outcome = evaluate_requirement(requirement, [])

    assert outcome["result"] == "unknown"


# ============================================================
# 3. WARRANTY TEXT COMPARISON TESTS
# ============================================================

def test_comprehensive_warranty_passes():
    result, _ = compare_text(
        "3 years onsite comprehensive warranty covering parts and labour",
        "3 years onsite comprehensive warranty",
        "contains",
    )

    assert result == "pass"


def test_explicitly_negated_warranty_fails():
    result, explanation = compare_text(
        "3 years onsite warranty, not comprehensive",
        "3 years onsite comprehensive warranty",
        "contains",
    )

    assert result == "fail"
    assert "comprehensive" in explanation
    assert "onsite" not in explanation


def test_missing_warranty_coverage_is_unknown():
    result, explanation = compare_text(
        "3 years onsite warranty",
        "3 years onsite comprehensive warranty",
        "contains",
    )

    assert result == "unknown"
    assert "comprehensive" in explanation


# ============================================================
# 4. REJECTED EVIDENCE TEST
# ============================================================

def test_rejected_evidence_is_not_used():

    requirement = SimpleNamespace(
        name="Warranty Coverage",
        concept="warranty_coverage",
        expected_value="comprehensive",
        unit=None,
        comparison_method="set_contains",
        value_type="set",
        operator="contains",
        evidence_required=True,
    )

    rejected_field = SimpleNamespace(
        id=101,
        field_name="warranty_coverage",
        extracted_value="comprehensive",
        normalized_value=None,
        measurement_type="specification",
        unit=None,
        normalized_unit=None,
        evidence_text="Vendor provides comprehensive warranty coverage.",
        confidence_score=0.99,
        verification_status="rejected",
    )

    outcome = evaluate_requirement(
        requirement,
        [rejected_field],
    )

    assert outcome["result"] == "unknown"
    assert outcome["extracted_data_id"] is None


# ============================================================
# 5. COMPOUND REQUIREMENT TEST HELPERS
# ============================================================

def make_compound_display_requirement(match="all"):

    return SimpleNamespace(
        id=40,
        name="Display",
        concept="display",
        expected_value="14-inch Full HD",
        expected_value_data={
            "components": [
                {
                    "name": "display_size",
                    "type": "numeric",
                    "value": 14,
                    "unit": "inch",
                    "operator": ">=",
                },
                {
                    "name": "resolution",
                    "type": "text",
                    "value": "Full HD",
                    "unit": None,
                    "operator": "contains",
                },
            ],
            "match": match,
        },
        unit=None,
        comparison_method="compound",
        value_type="compound",
        operator=None,
        evidence_required=False,
    )


def make_display_field(value):

    return SimpleNamespace(
        id=201,
        field_name="display",
        extracted_value=value,
        normalized_value=None,
        measurement_type="dimensions",
        unit=None,
        normalized_unit=None,
        evidence_text=f"Display: {value}",
        verification_status="pending",
    )


# ============================================================
# 6. COMPOUND REQUIREMENT TESTS
# ============================================================

def test_compound_display_requirement_passes():

    outcome = evaluate_requirement(
        make_compound_display_requirement(),
        [make_display_field("14-inch Full HD")],
    )

    assert outcome["result"] == "pass"


def test_compound_display_requirement_fails_size():

    outcome = evaluate_requirement(
        make_compound_display_requirement(),
        [make_display_field("13.3-inch Full HD")],
    )

    assert outcome["result"] == "fail"


def test_compound_display_requirement_unknown_missing_resolution():

    outcome = evaluate_requirement(
        make_compound_display_requirement(),
        [make_display_field("14-inch display")],
    )

    assert outcome["result"] == "unknown"


# ============================================================
# 7. COMPOUND MATCH ANY TEST
# ============================================================

def test_compound_requirement_match_any():

    requirement = make_compound_display_requirement(match="any")

    # Numeric component fails: 13.3 < 14.
    # Text component passes: Full HD is present.
    # With match="any", the overall result must pass.

    outcome = evaluate_requirement(
        requirement,
        [make_display_field("13.3-inch Full HD")],
    )

    assert outcome["result"] == "pass"
    assert "display_size: fail" in outcome["explanation"]
    assert "resolution: pass" in outcome["explanation"]


# ============================================================
# 8. MIXED NUMERIC AND TEXT COMPONENT TEST
# ============================================================

def test_compound_mixed_numeric_and_text_components_pass():

    requirement = make_compound_display_requirement(match="all")

    # Numeric component:
    # 15.6 inches >= 14 inches -> pass
    #
    # Text component:
    # Full HD contains Full HD -> pass
    #
    # Both must pass because match="all".

    outcome = evaluate_requirement(
        requirement,
        [make_display_field("15.6-inch Full HD")],
    )

    assert outcome["result"] == "pass"
    assert "display_size: pass" in outcome["explanation"]
    assert "resolution: pass" in outcome["explanation"]



# ============================================================
# 9. DURATION UNIT NORMALIZATION TESTS
# ============================================================

def test_business_day_normalization():
    assert normalize_unit("business day") == "business_days"
    assert normalize_unit("business days") == "business_days"


def test_working_day_normalization():
    assert normalize_unit("working day") == "working_days"
    assert normalize_unit("working days") == "working_days"


def test_calendar_day_normalization():
    assert normalize_unit("calendar day") == "days"
    assert normalize_unit("calendar days") == "days"


def test_business_day_inference():
    assert infer_unit_from_text("2 business days") == "business_days"


def test_working_day_inference():
    assert infer_unit_from_text("2 working days") == "working_days"


def test_calendar_day_inference():
    assert infer_unit_from_text("2 calendar days") == "days"


def test_get_actual_unit_normalizes_stored_unit():

    field = SimpleNamespace(
        normalized_unit="business day",
        unit="days",
        extracted_value="2 business days",
        field_name="delivery_period",
        measurement_type="duration",
    )

    assert get_actual_unit(field) == "business_days"


def test_business_days_and_calendar_days_are_not_interchangeable():

    result, explanation = compare_values(
        2,
        2,
        "<=",
        actual_unit="working_days",
        expected_unit="days",
    )

    assert result == "unknown"
    assert "Unit mismatch" in explanation


def test_business_days_and_working_days_remain_distinct():
    result, explanation = compare_values(
        2,
        2,
        "<=",
        actual_unit="business_days",
        expected_unit="working_days",
    )

    assert result == "unknown"
    assert "Unit mismatch" in explanation
    
    
    

def test_same_day_response_satisfies_next_business_day_deadline():
    result, explanation = compare_values(
        0,
        1,
        "<=",
        actual_unit="working_days",
        expected_unit="working_days",
    )

    assert result == "pass"


def test_next_business_day_response_satisfies_deadline():
    result, explanation = compare_values(
        1,
        1,
        "<=",
        actual_unit="working_days",
        expected_unit="working_days",
    )

    assert result == "pass"


def test_two_business_day_response_fails_next_business_day_deadline():
    result, explanation = compare_values(
        2,
        1,
        "<=",
        actual_unit="working_days",
        expected_unit="working_days",
    )

    assert result == "fail"
