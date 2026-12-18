"""Validation utilities for NutriWise CSV datasets.

Important design rules:
- Missing nutrient values are preserved as NaN (never replaced with 0).
- Raw and cooked food states remain distinguishable via (food_id, state).
- Custom/non-standard units are allowed; only known incompatible families are flagged.
"""

from __future__ import annotations

import pandas as pd

from .schemas import (
    ALLOWED_FOOD_STATES,
    ALLOWED_NUTRIENT_BASES,
    FOOD_COMPOSITION_SCHEMA,
    MARKET_PRICE_SCHEMA,
    NUTRIENT_REQUIREMENT_SCHEMA,
    UNIT_FAMILIES,
    CsvSchema,
)


class DataValidationError(ValueError):
    """Raised when a NutriWise CSV dataset fails schema or value validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        message = "Data validation failed:\n- " + "\n- ".join(errors)
        super().__init__(message)


def _normalize_text(value: object) -> str:
    return str(value).strip().lower()


def validate_required_columns(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Check that all required columns exist in the DataFrame."""
    missing = [col for col in schema.required_columns if col not in df.columns]
    if missing:
        return [f"[{schema.name}] Missing required columns: {', '.join(missing)}"]
    return []


def validate_no_duplicates(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Check for duplicate rows based on the schema's key columns."""
    if not all(col in df.columns for col in schema.key_columns):
        return []
    duplicated_mask = df.duplicated(subset=list(schema.key_columns), keep=False)
    if duplicated_mask.any():
        keys = df.loc[duplicated_mask, list(schema.key_columns)].drop_duplicates()
        formatted = ", ".join(str(tuple(row)) for row in keys.itertuples(index=False, name=None))
        return [f"[{schema.name}] Duplicate identifier(s) for {schema.key_columns}: {formatted}"]
    return []


def validate_food_states(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Ensure food state values are present and distinguish raw vs cooked."""
    if "state" not in df.columns:
        return []
    errors: list[str] = []
    for idx, raw_state in df["state"].items():
        if pd.isna(raw_state) or not str(raw_state).strip():
            errors.append(f"[{schema.name}] Row {idx}: missing food 'state'.")
        elif _normalize_text(raw_state) not in ALLOWED_FOOD_STATES:
            errors.append(
                f"[{schema.name}] Row {idx}: invalid food state {raw_state!r}; "
                f"expected one of {sorted(ALLOWED_FOOD_STATES)}."
            )
    return errors


def validate_numeric_column(
    df: pd.DataFrame,
    column: str,
    dataset_name: str,
    *,
    allow_negative: bool = True,
    must_be_positive: bool = False,
) -> list[str]:
    """Validate that non-missing values in a column are numeric and in range.

    Missing values (NaN/blank) are intentionally preserved and NOT converted to 0.
    """
    if column not in df.columns:
        return []
    errors: list[str] = []
    series = df[column]
    coerced = pd.to_numeric(series, errors="coerce")

    invalid_mask = series.notna() & coerced.isna()
    if invalid_mask.any():
        bad_rows = list(df.index[invalid_mask])
        errors.append(
            f"[{dataset_name}] Column '{column}' has non-numeric value(s) at row(s): {bad_rows}"
        )

    valid_values = coerced.dropna()
    if must_be_positive and (valid_values <= 0).any():
        bad_rows = list(valid_values.index[valid_values <= 0])
        errors.append(
            f"[{dataset_name}] Column '{column}' must be > 0; invalid at row(s): {bad_rows}"
        )
    elif not allow_negative and (valid_values < 0).any():
        bad_rows = list(valid_values.index[valid_values < 0])
        errors.append(
            f"[{dataset_name}] Column '{column}' must be >= 0; invalid at row(s): {bad_rows}"
        )

    return errors


def validate_food_composition(df: pd.DataFrame) -> pd.DataFrame:
    """Validate a food composition DataFrame while preserving missing nutrient values."""
    schema = FOOD_COMPOSITION_SCHEMA
    errors: list[str] = []
    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_food_states(df, schema))

    # Validate explicit numeric column(s)
    if "edible_portion" in df.columns:
        errors.extend(
            validate_numeric_column(
                df, "edible_portion", schema.name, allow_negative=False, must_be_positive=True
            )
        )
        coerced_ep = pd.to_numeric(df["edible_portion"], errors="coerce")
        gt_one = coerced_ep.dropna() > 1
        if gt_one.any():
            errors.append(
                f"[{schema.name}] Column 'edible_portion' must be <= 1; "
                f"invalid at row(s): {list(gt_one.index[gt_one])}"
            )

    # Validate optional explicit nutrient_basis column when present
    if "nutrient_basis" in df.columns:
        for idx, raw_basis in df["nutrient_basis"].items():
            if pd.isna(raw_basis) or _normalize_text(raw_basis) not in ALLOWED_NUTRIENT_BASES:
                errors.append(
                    f"[{schema.name}] Row {idx}: invalid 'nutrient_basis' {raw_basis!r}; "
                    f"expected one of {sorted(ALLOWED_NUTRIENT_BASES)}."
                )

    # Any extra columns are treated as nutrient columns (must be numeric where present, NaN preserved)
    excluded = set(schema.required_columns) | {"edible_portion", "nutrient_basis"}
    nutrient_cols = [c for c in df.columns if c not in excluded]
    for col in nutrient_cols:
        errors.extend(validate_numeric_column(df, col, schema.name, allow_negative=False))

    if errors:
        raise DataValidationError(errors)

    # Return a copy with numeric columns parsed as floats, preserving NaN as NaN
    result = df.copy()
    for col in nutrient_cols + (["edible_portion"] if "edible_portion" in result.columns else []):
        result[col] = pd.to_numeric(result[col], errors="raise")
    return result


def validate_market_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Validate a market prices DataFrame."""
    schema = MARKET_PRICE_SCHEMA
    errors: list[str] = []
    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_food_states(df, schema))
    errors.extend(validate_numeric_column(df, "price_bdt", schema.name, allow_negative=False))
    errors.extend(validate_numeric_column(df, "unit_quantity", schema.name, must_be_positive=True))

    if errors:
        raise DataValidationError(errors)

    result = df.copy()
    result["price_bdt"] = pd.to_numeric(result["price_bdt"], errors="raise")
    result["unit_quantity"] = pd.to_numeric(result["unit_quantity"], errors="raise")
    return result


def validate_nutrient_requirements(df: pd.DataFrame) -> pd.DataFrame:
    """Validate a nutrient requirements DataFrame."""
    schema = NUTRIENT_REQUIREMENT_SCHEMA
    errors: list[str] = []
    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_numeric_column(df, "min_daily", schema.name, allow_negative=False))
    errors.extend(validate_numeric_column(df, "max_daily", schema.name, allow_negative=False))

    if "min_daily" in df.columns and "max_daily" in df.columns and not errors:
        min_vals = pd.to_numeric(df["min_daily"], errors="coerce")
        max_vals = pd.to_numeric(df["max_daily"], errors="coerce")
        both_missing = min_vals.isna() & max_vals.isna()
        if both_missing.any():
            errors.append(
                f"[{schema.name}] At least one of 'min_daily' or 'max_daily' must be provided; "
                f"both missing at row(s): {list(df.index[both_missing])}"
            )
        bad_bounds = min_vals.notna() & max_vals.notna() & (max_vals < min_vals)
        if bad_bounds.any():
            errors.append(
                f"[{schema.name}] 'max_daily' must be >= 'min_daily'; "
                f"invalid at row(s): {list(df.index[bad_bounds])}"
            )

    if errors:
        raise DataValidationError(errors)

    result = df.copy()
    result["min_daily"] = pd.to_numeric(result["min_daily"], errors="raise")
    result["max_daily"] = pd.to_numeric(result["max_daily"], errors="raise")
    return result


