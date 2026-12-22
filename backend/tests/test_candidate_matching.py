
import pytest
from types import SimpleNamespace

from app.services.evaluation_service import (
    find_extracted_candidates,
    select_primary_candidate,
    evaluate_requirement,
    candidate_value,
    normalize_candidate_value,
)


def make_requirement():
    return SimpleNamespace(
        name="Warranty Coverage",
        concept="warranty_coverage",
    )


def make_field(
    field_id,
    name,
    measurement_type="specification",
    value="comprehensive onsite",
    confidence_score=0.9,
    verification_status="pending",
    normalized_value=None,
    normalized_unit=None,
    unit=None,
):
    return SimpleNamespace(
        id=field_id,
        field_name=name,
        measurement_type=measurement_type,
        extracted_value=value,
        normalized_value=normalized_value,
        normalized_unit=normalized_unit,
        unit=unit,
        confidence_score=confidence_score,
        evidence_text=f"{name}: {value}",
        verification_status=verification_status,
    )


def test_exact_match_is_primary_candidate():
    requirement = make_requirement()

    fields = [
        make_field(1, "warranty_coverage"),
    ]

    candidates = find_extracted_candidates(
        requirement, fields
    )

    assert len(candidates) == 1
    assert candidates[0]["field"].field_name == "warranty_coverage"
    assert candidates[0]["match_role"] == "primary"
    assert candidates[0]["score"] == 1.0


def test_related_coverage_fields_are_supporting_candidates():
    requirement = make_requirement()

    fields = [
        make_field(1, "warranty_coverage"),
        make_field(2, "warranty_parts_coverage"),
        make_field(3, "warranty_labour_coverage"),
    ]

    candidates = find_extracted_candidates(
        requirement, fields
    )

    candidate_roles = {
        candidate["field"].field_name: candidate["match_role"]
        for candidate in candidates
    }
    candidate_scores = {
        candidate["field"].field_name: candidate["score"]
        for candidate in candidates
    }

    assert candidate_roles == {
        "warranty_coverage": "primary",
        "warranty_parts_coverage": "supporting",
        "warranty_labour_coverage": "supporting",
    }
    assert candidate_scores["warranty_parts_coverage"] == 0.50
    assert candidate_scores["warranty_labour_coverage"] == 0.50

    candidate_types = {
        candidate["field"].field_name: candidate["match_type"]
        for candidate in candidates
    }
    assert candidate_types["warranty_parts_coverage"] == "qualified_support"
    assert candidate_types["warranty_labour_coverage"] == "qualified_support"


def test_unrelated_warranty_fields_are_excluded():
    requirement = make_requirement()

    fields = [
        make_field(1, "warranty_coverage"),
        make_field(2, "warranty_duration", "duration"),
        make_field(3, "warranty_response_time", "duration"),
        make_field(4, "warranty_resolution_time", "duration"),
        make_field(5, "printer_speed", "rate"),
        make_field(6, "warranty_claim_process"),
        make_field(7, "warranty_payment_terms"),
    ]

    candidates = find_extracted_candidates(
        requirement, fields
    )

    candidate_names = {
        candidate["field"].field_name
        for candidate in candidates
    }

    assert candidate_names == {"warranty_coverage"}


