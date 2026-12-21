
from types import SimpleNamespace

from app.services.evaluation_service import (
    find_extracted_candidates,
)


def make_requirement():
    return SimpleNamespace(
        name="Warranty Coverage",
        concept="warranty_coverage",
    )


def make_field(field_id, name, measurement_type="specification"):
    return SimpleNamespace(
        id=field_id,
        field_name=name,
        measurement_type=measurement_type,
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

    assert candidate_roles == {
        "warranty_coverage": "primary",
        "warranty_parts_coverage": "supporting",
        "warranty_labour_coverage": "supporting",
    }


def test_unrelated_warranty_fields_are_excluded():
    requirement = make_requirement()

    fields = [
        make_field(1, "warranty_coverage"),
        make_field(2, "warranty_duration", "duration"),
        make_field(3, "warranty_response_time", "duration"),
        make_field(4, "warranty_resolution_time", "duration"),
        make_field(5, "printer_speed", "rate"),
    ]

    candidates = find_extracted_candidates(
        requirement, fields
    )

    candidate_names = {
        candidate["field"].field_name
        for candidate in candidates
    }

    assert candidate_names == {"warranty_coverage"}