def validate_unit_compatibility(food_df: pd.DataFrame, price_df: pd.DataFrame) -> list[str]:
    """Verify matching (food_id, state) entries do not mix incompatible unit families.

    Matching normalizes food_id (stripped) and state (stripped + lowercased).
    Returns a list of warning strings when an unknown/custom unit is paired with
    a known physical unit or another unknown unit so uncertainty is exposed clearly.
    """
    errors: list[str] = []
    warnings: list[str] = []

    left = food_df[["food_id", "state", "basis_unit"]].copy()
    left["_id"] = left["food_id"].astype(str).str.strip()
    left["_state"] = left["state"].map(_normalize_text)

    right = price_df[["food_id", "state", "unit"]].copy()
    right["_id"] = right["food_id"].astype(str).str.strip()
    right["_state"] = right["state"].map(_normalize_text)

    merged = left.merge(right, on=["_id", "_state"], how="inner", suffixes=("_comp", "_price"))
    for _, row in merged.iterrows():
        comp_unit = row["basis_unit"]
        price_unit = row["unit"]
        comp_family = UNIT_FAMILIES.get(_normalize_text(comp_unit))
        price_family = UNIT_FAMILIES.get(_normalize_text(price_unit))
        if comp_family and price_family:
            if comp_family != price_family:
                errors.append(
                    f"Incompatible units for ({row['_id']!r}, {row['_state']!r}): "
                    f"composition uses {comp_unit!r} ({comp_family}), "
                    f"market price uses {price_unit!r} ({price_family})."
                )
        elif _normalize_text(comp_unit) != _normalize_text(price_unit):
            warnings.append(
                f"Uncertain unit compatibility for ({row['_id']!r}, {row['_state']!r}): "
                f"composition uses {comp_unit!r} ({comp_family or 'custom/unknown'}), "
                f"market price uses {price_unit!r} ({price_family or 'custom/unknown'})."
            )
    if errors:
        raise DataValidationError(errors)
    return warnings


def require_edible_portion(df: pd.DataFrame) -> None:
    """Guard against accidentally converting nutrients when edible_portion is missing."""
    if "edible_portion" not in df.columns:
        raise DataValidationError(
            ["[food_composition] 'edible_portion' column is required for conversion."]
        )
    missing = df["edible_portion"].isna()
    if missing.any():
        raise DataValidationError(
            [
                "[food_composition] Cannot convert nutrients with missing 'edible_portion' "
                f"at row(s): {list(df.index[missing])}"
            ]
        )
