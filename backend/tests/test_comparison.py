
import pytest
from types import SimpleNamespace

from app.services.evaluation_service import (
    compare_values,
    compare_text,
    evaluate_requirement,
    infer_unit_from_text,
    get_actual_unit,
    compare_range,
    evidence_supports_extracted_value,
    extract_evidence_numeric_measurements,
    _serialize_requirement_result,
)
from app.services.normalization_service import normalize_unit
from app.services.evaluation_service import get_comparison
from app.models.analysis_session import AnalysisSession
from app.models.document import Document
from app.models.extracted_vendor_data import ExtractedVendorData
from app.models.procurement_requirement import ProcurementRequirement
from app.models.requirement_evaluation import RequirementEvaluation
from app.models.requirement_evaluations import Evaluation
from app.models.session_vendor import SessionVendor


class ComparisonQueryStub:
    def __init__(self, entities, data, counters):
        self.entities = entities
        self.data = data
        self.counters = counters

    def filter(self, *args):
        return self

    def order_by(self, *args):
        return self

    def outerjoin(self, *args):
        join_index = self.counters["outerjoins"]
        expected_joins = (
            (
                ExtractedVendorData,
                "requirement_evaluations.extracted_data_id = "
                "extracted_vendor_data.id",
            ),
            (
                Document,
                "extracted_vendor_data.document_id = documents.id",
            ),
        )
        assert join_index < len(expected_joins), "Unexpected extra outer join"
        expected_model, expected_condition = expected_joins[join_index]
        assert len(args) == 2
        assert args[0] is expected_model
        assert str(args[1]) == expected_condition
        self.counters["outerjoins"] += 1
        return self

    def all(self):
        if self.entities == (RequirementEvaluation, ExtractedVendorData, Document):
            return self.data["joined_results"]
        if self.entities == (SessionVendor,):
            return [self.data["vendor"]]
        if self.entities == (ProcurementRequirement,):
            return [self.data["requirement"]]
        if self.entities == (Document,):
            return [self.data["document"]] if self.data["document"] else []
        if self.entities == (ExtractedVendorData,):
            return [self.data["extracted"]] if self.data["extracted"] else []
        raise AssertionError(f"Unexpected query entities: {self.entities}")

    def first(self):
        if self.entities == (AnalysisSession,):
            return self.data["session"]
        if self.entities == (Evaluation,):
            return self.data["evaluation"]
        raise AssertionError(f"Unexpected first() query: {self.entities}")


class ComparisonDatabaseStub:
    def __init__(self, data):
        self.data = data
        self.counters = {"outerjoins": 0}

    def query(self, *entities):
        return ComparisonQueryStub(entities, self.data, self.counters)


def make_get_comparison_fixture(extracted=True, document=True):
    requirement = SimpleNamespace(
        id=11, name="RAM", category="technical", expected_value="16 GB",
        operator=">=", comparison_method="numeric", unit="GB",
        expected_value_data={"minimum": 16}, weight=1.0, is_mandatory=True,
    )
    extraction = SimpleNamespace(
        id=21, document_id=31, field_name="ram", extracted_value="16 GB",
        normalized_value="16", unit="GB", normalized_unit="GB",
        measurement_type="capacity", confidence_score=0.95,
        evidence_text="Memory capacity is 16 GB.", page_number=4,
    ) if extracted else None
    source_document = SimpleNamespace(
        id=31, session_id=7, vendor_id=5, original_filename="offer.pdf",
    ) if document else None
    result = SimpleNamespace(
        requirement_id=11, result="pass", expected_value="16 GB",
        actual_value="16", explanation="Value meets requirement.",
        evidence_text="ram: Memory capacity is 16 GB.",
        extracted_data_id=21 if extracted else 404,
    )
    return {
        "session": SimpleNamespace(id=7),
        "vendor": SimpleNamespace(id=5, vendor_name="Acme"),
        "requirement": requirement,
        "evaluation": SimpleNamespace(
            id=41, overall_score=90.0, technical_score=90.0,
            commercial_score=80.0, delivery_score=85.0,
            warranty_score=75.0, summary="Strong offer.",
            recommendation="Recommended",
        ),
        "extracted": extraction,
        "document": source_document,
        "joined_results": [
            (result, extraction, source_document if extraction else None)
        ],
    }


def test_get_comparison_returns_traceability_and_existing_fields():
    db = ComparisonDatabaseStub(make_get_comparison_fixture())

    response = get_comparison(db, 7)

    assert response["requirements"] == [{
        "id": 11, "name": "RAM", "category": "technical",
        "expected_value": "16 GB", "operator": ">=",
        "comparison_method": "numeric", "unit": "GB",
        "expected_value_data": {"minimum": 16}, "weight": 1.0,
        "is_mandatory": True,
    }]
    vendor = response["vendors"][0]
    requirement_result = vendor["requirement_results"][0]
    assert requirement_result["extracted_data_id"] == 21
    assert requirement_result["extracted_value"] == "16 GB"
    assert requirement_result["normalized_value"] == "16"
    assert requirement_result["unit"] == "GB"
    assert requirement_result["normalized_unit"] == "GB"
    assert requirement_result["page_number"] == 4
    assert requirement_result["source_document_id"] == 31
    assert requirement_result["original_filename"] == "offer.pdf"
    assert requirement_result["result"] == "pass"
    assert requirement_result["expected_value"] == "16 GB"
    assert requirement_result["actual_value"] == "16"
    assert requirement_result["explanation"] == "Value meets requirement."
    assert requirement_result["evidence_text"] == "ram: Memory capacity is 16 GB."
    assert requirement_result["operator"] == ">="
    assert requirement_result["comparison_method"] == "numeric"
    assert requirement_result["requirement_unit"] == "GB"
    assert requirement_result["expected_value_data"] == {"minimum": 16}
    assert db.counters["outerjoins"] == 2


