
import pytest
from types import SimpleNamespace

from app.services.evaluation_service import (
    compare_values,
    compare_text,
    evaluate_requirement,
    infer_unit_from_text,
    get_actual_value,
    get_actual_unit,
    compare_range,
    evidence_supports_extracted_value,
    extract_evidence_numeric_measurements,
    extract_duration_number,
    compare_numeric,
    _serialize_requirement_result,
    calculate_category_scores,
    calculate_overall_score,
    get_standard_category_score,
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
        self.join_index = 0

    def filter(self, *args):
        return self

    def order_by(self, *args):
        return self

    def outerjoin(self, *args):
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
        assert self.join_index < len(expected_joins), "Unexpected extra outer join"
        expected_model, expected_condition = expected_joins[self.join_index]
        assert len(args) == 2
        assert args[0] is expected_model
        assert str(args[1]) == expected_condition
        self.join_index += 1
        self.counters["outerjoins"] += 1
        return self

    def all(self):
        if self.entities == (RequirementEvaluation, ExtractedVendorData, Document):
            sequences = self.data.get("joined_results_by_vendor")
            if sequences is not None:
                index = self.counters.get("joined_calls", 0)
                self.counters["joined_calls"] = index + 1
                return sequences[index]
            return self.data["joined_results"]
        if self.entities == (SessionVendor,):
            return self.data.get("vendors", [self.data.get("vendor")])
        if self.entities == (ProcurementRequirement,):
            return self.data.get("requirements", [self.data.get("requirement")])
        if self.entities == (Document,):
            sequences = self.data.get("documents_by_vendor")
            if sequences is not None:
                index = self.counters.get("document_calls", 0)
                self.counters["document_calls"] = index + 1
                return sequences[index]
            return [self.data["document"]] if self.data["document"] else []
        if self.entities == (ExtractedVendorData,):
            sequences = self.data.get("extracted_by_vendor")
            if sequences is not None:
                index = self.counters.get("extracted_calls", 0)
                self.counters["extracted_calls"] = index + 1
                return sequences[index]
            return [self.data["extracted"]] if self.data["extracted"] else []
        raise AssertionError(f"Unexpected query entities: {self.entities}")

    def first(self):
        if self.entities == (AnalysisSession,):
            return self.data["session"]
        if self.entities == (Evaluation,):
            evaluations = self.data.get("evaluations")
            if evaluations is not None:
                index = self.counters.get("evaluation_calls", 0)
                self.counters["evaluation_calls"] = index + 1
                return evaluations[index]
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


def _scoring_requirements(weights, category="technical", mandatory=False):
    return [
        SimpleNamespace(
            id=index + 1,
            category=category,
            weight=weight,
            is_mandatory=mandatory,
        )
        for index, weight in enumerate(weights)
    ]


def test_overall_score_uses_positive_weights_for_pass_fail_unknown():
    requirements = _scoring_requirements([2, 1, 3])

    assert calculate_overall_score(
        requirements, {1: "pass", 2: "fail", 3: "unknown"}
    ) == pytest.approx(33.333333)


@pytest.mark.parametrize(
    "statuses, expected",
    [
        ({1: "pass", 2: "pass"}, 100.0),
        ({1: "fail", 2: "fail"}, 0.0),
        ({1: "unknown", 2: "unknown"}, 0.0),
    ],
)
def test_overall_score_all_pass_fail_or_unknown(statuses, expected):
    assert calculate_overall_score(_scoring_requirements([1, 1]), statuses) == expected


def test_category_score_uses_weighted_pass_fail_unknown_denominator():
    requirements = _scoring_requirements([2, 1, 3])
    scores = calculate_category_scores(
        requirements,
        {1: "pass", 2: "fail", 3: "unknown"},
    )

    assert scores["technical"] == {
        "passed_weight": 2.0,
        "total_weight": 6.0,
    }
    assert get_standard_category_score(scores, ["technical"]) == pytest.approx(
        100 / 3
    )


def test_zero_weight_is_excluded_from_overall_and_category_scores():
    requirements = _scoring_requirements([2, 0])
    statuses = {1: "fail", 2: "pass"}

    assert calculate_overall_score(requirements, statuses) == 0.0
    category_scores = calculate_category_scores(requirements, statuses)
    assert category_scores["technical"] == {
        "passed_weight": 0.0,
        "total_weight": 2.0,
    }
    assert get_standard_category_score(category_scores, ["technical"]) == 0.0


def test_no_positive_weight_returns_none_for_overall_and_category_scores():
    requirements = _scoring_requirements([0, 0])

    assert calculate_overall_score(requirements, {1: "pass", 2: "pass"}) is None
    category_scores = calculate_category_scores(requirements, {1: "pass", 2: "pass"})
    assert get_standard_category_score(category_scores, ["technical"]) is None


@pytest.mark.parametrize(
    "weight",
    [-1, "invalid", True, float("nan"), float("inf"), float("-inf")],
)
def test_invalid_weights_are_rejected_by_scoring(weight):
    requirements = _scoring_requirements([weight])

    with pytest.raises(ValueError, match="finite non-negative"):
        calculate_overall_score(requirements, {1: "pass"})
    with pytest.raises(ValueError, match="finite non-negative"):
        calculate_category_scores(requirements, {1: "pass"})


def test_optional_unknown_scored_zero_when_weight_is_positive():
    requirements = _scoring_requirements([1], mandatory=False)
    assert calculate_overall_score(requirements, {1: "unknown"}) == 0.0


def test_mandatory_unknown_and_fail_statuses_remain_distinct_in_comparison_gate():
    unknown_data = make_get_comparison_fixture()
    unknown_data["requirement"].weight = 1.0
    unknown_data["joined_results"][0][0].result = "unknown"
    unknown_data["evaluation"].overall_score = 0.0
    unknown_response = get_comparison(ComparisonDatabaseStub(unknown_data), 7)
    assert unknown_response["vendors"][0]["eligibility_status"] == "Insufficient Data"

    failed_data = make_get_comparison_fixture()
    failed_data["joined_results"][0][0].result = "fail"
    failed_data["evaluation"].overall_score = 0.0
    failed_response = get_comparison(ComparisonDatabaseStub(failed_data), 7)
    assert failed_response["vendors"][0]["eligibility_status"] == "Disqualified"


def test_optional_unknown_does_not_independently_block_eligibility():
    data = make_get_comparison_fixture()
    data["requirement"].is_mandatory = False
    data["joined_results"][0][0].result = "unknown"
    data["evaluation"].overall_score = 0.0

    response = get_comparison(ComparisonDatabaseStub(data), 7)

    assert response["vendors"][0]["eligibility_status"] == "Eligible"


def test_vendors_with_different_coverage_keep_overall_score_ranking():
    requirements = [
        SimpleNamespace(
            id=index, name=f"Optional {index}", category="technical",
            expected_value="yes", operator="=", comparison_method="boolean",
            unit=None, expected_value_data=None, weight=1.0,
            is_mandatory=False,
        )
        for index in (1, 2)
    ]
    result = lambda requirement_id, status: SimpleNamespace(
        requirement_id=requirement_id, result=status,
        expected_value="yes", actual_value=None, explanation="", evidence_text=None,
        extracted_data_id=None,
    )
    data = {
        "session": SimpleNamespace(id=7),
        "vendors": [
            SimpleNamespace(id=5, vendor_name="Lower overall"),
            SimpleNamespace(id=6, vendor_name="Higher overall"),
        ],
        "requirements": requirements,
        "evaluations": [
            SimpleNamespace(id=41, overall_score=60.0, technical_score=None,
                            commercial_score=None, delivery_score=None,
                            warranty_score=None, summary="", recommendation="Needs Review"),
            SimpleNamespace(id=42, overall_score=80.0, technical_score=None,
                            commercial_score=None, delivery_score=None,
                            warranty_score=None, summary="", recommendation="Needs Review"),
        ],
        "documents_by_vendor": [[], []],
        "joined_results_by_vendor": [
            [(result(1, "pass"), None, None), (result(2, "unknown"), None, None)],
            [(result(1, "pass"), None, None), (result(2, "fail"), None, None)],
        ],
    }

    response = get_comparison(ComparisonDatabaseStub(data), 7)
    vendors_by_name = {
        vendor["vendor_name"]: vendor for vendor in response["vendors"]
    }
    lower = vendors_by_name["Lower overall"]
    higher = vendors_by_name["Higher overall"]

    assert lower["overall_score"] == 60.0
    assert higher["overall_score"] == 80.0
    assert lower["evidence_coverage"] == 50.0
    assert lower["evaluated_pass_rate"] == 100.0
    assert higher["evidence_coverage"] == 100.0
    assert higher["evaluated_pass_rate"] == 50.0
    assert higher["rank"] == 1
    assert lower["rank"] == 2


def _comparison_data_for_scores(scores, statuses=None):
    statuses = statuses or ["pass"] * len(scores)
    requirement = SimpleNamespace(
        id=1, name="Mandatory spec", category="technical",
        expected_value="yes", operator="=", comparison_method="boolean",
        unit=None, expected_value_data=None, weight=1.0,
        is_mandatory=True,
    )
    vendors = [
        SimpleNamespace(id=index + 1, vendor_name=f"Vendor {index + 1}")
        for index in range(len(scores))
    ]
    evaluations = [
        SimpleNamespace(
            id=index + 100,
            overall_score=score,
            technical_score=None,
            commercial_score=None,
            delivery_score=None,
            warranty_score=None,
            summary="",
            recommendation="Meets Requirements",
        )
        for index, score in enumerate(scores)
    ]
    joined_results = [
        [(
            SimpleNamespace(
                requirement_id=1,
                result=status,
                expected_value="yes",
                actual_value="yes" if status == "pass" else None,
                explanation="",
                evidence_text=None,
                extracted_data_id=None,
            ),
            None,
            None,
        )]
        for status in statuses
    ]
    return {
        "session": SimpleNamespace(id=7),
        "vendors": vendors,
        "requirements": [requirement],
        "evaluations": evaluations,
        "documents_by_vendor": [[] for _ in scores],
        "joined_results_by_vendor": joined_results,
    }


def _ranked_vendor_names(scores, statuses=None):
    response = get_comparison(
        ComparisonDatabaseStub(_comparison_data_for_scores(scores, statuses)),
        7,
    )
    return [vendor["vendor_name"] for vendor in response["vendors"]], response["vendors"]


def test_eligible_vendors_with_numeric_scores_rank_descending():
    names, vendors = _ranked_vendor_names([60.0, 95.0, 80.0])

    assert names == ["Vendor 2", "Vendor 3", "Vendor 1"]
    assert [vendor["rank"] for vendor in vendors] == [1, 2, 3]


def test_eligible_vendors_with_none_scores_remain_eligible_and_stable():
    names, vendors = _ranked_vendor_names([None, None, None])

    assert names == ["Vendor 1", "Vendor 2", "Vendor 3"]
    assert all(vendor["eligibility_status"] == "Eligible" for vendor in vendors)
    assert all(vendor["rank"] is None for vendor in vendors)
    assert all("no positive-weight scoring criteria" in vendor["ranking_reason"] for vendor in vendors)


def test_all_eligible_none_score_vendors_return_no_recommendation_without_error():
    response = get_comparison(
        ComparisonDatabaseStub(_comparison_data_for_scores([None, None])),
        7,
    )

    recommendation = response["procurement_recommendation"]
    assert recommendation["status"] == "eligible_but_unranked"
    assert recommendation["recommended_vendor"] is None
    assert "no positive-weight scoring criteria" in recommendation["message"]


def test_numeric_scores_rank_before_none_scores_and_none_order_is_stable():
    names, vendors = _ranked_vendor_names([None, 70.0, None, 90.0])

    assert names == ["Vendor 4", "Vendor 2", "Vendor 1", "Vendor 3"]
    assert [vendor["rank"] for vendor in vendors] == [1, 2, None, None]
    assert [vendor["eligibility_status"] for vendor in vendors] == [
        "Eligible", "Eligible", "Eligible", "Eligible",
    ]
    assert "no positive-weight scoring criteria" in vendors[2]["ranking_reason"]
    assert "no positive-weight scoring criteria" in vendors[3]["ranking_reason"]


def test_mixed_numeric_and_none_scores_recommend_numeric_vendor():
    response = get_comparison(
        ComparisonDatabaseStub(_comparison_data_for_scores([None, 70.0, None, 90.0])),
        7,
    )

    assert response["procurement_recommendation"]["status"] == "vendor_available"
    assert response["procurement_recommendation"]["recommended_vendor"]["vendor_name"] == "Vendor 4"
    assert response["procurement_recommendation"]["recommended_vendor"]["overall_score"] == 90.0


def test_equal_numeric_scores_keep_stable_vendor_order():
    names, _ = _ranked_vendor_names([75.0, 75.0, 75.0])

    assert names == ["Vendor 1", "Vendor 2", "Vendor 3"]


def test_numeric_scores_preserve_existing_recommendation_contract():
    response = get_comparison(
        ComparisonDatabaseStub(_comparison_data_for_scores([60.0, 95.0, 80.0])),
        7,
    )

    recommendation = response["procurement_recommendation"]
    assert recommendation["status"] == "vendor_available"
    assert recommendation["recommended_vendor"]["vendor_name"] == "Vendor 2"
    assert recommendation["recommended_vendor"]["overall_score"] == 95.0


def test_get_comparison_orders_mixed_eligibility_groups_stably():
    statuses = [
        "pass", "pass", "unknown", "fail", "pass",
        "pass", "unknown", "fail", "pass", "pass",
    ]
    data = _comparison_data_for_scores(
        [None, 50.0, 80.0, 70.0, 25.0, 90.0, 60.0, 40.0, None, 10.0],
        statuses,
    )
    # Vendors 5 and 10 have not been evaluated; their supplied score is ignored.
    data["evaluations"][4] = None
    data["evaluations"][9] = None
    data["joined_results_by_vendor"] = [
        result_rows
        for index, result_rows in enumerate(data["joined_results_by_vendor"])
        if index not in {4, 9}
    ]

    response = get_comparison(ComparisonDatabaseStub(data), 7)
    vendors = response["vendors"]

    assert [vendor["vendor_name"] for vendor in vendors] == [
        "Vendor 6", "Vendor 2", "Vendor 1", "Vendor 9",
        "Vendor 3", "Vendor 7", "Vendor 4", "Vendor 8",
        "Vendor 5", "Vendor 10",
    ]
    assert [vendor["eligibility_status"] for vendor in vendors] == [
        "Eligible", "Eligible", "Eligible", "Eligible",
        "Insufficient Data", "Insufficient Data",
        "Disqualified", "Disqualified",
        "Not Evaluated", "Not Evaluated",
    ]
    assert [vendor["rank"] for vendor in vendors] == [
        1, 2, None, None, None, None, None, None, None, None,
    ]


@pytest.mark.parametrize(
    "status, expected_eligibility",
    [("unknown", "Insufficient Data"), ("fail", "Disqualified")],
)
def test_none_score_does_not_change_mandatory_unknown_or_fail_gate(
    status,
    expected_eligibility,
):
    _, vendors = _ranked_vendor_names([None], [status])

    assert vendors[0]["eligibility_status"] == expected_eligibility
    assert vendors[0]["rank"] is None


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


@pytest.mark.parametrize(
    "historical_value, original_value, original_unit, expected_value, expected_unit",
    [
        ("180", "6 months", "months", "6 months", "months"),
        ("180", "6 months", "days", "6 months", "months"),
        ("365", "1", "years", "1", "years"),
    ],
)
def test_historical_month_year_values_use_original_unit_and_value(
    historical_value, original_value, original_unit, expected_value, expected_unit
):
    field = SimpleNamespace(
        extracted_value=original_value,
        normalized_value=historical_value,
        unit=original_unit,
        normalized_unit="days",
        measurement_type="duration",
        field_name="warranty_duration",
    )

    assert get_actual_value(field) == expected_value
    assert get_actual_unit(field) == expected_unit


@pytest.mark.parametrize(
    "actual, expected, actual_unit, expected_unit",
    [
        ("6 months", "6 months", "months", "months"),
        ("1 year", "1 year", "years", "years"),
    ],
)
def test_months_compare_with_months_and_years_with_years(
    actual, expected, actual_unit, expected_unit
):
    result, _ = compare_numeric(
        actual, expected, "==", actual_unit, expected_unit,
        measurement_type="duration",
    )

    assert result == "pass"


@pytest.mark.parametrize(
    "actual, expected, actual_unit, expected_unit",
    [
        ("6 months", "180 days", "months", "days"),
        ("6 months", "1 year", "months", "years"),
    ],
)
def test_months_do_not_convert_to_days_or_years(
    actual, expected, actual_unit, expected_unit
):
    result, explanation = compare_numeric(
        actual, expected, "==", actual_unit, expected_unit,
        measurement_type="duration",
    )

    assert result == "unknown"
    assert "Unit mismatch" in explanation


def test_weeks_and_calendar_days_remain_comparable():
    result, _ = compare_numeric(
        "2 weeks", "14 days", "==", "weeks", "days",
        measurement_type="duration",
    )

    assert result == "pass"


def test_multiple_duration_expressions_are_ambiguous():
    value = "Response within 2 months and final resolution within 1 year."

    assert extract_duration_number(value) is None
    result, _ = compare_numeric(
        value, "6 months", "==", "months", "months",
        measurement_type="duration",
    )
    assert result == "unknown"


def test_ambiguous_duration_text_does_not_fall_back_to_one_unrelated_number():
    result, _ = compare_numeric(
        "Next business day or the next business day; ticket 7",
        "1 business day",
        "==",
        "business_days",
        "business_days",
        measurement_type="duration",
    )

    assert result == "unknown"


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
