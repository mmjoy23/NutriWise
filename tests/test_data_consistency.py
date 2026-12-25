"""Pytest tests for NutriWise cross-dataset integration and consistency checks.

All DataFrames and CSV fixtures use synthetic test-only placeholder data.
"""

from pathlib import Path

import pandas as pd
import pytest

from nutriwise.data import (
    DataValidationError,
    check_dataset_consistency,
    load_food_composition,
    load_market_prices,
    validate_dataset_consistency,
    validate_unit_compatibility,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_synthetic_fixtures_are_consistent() -> None:
    """Existing synthetic food composition and market price fixtures match cleanly."""
    food_df = load_food_composition(FIXTURES_DIR / "synthetic_food_composition.csv")
    price_df = load_market_prices(FIXTURES_DIR / "synthetic_market_prices.csv")

    report = validate_dataset_consistency(food_df, price_df)

    assert report.is_consistent is True
    assert report.has_warnings is False
    assert report.matched_records == (
        ("TEST_FOOD_1", "cooked"),
        ("TEST_FOOD_1", "raw"),
        ("TEST_FOOD_2", "raw"),
    )
    assert report.unmatched_food_records == ()
    assert report.unmatched_price_records == ()
    assert report.missing_food_ids_in_prices == ()
    assert report.missing_food_ids_in_composition == ()
    assert report.state_mismatches == ()
    assert report.unit_errors == ()
    assert report.unit_warnings == ()
    assert report.key_issues == ()
    assert "Consistency check status: CONSISTENT" in report.format_summary()


def test_matching_normalizes_food_id_and_state_and_preserves_leading_zeros() -> None:
    """Food ID whitespace and state casing normalize while leading zeros stay intact."""
    food_df = pd.DataFrame(
        [{"food_id": " 001 ", "food_name": "Item 1", "state": "RAW", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "001", "state": " raw ", "price_bdt": 50.0, "unit": "kg", "unit_quantity": 1.0}]
    )

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is True
    assert report.matched_records == (("001", "raw"),)


def test_detects_missing_food_ids_and_unmatched_records() -> None:
    """Food IDs present in only one dataset are reported as missing and unmatched."""
    food_df = pd.DataFrame(
        [
            {"food_id": "F1", "food_name": "Item 1", "state": "raw", "basis_unit": "100g"},
            {"food_id": "F2", "food_name": "Item 2", "state": "raw", "basis_unit": "100g"},
        ]
    )
    price_df = pd.DataFrame(
        [
            {"food_id": "F1", "state": "raw", "price_bdt": 40.0, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": "F3", "state": "cooked", "price_bdt": 60.0, "unit": "g", "unit_quantity": 500.0},
        ]
    )

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is False
    assert report.matched_records == (("F1", "raw"),)
    assert report.unmatched_food_records == (("F2", "raw"),)
    assert report.unmatched_price_records == (("F3", "cooked"),)
    assert report.missing_food_ids_in_prices == ("F2",)
    assert report.missing_food_ids_in_composition == ("F3",)
    assert report.state_mismatches == ()

    with pytest.raises(DataValidationError) as exc:
        validate_dataset_consistency(food_df, price_df)
    msg = "\n".join(exc.value.errors)
    assert "Food ID(s) missing from market_prices: F2" in msg
    assert "Food ID(s) missing from food_composition: F3" in msg
    assert "Unmatched food_composition record(s): ('F2', 'raw')" in msg
    assert "Unmatched market_prices record(s): ('F3', 'cooked')" in msg


def test_detects_disjoint_and_partial_state_mismatches() -> None:
    """Shared food_ids with different raw/cooked states report state mismatches, not missing IDs."""
    food_df = pd.DataFrame(
        [
            {"food_id": "F1", "food_name": "Item 1", "state": "raw", "basis_unit": "100g"},
            {"food_id": "F2", "food_name": "Item 2", "state": "raw", "basis_unit": "100g"},
            {"food_id": "F2", "food_name": "Item 2", "state": "cooked", "basis_unit": "100g"},
        ]
    )
    price_df = pd.DataFrame(
        [
            {"food_id": "F1", "state": "cooked", "price_bdt": 50.0, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": "F2", "state": "raw", "price_bdt": 30.0, "unit": "kg", "unit_quantity": 1.0},
        ]
    )

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is False
    assert report.matched_records == (("F2", "raw"),)
    assert report.unmatched_food_records == (("F1", "raw"), ("F2", "cooked"))
    assert report.unmatched_price_records == (("F1", "cooked"),)
    assert report.missing_food_ids_in_prices == ()
    assert report.missing_food_ids_in_composition == ()
    assert report.state_mismatches == (
        {
            "food_id": "F1",
            "composition_states": ("raw",),
            "price_states": ("cooked",),
            "only_in_composition": ("raw",),
            "only_in_prices": ("cooked",),
        },
        {
            "food_id": "F2",
            "composition_states": ("cooked", "raw"),
            "price_states": ("raw",),
            "only_in_composition": ("cooked",),
            "only_in_prices": (),
        },
    )

    summary = report.format_summary()
    assert "Consistency check status: INCONSISTENT" in summary
    assert "State mismatch for food_id 'F1'" in summary
    assert "State mismatch for food_id 'F2'" in summary


def test_reports_unit_errors_warnings_and_missing_units_together() -> None:
    """Unit errors and uncertain custom-unit warnings are both preserved in one report."""
    food_df = pd.DataFrame(
        [
            {"food_id": "F1", "food_name": "Item 1", "state": "raw", "basis_unit": "100g"},
            {"food_id": "F2", "food_name": "Item 2", "state": "raw", "basis_unit": "bundle"},
            {"food_id": "F3", "food_name": "Item 3", "state": "raw", "basis_unit": None},
        ]
    )
    price_df = pd.DataFrame(
        [
            {"food_id": "F1", "state": "raw", "price_bdt": 50.0, "unit": "litre", "unit_quantity": 1.0},
            {"food_id": "F2", "state": "raw", "price_bdt": 20.0, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": "F3", "state": "raw", "price_bdt": 10.0, "unit": " ", "unit_quantity": 1.0},
        ]
    )

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is False
    assert report.has_warnings is True
    assert len(report.unit_errors) == 2
    assert any("Incompatible units for ('F1', 'raw')" in err for err in report.unit_errors)
    assert any("Missing unit for ('F3', 'raw')" in err for err in report.unit_errors)
    assert len(report.unit_warnings) == 1
    assert "Uncertain unit compatibility for ('F2', 'raw')" in report.unit_warnings[0]

    summary = report.format_summary()
    assert "ERROR: Incompatible units for ('F1', 'raw')" in summary
    assert "ERROR: Missing unit for ('F3', 'raw')" in summary
    assert "WARNING: Uncertain unit compatibility for ('F2', 'raw')" in summary


def test_custom_unit_warning_alone_remains_consistent_with_warnings() -> None:
    """Uncertain custom unit pairings expose warnings without marking datasets inconsistent."""
    food_df = pd.DataFrame(
        [{"food_id": "F1", "food_name": "Item 1", "state": "raw", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "F1", "state": "raw", "price_bdt": 25.0, "unit": "bundle", "unit_quantity": 1.0}]
    )

    report = validate_dataset_consistency(food_df, price_df)

    assert report.is_consistent is True
    assert report.has_warnings is True
    assert len(report.unit_warnings) == 1


def test_reports_invalid_keys_states_and_duplicates_from_unvalidated_inputs() -> None:
    """Missing food_ids, invalid states, and duplicate normalized keys surface in key_issues."""
    food_df = pd.DataFrame(
        [
            {"food_id": None, "food_name": "Missing", "state": "raw", "basis_unit": "100g"},
            {"food_id": "F1", "food_name": "Frozen", "state": "frozen", "basis_unit": "100g"},
        ]
    )
    price_df = pd.DataFrame(
        [
            {"food_id": "F1", "state": "raw", "price_bdt": 40.0, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": " F1 ", "state": "RAW", "price_bdt": 45.0, "unit": "kg", "unit_quantity": 1.0},
        ]
    )

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is False
    issues = "\n".join(report.key_issues)
    assert "missing or blank 'food_id'" in issues
    assert "invalid food state 'frozen'" in issues
    assert "Duplicate identifier" in issues


def test_missing_or_duplicate_join_columns_raise_validation_error() -> None:
    """Missing or duplicate join columns raise DataValidationError cleanly."""
    bad_food = pd.DataFrame([{"food_id": "F1", "state": "raw"}])
    valid_price = pd.DataFrame(
        [{"food_id": "F1", "state": "raw", "price_bdt": 10.0, "unit": "kg", "unit_quantity": 1.0}]
    )

    with pytest.raises(DataValidationError, match="Missing required columns: basis_unit"):
        check_dataset_consistency(bad_food, valid_price)
    with pytest.raises(DataValidationError, match="Missing required columns: basis_unit"):
        validate_unit_compatibility(bad_food, valid_price)

    dup_price = pd.DataFrame(
        [["F1", "raw", "kg", "kg"]],
        columns=["food_id", "state", "unit", "unit"],
    )
    valid_food = pd.DataFrame([{"food_id": "F1", "state": "raw", "basis_unit": "100g"}])
    with pytest.raises(DataValidationError, match="Duplicate column name"):
        check_dataset_consistency(valid_food, dup_price)


def test_empty_valid_tables_return_consistent_empty_report() -> None:
    """Empty tables with required join columns produce an empty consistent report."""
    food_df = pd.DataFrame(columns=["food_id", "food_name", "state", "basis_unit"])
    price_df = pd.DataFrame(columns=["food_id", "state", "price_bdt", "unit", "unit_quantity"])

    report = check_dataset_consistency(food_df, price_df)

    assert report.is_consistent is True
    assert report.has_warnings is False
    assert report.matched_records == ()
    assert report.unmatched_food_records == ()
    assert report.unmatched_price_records == ()