def test_get_comparison_handles_missing_extracted_data():
    db = ComparisonDatabaseStub(make_get_comparison_fixture(extracted=False))

    result = get_comparison(db, 7)["vendors"][0]["requirement_results"][0]

    assert result["extracted_data_id"] == 404
    assert result["extracted_value"] is None
    assert result["normalized_value"] is None
    assert result["source_document_id"] is None
    assert result["original_filename"] is None


def test_get_comparison_handles_missing_document():
    db = ComparisonDatabaseStub(make_get_comparison_fixture(document=False))

    result = get_comparison(db, 7)["vendors"][0]["requirement_results"][0]

    assert result["extracted_data_id"] == 21
    assert result["extracted_value"] == "16 GB"
    assert result["page_number"] == 4
    assert result["source_document_id"] is None
    assert result["original_filename"] is None


def make_traceability_records(extracted_data=None, document=None, requirement=None):
    item = SimpleNamespace(
        requirement_id=11,
        result="pass",
        expected_value="16 GB",
        actual_value="16",
        explanation="Value meets requirement.",
        evidence_text="ram: Memory capacity is 16 GB.",
        extracted_data_id=21 if extracted_data is not None else None,
    )
    requirement = requirement or SimpleNamespace(
        operator=">=",
        comparison_method="numeric",
        unit="GB",
        expected_value_data={"minimum": 16},
    )
    return _serialize_requirement_result(item, requirement, extracted_data, document)


def test_comparison_traceability_includes_linked_extraction_and_document():
    extracted = SimpleNamespace(
        extracted_value="16 GB", normalized_value="16", unit="GB",
        normalized_unit="GB", measurement_type="capacity",
        evidence_text="Memory capacity is 16 GB.", page_number=4,
    )
    document = SimpleNamespace(id=31, original_filename="offer.pdf")

    result = make_traceability_records(extracted, document)

    assert result["extracted_data_id"] == 21
    assert result["extracted_value"] == "16 GB"
    assert result["normalized_value"] == "16"
    assert result["unit"] == "GB"
    assert result["normalized_unit"] == "GB"
    assert result["measurement_type"] == "capacity"
    assert result["source_evidence_text"] == "Memory capacity is 16 GB."
    assert result["page_number"] == 4
    assert result["source_document_id"] == 31
    assert result["original_filename"] == "offer.pdf"
    assert result["operator"] == ">="
    assert result["comparison_method"] == "numeric"
    assert result["requirement_unit"] == "GB"
    assert result["expected_value_data"] == {"minimum": 16}
    # Existing response fields remain present and unchanged.
    assert result["result"] == "pass"
    assert result["expected_value"] == "16 GB"
    assert result["actual_value"] == "16"
    assert result["explanation"] == "Value meets requirement."
    assert result["evidence_text"] == "ram: Memory capacity is 16 GB."


def test_comparison_traceability_handles_missing_extracted_record():
    result = make_traceability_records()

    assert result["extracted_data_id"] is None
    for key in (
        "extracted_value", "normalized_value", "unit", "normalized_unit",
        "measurement_type", "source_evidence_text", "page_number",
        "source_document_id", "original_filename",
    ):
        assert result[key] is None


def test_comparison_traceability_handles_missing_document():
    extracted = SimpleNamespace(
        extracted_value="16 GB", normalized_value=None, unit="GB",
        normalized_unit=None, measurement_type=None,
        evidence_text="Memory capacity is 16 GB.", page_number=None,
    )

    result = make_traceability_records(extracted, None)

    assert result["extracted_value"] == "16 GB"
    assert result["source_document_id"] is None
    assert result["original_filename"] is None
    assert result["page_number"] is None
    assert result["normalized_value"] is None


def test_comparison_traceability_handles_missing_optional_metadata():
    extracted = SimpleNamespace(extracted_value="16 GB")

    result = make_traceability_records(extracted, SimpleNamespace(id=31))

    assert result["extracted_value"] == "16 GB"
    assert result["normalized_value"] is None
    assert result["unit"] is None
    assert result["normalized_unit"] is None
    assert result["measurement_type"] is None
    assert result["source_evidence_text"] is None
    assert result["page_number"] is None
    assert result["source_document_id"] == 31
    assert result["original_filename"] is None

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


