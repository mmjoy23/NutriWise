"""Pytest tests for NutriWise data loading and validation foundation.

All CSV fixtures and inline rows use synthetic test-only placeholder data.
"""

from pathlib import Path

import pandas as pd
import pytest

from nutriwise.data import (
    DataValidationError,
    load_food_composition,
    load_market_prices,
    load_nutrient_requirements,
    require_edible_portion,
    validate_food_composition,
    validate_market_prices,
    validate_nutrient_requirements,
    validate_unit_compatibility,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_load_valid_synthetic_fixtures() -> None:
    """All three synthetic test-only CSV fixtures load and validate cleanly."""
    food_df = load_food_composition(FIXTURES_DIR / "synthetic_food_composition.csv")
    price_df = load_market_prices(FIXTURES_DIR / "synthetic_market_prices.csv")
    req_df = load_nutrient_requirements(FIXTURES_DIR / "synthetic_nutrient_requirements.csv")

    assert len(food_df) == 3
    assert len(price_df) == 3
    assert len(req_df) == 2

    # Missing nutrient & edible portion values must stay NaN (never replaced with 0)
    assert pd.isna(food_df.loc[0, "nutrient_b_mg"])
    assert pd.isna(food_df.loc[2, "edible_portion"])
    assert pd.isna(req_df.loc[1, "max_daily"])

    # Custom/non-standard unit ("bundle") and compatible mass units pass
    validate_unit_compatibility(food_df, price_df)


def test_raw_and_cooked_states_are_distinguishable() -> None:
    """Same food_id with different states (raw vs cooked) is allowed."""
    df = pd.DataFrame(
        [
            {"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g", "n_g": 1.0},
            {"food_id": "TEST_1", "food_name": "Test Item", "state": "cooked", "basis_unit": "100g", "n_g": 2.0},
        ]
    )
    validated = validate_food_composition(df)
    assert set(validated["state"]) == {"raw", "cooked"}


def test_missing_required_columns_raises() -> None:
    """Missing required columns raise DataValidationError."""
    df = pd.DataFrame([{"food_id": "TEST_1", "food_name": "Test Item"}])
    with pytest.raises(DataValidationError, match="Missing required columns"):
        validate_food_composition(df)


def test_duplicate_identifiers_raises() -> None:
    """Duplicate (food_id, state) rows raise DataValidationError."""
    df = pd.DataFrame(
        [
            {"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g"},
            {"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g"},
        ]
    )
    with pytest.raises(DataValidationError, match="Duplicate identifier"):
        validate_food_composition(df)


def test_invalid_numeric_values_raises() -> None:
    """Non-numeric or negative values where disallowed raise DataValidationError."""
    bad_food = pd.DataFrame(
        [{"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g", "n_g": "abc"}]
    )
    with pytest.raises(DataValidationError, match="non-numeric"):
        validate_food_composition(bad_food)

    bad_price = pd.DataFrame(
        [{"food_id": "TEST_1", "state": "raw", "price_bdt": -10.0, "unit": "kg", "unit_quantity": 1.0}]
    )
    with pytest.raises(DataValidationError, match="must be >= 0"):
        validate_market_prices(bad_price)

    bad_req = pd.DataFrame(
        [{"nutrient": "n_g", "unit": "g", "min_daily": 20.0, "max_daily": 10.0}]
    )
    with pytest.raises(DataValidationError, match="max_daily"):
        validate_nutrient_requirements(bad_req)


def test_invalid_food_state_raises() -> None:
    """Unrecognized food state raises DataValidationError."""
    df = pd.DataFrame(
        [{"food_id": "TEST_1", "food_name": "Test Item", "state": "frozen", "basis_unit": "100g"}]
    )
    with pytest.raises(DataValidationError, match="invalid food state"):
        validate_food_composition(df)


def test_incompatible_units_raises() -> None:
    """Mixing incompatible unit families (mass vs volume) raises DataValidationError."""
    food_df = pd.DataFrame(
        [{"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "TEST_1", "state": "raw", "price_bdt": 50.0, "unit": "litre", "unit_quantity": 1.0}]
    )
    with pytest.raises(DataValidationError, match="Incompatible units"):
        validate_unit_compatibility(food_df, price_df)


def test_nutrient_requirement_both_bounds_missing_raises() -> None:
    """Requirement rows cannot leave both min_daily and max_daily missing."""
    df = pd.DataFrame(
        [{"nutrient": "n_g", "unit": "g", "min_daily": None, "max_daily": None}]
    )
    with pytest.raises(DataValidationError, match="At least one of 'min_daily' or 'max_daily'"):
        validate_nutrient_requirements(df)


def test_custom_unit_paired_with_known_unit_returns_warning() -> None:
    """Custom/unknown units paired with known physical units expose uncertainty clearly."""
    food_df = pd.DataFrame(
        [{"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "TEST_1", "state": "raw", "price_bdt": 50.0, "unit": "bundle", "unit_quantity": 1.0}]
    )
    warnings = validate_unit_compatibility(food_df, price_df)
    assert len(warnings) == 1
    assert "Uncertain unit compatibility" in warnings[0]
    assert "custom/unknown" in warnings[0]


def test_nutrient_basis_distinguishes_edible_vs_as_purchased() -> None:
    """Explicit nutrient_basis accepts valid values and rejects invalid ones."""
    valid_df = pd.DataFrame(
        [
            {
                "food_id": "TEST_1",
                "food_name": "Test Item",
                "state": "raw",
                "basis_unit": "100g",
                "nutrient_basis": "per_100g_edible_portion",
            },
            {
                "food_id": "TEST_2",
                "food_name": "Test Item 2",
                "state": "raw",
                "basis_unit": "100g",
                "nutrient_basis": "per_100g_as_purchased",
            },
        ]
    )
    validate_food_composition(valid_df)

    invalid_df = pd.DataFrame(
        [
            {
                "food_id": "TEST_1",
                "food_name": "Test Item",
                "state": "raw",
                "basis_unit": "100g",
                "nutrient_basis": "unknown_basis",
            }
        ]
    )
    with pytest.raises(DataValidationError, match="invalid 'nutrient_basis'"):
        validate_food_composition(invalid_df)


def test_unit_matching_normalizes_food_id_and_state() -> None:
    """Identity and state matching ignores leading/trailing spaces and state casing."""
    food_df = pd.DataFrame(
        [{"food_id": " TEST_1 ", "food_name": "Test Item", "state": "RAW", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "TEST_1", "state": " raw ", "price_bdt": 50.0, "unit": "litre", "unit_quantity": 1.0}]
    )
    with pytest.raises(DataValidationError, match="Incompatible units"):
        validate_unit_compatibility(food_df, price_df)


def test_require_edible_portion_blocks_missing_values() -> None:
    """Missing edible_portion values cannot silently pass into conversion steps."""
    df = pd.DataFrame(
        [
            {
                "food_id": "TEST_1",
                "food_name": "Test Item",
                "state": "raw",
                "basis_unit": "100g",
                "edible_portion": None,
            }
        ]
    )
    validated = validate_food_composition(df)
    assert pd.isna(validated.loc[0, "edible_portion"])
    with pytest.raises(DataValidationError, match="missing 'edible_portion'"):
        require_edible_portion(validated)
