import pytest

from app.services.normalization_service import normalize_vendor_field


@pytest.mark.parametrize(
    ("value", "unit", "expected_value", "expected_unit"),
    [
        ("100% of complaints will be resolved within 45 days.", "days", "45", "days"),
        ("Resolve 90% of 200 complaints within 45 days.", "days", "45", "days"),
        ("within 45 days", None, "45", "days"),
        ("Respond within 2 business days.", None, "2", "business_days"),
        ("Complete within 3 working days.", None, "3", "working_days"),
        ("Deliver within 30 calendar days.", None, "30", "days"),
        ("Complete within 2 weeks.", None, "14", "days"),
        ("Provide support for 6 months.", None, "180", "days"),
        ("Provide support for 1 year.", None, "365", "days"),
        ("Next-business-day response.", None, "1", "business_days"),
        ("Next-business-day response, final resolution within 5 days.", None, None, None),
        ("Response within 2 business days and resolution within 5 calendar days.", None, None, None),
        ("45", "days", "45", "days"),
    ],
)
def test_duration_normalization(value, unit, expected_value, expected_unit):
    result = normalize_vendor_field("duration", value, unit, "duration")

    if expected_value is None:
        assert result is None
        return

    assert result == {
        "normalized_value": expected_value,
        "unit": expected_unit,
        "measurement_type": "duration",
    }


@pytest.mark.parametrize(
    "value, unit",
    [
        ("100% completion", "days"),
        ("Price 500; quantity 20", "days"),
        ("within 45 days or 60 days", None),
        ("45", None),
        ("45", "GB"),
    ],
)
def test_duration_normalization_rejects_missing_or_ambiguous_duration(
    value, unit
):
    assert normalize_vendor_field("duration", value, unit, "duration") is None


def test_duration_normalization_keeps_business_and_working_days_distinct():
    business = normalize_vendor_field(
        "duration", "2 business days", None, "duration"
    )
    working = normalize_vendor_field(
        "duration", "2 working days", None, "duration"
    )

    assert business["unit"] == "business_days"
    assert working["unit"] == "working_days"


def test_duration_normalization_does_not_take_unrelated_first_number():
    result = normalize_vendor_field(
        "duration",
        "100% of complaints will be resolved within 45 days.",
        "days",
        "duration",
    )

    assert result["normalized_value"] == "45"


@pytest.mark.parametrize(
    ("field_name", "value", "unit", "measurement_type", "expected_value", "expected_unit"),
    [
        ("ram", "16", "GB", "capacity", "16", "GB"),
        ("storage", "1", "TB", "capacity", "1024", "GB"),
        ("display", "14", "inch", "dimensions", "355.6", "mm"),
        ("warranty_duration", "3", "years", "duration", "1095", "days"),
        ("delivery_period", "30", "calendar days", "duration", "30", "days"),
        ("acceptance_window", "5", "working days", "duration", "5", "working_days"),
        ("warranty_response_time", "2 business days at Pune", "days", "duration", "2", "business_days"),
        ("warranty_resolution_time", "3 business days", None, "duration", "3", "business_days"),
    ],
)
def test_existing_normalization_behaviour(
    field_name, value, unit, measurement_type, expected_value, expected_unit
):
    result = normalize_vendor_field(field_name, value, unit, measurement_type)

    assert result["normalized_value"] == expected_value
    assert result["unit"] == expected_unit