def make_evidence_requirement():
    return SimpleNamespace(
        id=501,
        name="Warranty Coverage",
        concept="warranty_coverage",
        expected_value="onsite support",
        expected_value_data=None,
        unit=None,
        value_type="text",
        comparison_method="set_contains",
        operator="contains",
        evidence_required=True,
    )


def make_evidence_field(value, evidence, **overrides):
    attributes = {
        "id": 601,
        "field_name": "warranty_coverage",
        "extracted_value": value,
        "normalized_value": None,
        "unit": None,
        "normalized_unit": None,
        "measurement_type": "specification",
        "confidence_score": 0.95,
        "evidence_text": evidence,
        "page_number": 2,
        "verification_status": "pending",
    }
    attributes.update(overrides)
    return SimpleNamespace(**attributes)


@pytest.mark.parametrize("evidence", [None, "", "   "])
def test_evidence_required_rejects_missing_or_empty_evidence(evidence):
    field = make_evidence_field("onsite support", evidence)
    outcome = evaluate_requirement(
        make_evidence_requirement(),
        [field],
    )

    assert outcome["result"] == "unknown"


def test_evidence_required_accepts_evidence_supporting_extracted_value():
    field = make_evidence_field(
        "onsite support",
        "Warranty includes onsite support.",
    )
    outcome = evaluate_requirement(
        make_evidence_requirement(),
        [field],
    )

    assert outcome["result"] == "pass"


def test_unrelated_negation_does_not_invalidate_matching_evidence():
    field = make_evidence_field(
        "onsite support",
        "No issue was found; onsite support is available.",
    )
    outcome = evaluate_requirement(
        make_evidence_requirement(),
        [field],
    )

    assert outcome["result"] == "pass"


def test_text_evidence_does_not_combine_tokens_from_separate_sentences():
    field = make_evidence_field(
        "onsite support",
        "Warranty includes onsite service. Support may be arranged separately.",
    )

    assert not evidence_supports_extracted_value(field)


def test_evidence_required_rejects_explicitly_contradictory_evidence():
    field = make_evidence_field(
        "onsite support",
        "Warranty does not include onsite support.",
    )
    outcome = evaluate_requirement(
        make_evidence_requirement(),
        [field],
    )

    assert outcome["result"] == "unknown"


def test_evidence_required_rejects_ambiguous_evidence():
    field = make_evidence_field(
        "onsite support",
        "Support may be available on request.",
    )
    outcome = evaluate_requirement(
        make_evidence_requirement(),
        [field],
    )

    assert outcome["result"] == "unknown"


def test_evidence_numeric_formatting_difference_is_supported():
    field = make_evidence_field(
        "16 GB",
        "Memory capacity is stated as 16.0 GB.",
        measurement_type="capacity",
        unit="GB",
        normalized_value="16",
        normalized_unit="GB",
    )

    assert evidence_supports_extracted_value(field)


def test_numeric_evidence_skips_unrelated_number_before_relevant_value():
    field = make_evidence_field(
        "16 GB",
        "The device has 2 USB ports; RAM capacity is 16 GB.",
        measurement_type="capacity",
        unit="GB",
        normalized_value="16",
        normalized_unit="GB",
    )

    assert evidence_supports_extracted_value(field)


def test_numeric_evidence_with_conflicting_values_is_ambiguous():
    field = make_evidence_field(
        "16 GB",
        "RAM is 16 GB; the replacement RAM is 32 GB.",
        measurement_type="capacity",
        unit="GB",
        normalized_value="16",
        normalized_unit="GB",
    )

    assert not evidence_supports_extracted_value(field)


def test_evidence_normalized_value_and_compatible_unit_are_supported():
    field = make_evidence_field(
        "1 TB",
        "Memory capacity is 1024 GB.",
        measurement_type="capacity",
        unit="TB",
        normalized_value="1024",
        normalized_unit="GB",
    )

    assert evidence_supports_extracted_value(field)


@pytest.mark.parametrize(
    "symbol, expected_unit",
    [("₹", "inr"), ("$", "usd"), ("€", "eur"), ("£", "gbp")],
)
def test_currency_prefix_numeric_evidence_is_parsed(symbol, expected_unit):
    measurements = extract_evidence_numeric_measurements(
        f"Quoted price: {symbol}1,25,000"
    )

    assert len(measurements) == 1
    assert measurements[0]["value"] == 125000.0
    assert measurements[0]["unit"] == expected_unit


@pytest.mark.parametrize("evidence", [None, "", "RAM is actually 32 GB"])
def test_evidence_required_false_ignores_evidence_consistency(evidence):
    requirement = SimpleNamespace(
        id=502,
        name="RAM",
        concept="ram",
        expected_value="16",
        expected_value_data=None,
        unit="GB",
        value_type="numeric",
        comparison_method="numeric",
        operator="==",
        evidence_required=False,
    )
    field = make_evidence_field(
        "16 GB",
        evidence,
        field_name="ram",
        measurement_type="capacity",
        unit="GB",
        normalized_value="16",
        normalized_unit="GB",
    )

    outcome = evaluate_requirement(requirement, [field])

    assert outcome["result"] == "pass"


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
