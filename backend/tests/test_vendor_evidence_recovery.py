import pytest

from app.ai.extraction.vendor_data_extractor import recover_field_evidence


def test_t2_only_evidence_is_recovered_from_ram_comparison_row():
    document = """T2
Field | Buyer Requirement | Vendor Offer
RAM | 32 GB minimum | 16 GB DDR5
"""

    recovered = recover_field_evidence(
        document, "ram", "16 GB DDR5", "T2", page_number=2
    )

    assert recovered is not None
    assert "Field | Buyer Requirement | Vendor Offer" in recovered
    assert "RAM | 32 GB minimum | 16 GB DDR5" in recovered
    assert recovered.strip() != "T2"


@pytest.mark.parametrize(
    "field_name, buyer_value, offered_value",
    [
        ("storage", "1 TB", "512 GB SSD"),
        ("display", "15.6 inch", "14 inch FHD"),
        ("processor", "Intel Core i5", "Intel Core i7-1365U"),
    ],
)
def test_table_rows_recover_storage_display_and_processor(
    field_name, buyer_value, offered_value
):
    document = (
        "Field | Buyer Requirement | Vendor Offer\n"
        f"{field_name} | {buyer_value} | {offered_value}"
    )

    recovered = recover_field_evidence(
        document, field_name, offered_value, "T2"
    )

    assert recovered is not None
    assert field_name in recovered.casefold()
    assert buyer_value in recovered
    assert offered_value in recovered


def test_sufficient_existing_evidence_is_preserved():
    evidence = "RAM: buyer requested 32 GB; vendor offered 16 GB DDR5."

    assert recover_field_evidence(
        "irrelevant source", "ram", "16 GB DDR5", evidence
    ) == evidence


@pytest.mark.parametrize("ellipsis", ["...", "…"])
def test_abbreviated_existing_evidence_is_rejected(ellipsis):
    abbreviated = f"T2 RAM {ellipsis} Offered Specification: 32 GB DDR5"

    assert recover_field_evidence(
        "No matching source row.", "ram", "32 GB DDR5", abbreviated
    ) is None


def test_abbreviated_ram_evidence_recovers_complete_source_row():
    document = """T2
RAM
Buyer Requirement: Minimum 32 GB DDR5
Offered Specification: 32 GB DDR5
T3
Storage
Buyer Requirement: 1 TB
Offered Specification: 512 GB SSD
"""

    recovered = recover_field_evidence(
        document,
        "ram",
        "32 GB DDR5",
        "T2 RAM ... Offered Specification: 32 GB DDR5",
    )

    assert recovered is not None
    assert "T2" in recovered
    assert "RAM" in recovered
    assert "Buyer Requirement: Minimum 32 GB DDR5" in recovered
    assert "Offered Specification: 32 GB DDR5" in recovered
    assert "T3" not in recovered
    assert "Storage" not in recovered


def test_standalone_table_identifier_is_not_returned_as_evidence():
    assert recover_field_evidence("T2", "ram", "16 GB", "T2") is None


def test_missing_source_value_returns_no_evidence():
    assert recover_field_evidence("RAM | 32 GB | 16 GB", "ram", None, "T2") is None


def test_ambiguous_matching_source_values_return_no_evidence():
    document = """RAM vendor offer: 16 GB
RAM alternate offer: 16 GB
"""

    assert recover_field_evidence(
        document, "ram", "16 GB", "T2"
    ) is None


def test_buyer_requirement_is_not_used_when_vendor_offer_differs():
    document = (
        "Field | Buyer Requirement | Vendor Offer\n"
        "RAM | 16 GB | 8 GB"
    )

    assert recover_field_evidence(
        document, "ram", "16 GB", None
    ) is None


def test_multiline_table_row_recovers_vendor_offer_with_context():
    document = """T2
RAM
Buyer requirement: 32 GB
Vendor offer: 16 GB DDR5
Storage
Buyer requirement: 1 TB
Vendor offer: 512 GB SSD
"""

    recovered = recover_field_evidence(
        document, "ram", "16 GB DDR5", "T2"
    )

    assert recovered is not None
    assert "RAM" in recovered
    assert "Buyer requirement: 32 GB" in recovered
    assert "Vendor offer: 16 GB DDR5" in recovered
    assert "Storage" not in recovered


def test_multiline_ram_evidence_stops_before_next_table_and_field_row():
    document = """T2
RAM
Minimum 32 GB DDR5
32 GB DDR5
T3
Storage
1 TB
512 GB SSD
"""

    recovered = recover_field_evidence(
        document, "ram", "32 GB DDR5", "T2"
    )

    assert recovered is not None
    assert recovered.startswith("T2\nRAM\n")
    assert "Minimum 32 GB DDR5" in recovered
    assert "32 GB DDR5" in recovered
    assert "T3" not in recovered
    assert "Storage" not in recovered


def test_storage_multiline_evidence_still_recovers_without_following_row():
    document = """T3
Storage
Minimum 1 TB
512 GB SSD
T4
Display
"""

    recovered = recover_field_evidence(
        document, "storage", "512 GB SSD", "T3"
    )

    assert recovered is not None
    assert recovered.startswith("T3\nStorage\n")
    assert "Minimum 1 TB" in recovered
    assert "512 GB SSD" in recovered
    assert "T4" not in recovered
    assert "Display" not in recovered


def test_evidence_is_not_fabricated_when_source_cannot_be_recovered():
    assert recover_field_evidence(
        "Storage | 1 TB", "ram", "16 GB", "T2"
    ) is None