def test_single_valid_candidate_is_selected():
    candidates = find_extracted_candidates(
        make_requirement(),
        [make_field(1, "warranty_coverage")],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected.field_name == "warranty_coverage"
    assert issue is None


def test_direct_identity_beats_a_related_alias_candidate():
    fields = [
        make_field(1, "warranty_period", value="5 years"),
        make_field(2, "warranty_coverage", value="comprehensive onsite"),
    ]

    candidates = find_extracted_candidates(make_requirement(), fields)
    selected, issue = select_primary_candidate(candidates)

    assert selected.field_name == "warranty_coverage"
    assert issue is None


def test_equally_relevant_conflicting_candidates_are_ambiguous():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    fields = [
        make_field(1, "warranty_period", value="3 years"),
        make_field(2, "warranty", value="5 years"),
    ]

    candidates = find_extracted_candidates(requirement, fields)
    selected, issue = select_primary_candidate(candidates)

    assert selected is None
    assert "conflicting values" in issue


def test_equally_relevant_candidates_with_same_value_are_deterministic():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    fields = [
        make_field(2, "warranty", value="3 years"),
        make_field(1, "warranty_period", value="3 years"),
    ]

    candidates = find_extracted_candidates(requirement, fields)
    selected, issue = select_primary_candidate(candidates)
    reversed_candidates = find_extracted_candidates(
        requirement, list(reversed(fields))
    )
    reversed_selected, reversed_issue = select_primary_candidate(
        reversed_candidates
    )

    assert selected.field_name == "warranty"
    assert reversed_selected.field_name == "warranty"
    assert issue is None
    assert reversed_issue is None


@pytest.mark.parametrize(
    "confidence, selected",
    [
        (0.59, False),
        (0.60, True),
        (0.79, True),
        (0.80, True),
        (None, True),
    ],
)
def test_confidence_selection_policy(confidence, selected):
    candidates = find_extracted_candidates(
        make_requirement(),
        [make_field(1, "warranty_coverage", confidence_score=confidence)],
    )

    chosen, _ = select_primary_candidate(candidates)

    assert (chosen is not None) is selected


def test_conflicting_medium_confidence_candidates_are_ambiguous():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    candidates = find_extracted_candidates(
        requirement,
        [
            make_field(1, "warranty_period", "specification", "3 years", 0.65),
            make_field(2, "warranty", "specification", "5 years", 0.70),
        ],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected is None
    assert "conflicting values" in issue


def test_equivalent_numeric_representations_are_not_conflicting():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    candidates = find_extracted_candidates(
        requirement,
        [
            make_field(1, "warranty_period", value=16),
            make_field(2, "warranty", value="16.00"),
        ],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected is not None
    assert issue is None


@pytest.mark.parametrize(
    "normalized_value, extracted_value, expected_value",
    [
        ("16.0", "17", "16.0"),
        (None, "16", "16"),
        ("", "16", "16"),
        ("bad normalized", "16", "16"),
        ("NaN", "16", "16"),
        (float("inf"), "16", "16"),
    ],
)
def test_candidate_value_validates_normalized_numeric_value(
    normalized_value, extracted_value, expected_value
):
    field = make_field(
        1,
        "ram",
        measurement_type="capacity",
        value=extracted_value,
        normalized_value=normalized_value,
    )

    assert candidate_value(field) == expected_value


def test_valid_normalized_value_is_preferred_over_extracted_value():
    field = make_field(
        1,
        "ram",
        measurement_type="capacity",
        value="17",
        normalized_value="16.00",
    )

    assert candidate_value(field) == "16.00"


def test_both_invalid_numeric_values_fall_back_without_numeric_coercion():
    field = make_field(
        1,
        "ram",
        measurement_type="capacity",
        value=float("inf"),
        normalized_value="not numeric",
    )

    fallback = candidate_value(field)
    signature = normalize_candidate_value(fallback)

    assert fallback == float("inf")
    assert signature[0] == "text"


def test_genuinely_different_numeric_values_are_conflicting():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    candidates = find_extracted_candidates(
        requirement,
        [
            make_field(1, "warranty_period", value="16"),
            make_field(2, "warranty", value="17"),
        ],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected is None
    assert "conflicting values" in issue


@pytest.mark.parametrize(
    "second_field_kwargs",
    [
        {"unit": "mm"},
        {"measurement_type": "capacity"},
    ],
)
def test_units_and_measurement_types_remain_part_of_conflict_signature(
    second_field_kwargs,
):
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
        value_type="numeric",
    )
    first = make_field(1, "warranty_period", value="16", unit="cm")
    second_kwargs = {
        "measurement_type": "specification",
        "value": "16",
        "unit": "cm",
    }
    second_kwargs.update(second_field_kwargs)
    second = make_field(
        2,
        "warranty",
        **second_kwargs,
    )
    candidates = find_extracted_candidates(requirement, [first, second])

    selected, issue = select_primary_candidate(candidates)

    assert selected is None
    assert "conflicting values" in issue


def test_missing_candidate_values_have_consistent_signatures():
    requirement = SimpleNamespace(
        name="Warranty Term",
        concept="warranty_duration",
    )
    candidates = find_extracted_candidates(
        requirement,
        [
            make_field(1, "warranty_period", value=None),
            make_field(2, "warranty", value=""),
        ],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected is not None
    assert issue is None


def test_low_confidence_candidate_is_not_selected():
    candidates = find_extracted_candidates(
        make_requirement(),
        [make_field(1, "warranty_coverage", confidence_score=0.4)],
    )

    selected, issue = select_primary_candidate(candidates)

    assert selected is None
    assert "low extraction confidence" in issue


def test_evaluator_returns_unknown_for_conflicting_primary_candidates():
    requirement = SimpleNamespace(
        id=10,
        name="Warranty Term",
        concept="warranty_duration",
        expected_value="3 years",
        expected_value_data=None,
        unit=None,
        value_type="text",
        comparison_method="exact_text",
        operator="=",
        evidence_required=False,
    )
    fields = [
        make_field(1, "warranty_period", value="3 years"),
        make_field(2, "warranty", value="5 years"),
    ]

    outcome = evaluate_requirement(requirement, fields)

    assert outcome["result"] == "unknown"
    assert "conflicting values" in outcome["explanation"]


def test_rejected_candidate_and_missing_candidate_are_unknown():
    requirement = make_requirement()
    rejected = make_field(
        1,
        "warranty_coverage",
        verification_status="rejected",
    )

    rejected_outcome = evaluate_requirement(requirement, [rejected])
    missing_outcome = evaluate_requirement(requirement, [])

    assert rejected_outcome["result"] == "unknown"
    assert missing_outcome["result"] == "unknown"
