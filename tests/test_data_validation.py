"""Pytest tests for NutriWise data loading and validation foundation.

All CSV fixtures and inline rows use synthetic test-only placeholder data.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nutriwise.data import (
    CsvSchema,
    DataValidationError,
    load_csv,
    load_food_composition,
    load_market_prices,
    load_nutrient_requirements,
    require_edible_portion,
    validate_food_composition,
    validate_market_prices,
    validate_nutrient_requirements,
    validate_unit_compatibility,
)
from nutriwise.data.validators import validate_schema_numeric_columns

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


def test_blank_and_missing_required_string_identifiers_raise() -> None:
    """Blank or missing required string columns fail without spurious duplicate errors."""
    food_df = pd.DataFrame(
        [
            {"food_id": None, "food_name": "Test 1", "state": "raw", "basis_unit": "100g"},
            {"food_id": "   ", "food_name": "", "state": "raw", "basis_unit": " "},
        ]
    )
    with pytest.raises(DataValidationError) as food_exc:
        validate_food_composition(food_df)
    food_errors = "\n".join(food_exc.value.errors)
    assert "missing or blank 'food_id'" in food_errors
    assert "missing or blank 'food_name'" in food_errors
    assert "missing or blank 'basis_unit'" in food_errors
    assert "Duplicate identifier" not in food_errors

    price_df = pd.DataFrame(
        [{"food_id": "", "state": "raw", "price_bdt": 10.0, "unit": "  ", "unit_quantity": 1.0}]
    )
    with pytest.raises(DataValidationError) as price_exc:
        validate_market_prices(price_df)
    price_errors = "\n".join(price_exc.value.errors)
    assert "missing or blank 'food_id'" in price_errors
    assert "missing or blank 'unit'" in price_errors

    req_df = pd.DataFrame(
        [{"nutrient": None, "unit": "  ", "min_daily": 1.0, "max_daily": 2.0}]
    )
    with pytest.raises(DataValidationError) as req_exc:
        validate_nutrient_requirements(req_df)
    req_errors = "\n".join(req_exc.value.errors)
    assert "missing or blank 'nutrient'" in req_errors
    assert "missing or blank 'unit'" in req_errors


def test_duplicate_keys_detected_after_normalization() -> None:
    """Duplicate keys differing only in whitespace or state/nutrient casing are rejected."""
    food_df = pd.DataFrame(
        [
            {"food_id": "TEST_1", "food_name": "Test Item", "state": "raw", "basis_unit": "100g"},
            {"food_id": " TEST_1 ", "food_name": "Test Item", "state": "RAW", "basis_unit": "100g"},
        ]
    )
    with pytest.raises(DataValidationError, match="Duplicate identifier"):
        validate_food_composition(food_df)

    price_df = pd.DataFrame(
        [
            {"food_id": "TEST_1", "state": "raw", "price_bdt": 10.0, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": " TEST_1 ", "state": " Raw ", "price_bdt": 12.0, "unit": "kg", "unit_quantity": 1.0},
        ]
    )
    with pytest.raises(DataValidationError, match="Duplicate identifier"):
        validate_market_prices(price_df)

    req_df = pd.DataFrame(
        [
            {"nutrient": "nutrient_a_g", "unit": "g", "min_daily": 1.0, "max_daily": 5.0},
            {"nutrient": " NUTRIENT_A_G ", "unit": "g", "min_daily": 2.0, "max_daily": 6.0},
        ]
    )
    with pytest.raises(DataValidationError, match="Duplicate identifier"):
        validate_nutrient_requirements(req_df)


def test_non_finite_and_boolean_numeric_values_raise() -> None:
    """+inf, -inf, and boolean values are rejected in numeric columns."""
    food_inf = pd.DataFrame(
        [
            {
                "food_id": "TEST_1",
                "food_name": "Test Item",
                "state": "raw",
                "basis_unit": "100g",
                "edible_portion": np.inf,
                "n_g": -np.inf,
            },
            {
                "food_id": "TEST_2",
                "food_name": "Test Item 2",
                "state": "raw",
                "basis_unit": "100g",
                "edible_portion": 0.8,
                "n_g": "inf",
            },
        ]
    )
    with pytest.raises(DataValidationError) as inf_exc:
        validate_food_composition(food_inf)
    inf_errors = "\n".join(inf_exc.value.errors)
    assert "non-finite" in inf_errors
    assert "edible_portion" in inf_errors
    assert "n_g" in inf_errors
    assert "must be <= 1" not in inf_errors

    food_bool_mixed = pd.DataFrame(
        {
            "food_id": ["TEST_1", "TEST_2"],
            "food_name": ["Test Item 1", "Test Item 2"],
            "state": ["raw", "raw"],
            "basis_unit": ["100g", "100g"],
            "n_g": pd.Series([1.5, True], dtype=object),
        }
    )
    with pytest.raises(DataValidationError, match="boolean value"):
        validate_food_composition(food_bool_mixed)

    food_bool_dtype = pd.DataFrame(
        {
            "food_id": ["TEST_1", "TEST_2"],
            "food_name": ["Test Item 1", "Test Item 2"],
            "state": ["raw", "raw"],
            "basis_unit": ["100g", "100g"],
            "n_g": pd.Series([True, False], dtype=bool),
        }
    )
    with pytest.raises(DataValidationError, match="boolean value"):
        validate_food_composition(food_bool_dtype)

    price_bool_nullable = pd.DataFrame(
        {
            "food_id": ["TEST_1", "TEST_2"],
            "state": ["raw", "raw"],
            "price_bdt": pd.Series([True, pd.NA], dtype="boolean"),
            "unit": ["kg", "kg"],
            "unit_quantity": [1.0, 1.0],
        }
    )
    with pytest.raises(DataValidationError) as bool_exc:
        validate_market_prices(price_bool_nullable)
    bool_errors = "\n".join(bool_exc.value.errors)
    assert "boolean value" in bool_errors
    assert "missing value" in bool_errors


def test_market_prices_reject_missing_and_non_finite_values() -> None:
    """Required numeric columns in market_prices reject NaN, blanks, and infinities."""
    df = pd.DataFrame(
        [
            {"food_id": "TEST_1", "state": "raw", "price_bdt": np.nan, "unit": "kg", "unit_quantity": 1.0},
            {"food_id": "TEST_2", "state": "raw", "price_bdt": 10.0, "unit": "kg", "unit_quantity": "   "},
            {"food_id": "TEST_3", "state": "raw", "price_bdt": np.inf, "unit": "kg", "unit_quantity": 0.0},
        ]
    )
    with pytest.raises(DataValidationError) as exc:
        validate_market_prices(df)
    msg = "\n".join(exc.value.errors)
    assert "Column 'price_bdt' has missing value" in msg
    assert "Column 'unit_quantity' has missing value" in msg
    assert "Column 'price_bdt' has non-finite value" in msg
    assert "Column 'unit_quantity' must be > 0" in msg


def test_csv_loading_preserves_leading_zero_identifiers(tmp_path: Path) -> None:
    """CSV loaders preserve string identifiers with leading zeros."""
    food_csv = tmp_path / "food.csv"
    food_csv.write_text(
        "food_id,food_name,state,basis_unit,source,n_g\n"
        "001,Test Item A,raw,100g,007,5.0\n"
        "010,Test Item B,cooked,100g,008,\n",
        encoding="utf-8",
    )
    price_csv = tmp_path / "price.csv"
    price_csv.write_text(
        "food_id,state,price_bdt,unit,unit_quantity\n"
        "001,raw,80.0,kg,1.0\n"
        "010,cooked,100.0,kg,1.0\n",
        encoding="utf-8",
    )

    raw_food = load_csv(food_csv)
    assert raw_food["food_id"].tolist() == ["001", "010"]
    assert raw_food["source"].tolist() == ["007", "008"]

    food_df = load_food_composition(food_csv)
    price_df = load_market_prices(price_csv)
    assert food_df["food_id"].tolist() == ["001", "010"]
    assert food_df["source"].tolist() == ["007", "008"]
    assert price_df["food_id"].tolist() == ["001", "010"]
    assert pd.isna(food_df.loc[1, "n_g"])


def test_food_composition_separates_metadata_from_nutrients(tmp_path: Path) -> None:
    """Default and caller-declared text metadata columns are not treated as nutrients."""
    df = pd.DataFrame(
        [
            {
                "food_id": "TEST_1",
                "food_name": "Test Item",
                "state": "raw",
                "basis_unit": "100g",
                "food_group": "test_group",
                "source": "test_source",
                "notes": None,
                "custom_note": "free text",
                "nutrient_a_g": 4.2,
            }
        ]
    )
    validated = validate_food_composition(df, metadata_columns={"custom_note"})
    assert validated.loc[0, "food_group"] == "test_group"
    assert validated.loc[0, "source"] == "test_source"
    assert pd.isna(validated.loc[0, "notes"])
    assert validated.loc[0, "custom_note"] == "free text"
    assert validated.loc[0, "nutrient_a_g"] == 4.2

    # Unlisted text column is still rejected as a non-numeric nutrient column
    with pytest.raises(DataValidationError, match="custom_note"):
        validate_food_composition(df)

    # Loader forwards custom metadata_columns and preserves leading zeros in them
    csv_path = tmp_path / "food_meta.csv"
    csv_path.write_text(
        "food_id,food_name,state,basis_unit,custom_note,nutrient_a_g\n"
        "001,Test Item,raw,100g,009,3.5\n",
        encoding="utf-8",
    )
    loaded = load_food_composition(csv_path, metadata_columns={"custom_note"})
    assert loaded.loc[0, "custom_note"] == "009"
    assert loaded.loc[0, "nutrient_a_g"] == 3.5


def test_nutrient_requirements_reports_independent_errors_without_short_circuit() -> None:
    """Earlier errors do not mask both-missing or max_daily < min_daily errors."""
    df = pd.DataFrame(
        [
            {"nutrient": "n1", "unit": "g", "min_daily": "bad", "max_daily": 10.0},
            {"nutrient": "n1", "unit": "g", "min_daily": 20.0, "max_daily": 10.0},
            {"nutrient": "n2", "unit": "g", "min_daily": None, "max_daily": None},
            {"nutrient": "n3", "unit": "g", "min_daily": np.inf, "max_daily": 5.0},
        ]
    )
    with pytest.raises(DataValidationError) as exc:
        validate_nutrient_requirements(df)
    msg = "\n".join(exc.value.errors)
    assert "Duplicate identifier" in msg
    assert "non-numeric value(s) at row(s): [0]" in msg
    assert "non-finite value(s) at row(s): [3]" in msg
    assert "both missing at row(s): [2]" in msg
    assert "'max_daily' must be >= 'min_daily'; invalid at row(s): [1]" in msg


def test_csv_schema_drives_numeric_bounds_and_nullability() -> None:
    """validate_schema_numeric_columns enforces rules declared on CsvSchema directly."""
    custom_schema = CsvSchema(
        name="custom_test",
        required_columns=("id",),
        key_columns=("id",),
        numeric_columns=("score", "ratio", "required_val"),
        non_negative_columns=("score",),
        strictly_positive_columns=("ratio",),
        nullable_numeric_columns=("score",),
        upper_bounded_columns=(("ratio", 1.0),),
    )
    df = pd.DataFrame(
        [
            {"id": "1", "score": None, "ratio": 0.0, "required_val": None},
            {"id": "2", "score": -1.0, "ratio": 1.5, "required_val": 5.0},
        ]
    )
    errors = validate_schema_numeric_columns(df, custom_schema)
    msg = "\n".join(errors)
    assert "Column 'score' must be >= 0; invalid at row(s): [1]" in msg
    assert "Column 'ratio' must be > 0; invalid at row(s): [0]" in msg
    assert "Column 'ratio' must be <= 1; invalid at row(s): [1]" in msg
    assert "Column 'required_val' has missing value(s) at row(s): [0]" in msg


def test_unit_compatibility_ignores_missing_keys_and_duplicate_columns_raise() -> None:
    """Missing keys do not match as 'nan', and duplicate column names fail cleanly."""
    food_df = pd.DataFrame(
        [{"food_id": None, "food_name": "Missing", "state": "raw", "basis_unit": "100g"}]
    )
    price_df = pd.DataFrame(
        [{"food_id": "nan", "state": "raw", "price_bdt": 50.0, "unit": "litre", "unit_quantity": 1.0}]
    )
    assert validate_unit_compatibility(food_df, price_df) == []

    dup_col_df = pd.DataFrame(
        [["TEST_1", "Test", "raw", "100g", 1.0, 2.0]],
        columns=["food_id", "food_name", "state", "basis_unit", "n_g", "n_g"],
    )
    with pytest.raises(DataValidationError, match="Duplicate column name"):
        validate_food_composition(dup_col_df)
