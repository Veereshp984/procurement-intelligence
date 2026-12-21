from app.services.normalization_service import normalize_vendor_field

test_cases = [
    ("ram", "16", "GB", "capacity"),
    ("ram", "32", "GB", "capacity"),
    ("storage", "1", "TB", "capacity"),
    ("storage", "512", "GB", "capacity"),
    ("display", "14", "inch", "dimensions"),
    ("display", "35.56", "cm", "dimensions"),
    ("warranty_duration", "3", "years", "duration"),
    ("delivery_period", "30", "calendar days", "duration"),
    ("acceptance_window", "5", "working days", "duration"),
    ("warranty_response_time", "2 business days at Pune", "days", "duration"),
    ("warranty_resolution_time", "3 business days", None, "duration"),
    ("warranty_response_time", "Next-business-day onsite response", None, "duration"),
]

for field_name, value, unit, measurement_type in test_cases:
    result = normalize_vendor_field(
        field_name,
        value,
        unit,
        measurement_type,
    )

    print(f"\nField: {field_name}")
    print(f"Input: {value} {unit}")
    print(f"Measurement type: {measurement_type}")
    print(f"Result: {result}")