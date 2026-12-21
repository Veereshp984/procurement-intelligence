
import pytest
from pydantic import ValidationError

from app.schemas.requirement_extraction import ExtractedRequirement


def build_requirement(**overrides):
    data = {
        "name": "Display",
        "description": "Minimum 14-inch Full HD display",
        "category": "Technical",
        "concept": "display",
        "value_type": "compound",
        "comparison_method": "compound",
        "operator": None,
        "expected_value": "14-inch Full HD",
        "expected_value_data": {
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
            "match": "all",
        },
        "unit": None,
        "is_mandatory": True,
        "weight": 1.0,
        "evidence_required": True,
        "evidence_text": "Minimum 14-inch Full HD display",
        "page_number": 2,
    }

    data.update(overrides)
    return data


def test_valid_compound_requirement():
    requirement = ExtractedRequirement.model_validate(
        build_requirement()
    )

    assert requirement.expected_value_data["match"] == "all"
    assert len(requirement.expected_value_data["components"]) == 2


def test_compound_requirement_without_data():
    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=None)
        )


def test_compound_requirement_with_empty_components():
    invalid_data = {
        "components": [],
        "match": "all",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )


def test_compound_requirement_with_invalid_match():
    invalid_data = {
        "components": [
            {
                "name": "display_size",
                "type": "numeric",
                "value": 14,
                "unit": "inch",
                "operator": ">=",
            }
        ],
        "match": "sometimes",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )
        
        
        

def test_numeric_component_rejects_text_value():
    invalid_data = {
        "components": [
            {
                "name": "display_size",
                "type": "numeric",
                "value": "fourteen",
                "unit": "inch",
                "operator": ">=",
            }
        ],
        "match": "all",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )


def test_component_rejects_unsupported_operator():
    invalid_data = {
        "components": [
            {
                "name": "resolution",
                "type": "text",
                "value": "Full HD",
                "unit": None,
                "operator": "approximately",
            }
        ],
        "match": "all",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )




def test_numeric_component_rejects_contains_operator():
    invalid_data = {
        "components": [
            {
                "name": "display_size",
                "type": "numeric",
                "value": 14,
                "unit": "inch",
                "operator": "contains",
            }
        ],
        "match": "all",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )


def test_text_component_rejects_numeric_operator():
    invalid_data = {
        "components": [
            {
                "name": "resolution",
                "type": "text",
                "value": "Full HD",
                "unit": None,
                "operator": ">=",
            }
        ],
        "match": "all",
    }

    with pytest.raises(ValidationError):
        ExtractedRequirement.model_validate(
            build_requirement(expected_value_data=invalid_data)
        )
