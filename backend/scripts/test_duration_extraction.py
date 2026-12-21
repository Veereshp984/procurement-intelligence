
from app.services.evaluation_service import compare_numeric

tests = [
    {
        "name": "Payment deadline with percentage",
        "actual": "100% within 45 days of complete delivery and acceptance",
        "expected": 45,
        "actual_unit": "days",
        "expected_unit": "days",
        "operator": "<=",
        "measurement_type": "duration",
    },
    {
        "name": "Two business days",
        "actual": "2 business days at Pune",
        "expected": 1,
        "actual_unit": "working_days",
        "expected_unit": "working_days",
        "operator": "<=",
        "measurement_type": "duration",
    },
    {
        "name": "Next business day",
        "actual": "Next-business-day onsite response",
        "expected": 1,
        "actual_unit": "working_days",
        "expected_unit": "working_days",
        "operator": "<=",
        "measurement_type": "duration",
    },
    {
        "name": "30 calendar days",
        "actual": "30 calendar days from PO",
        "expected": 30,
        "actual_unit": "days",
        "expected_unit": "days",
        "operator": "<=",
        "measurement_type": "duration",
    },
]

for test in tests:
    result, explanation = compare_numeric(
        actual=test["actual"],
        expected=test["expected"],
        operator=test["operator"],
        actual_unit=test["actual_unit"],
        expected_unit=test["expected_unit"],
        measurement_type=test["measurement_type"],
    )

    print(f"\n{test['name']}: {result.upper()}")
    print(explanation)
