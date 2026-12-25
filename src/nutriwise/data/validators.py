"""Validation utilities for NutriWise CSV datasets.

Important design rules:
- Missing nutrient values are preserved as NaN (never replaced with 0).
- Raw and cooked food states remain distinguishable via (food_id, state).
- Custom/non-standard units are allowed; only known incompatible families are flagged.
"""

from __future__ import annotations

from collections.abc import Collection

import numpy as np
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


def _is_missing_or_blank(value: object) -> bool:
    return bool(pd.isna(value)) or not str(value).strip()


def _normalize_key_value(column: str, value: object) -> str | None:
    if _is_missing_or_blank(value):
        return None
    if column in {"state", "nutrient"}:
        return _normalize_text(value)
    return str(value).strip()


def _duplicate_column_names(df: pd.DataFrame) -> list[str]:
    return list(dict.fromkeys(str(col) for col in df.columns[df.columns.duplicated()]))


def _has_duplicate_column(df: pd.DataFrame, column: str) -> bool:
    return int((df.columns == column).sum()) > 1


def _boolean_mask(series: pd.Series) -> pd.Series:
    if pd.api.types.is_bool_dtype(series):
        return series.notna()
    if series.dtype == object:
        return series.map(lambda v: isinstance(v, (bool, np.bool_))).astype(bool)
    return pd.Series(False, index=series.index, dtype=bool)


def _extract_finite_numeric(series: pd.Series) -> pd.Series:
    """Coerce valid non-boolean finite numbers; turn invalid, boolean, or non-finite entries into NaN."""
    if pd.api.types.is_bool_dtype(series):
        return pd.Series(np.nan, index=series.index, dtype=float)
    bool_mask = _boolean_mask(series)
    sanitized = series.mask(bool_mask, np.nan) if bool_mask.any() else series
    coerced = pd.to_numeric(sanitized, errors="coerce")
    return coerced.where(np.isfinite(coerced), np.nan)


def validate_required_columns(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Check that all required columns exist in the DataFrame."""
    missing = [col for col in schema.required_columns if col not in df.columns]
    if missing:
        return [f"[{schema.name}] Missing required columns: {', '.join(missing)}"]
    return []


def validate_required_string_columns(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Reject missing or whitespace-only values in schema-declared required string columns."""
    errors: list[str] = []
    for col in schema.required_string_columns:
        if col not in df.columns or _has_duplicate_column(df, col):
            continue
        for idx, value in df[col].items():
            if _is_missing_or_blank(value):
                errors.append(f"[{schema.name}] Row {idx}: missing or blank '{col}'.")
    return errors


def validate_no_duplicates(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Check for duplicate rows using normalized schema key columns.

    Key normalization strips whitespace for identifier columns (e.g. ``food_id``)
    and strips + lowercases ``state`` and ``nutrient`` to match cross-table joins.
    Rows with missing or blank key values are skipped here because they are reported
    separately by string/state validation.
    """
    if not all(
        col in df.columns and not _has_duplicate_column(df, col) for col in schema.key_columns
    ):
        return []

    normalized = pd.DataFrame(
        {
            col: df[col].map(lambda val, c=col: _normalize_key_value(c, val))
            for col in schema.key_columns
        },
        index=df.index,
    )
    complete_mask = normalized.notna().all(axis=1)
    complete_keys = normalized.loc[complete_mask]
    if complete_keys.empty:
        return []

    duplicated_mask = complete_keys.duplicated(subset=list(schema.key_columns), keep=False)
    if duplicated_mask.any():
        keys = complete_keys.loc[duplicated_mask].drop_duplicates()
        formatted = ", ".join(str(tuple(row)) for row in keys.itertuples(index=False, name=None))
        return [f"[{schema.name}] Duplicate identifier(s) for {schema.key_columns}: {formatted}"]
    return []


def validate_food_states(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Ensure food state values are present and distinguish raw vs cooked."""
    if "state" not in df.columns or _has_duplicate_column(df, "state"):
        return []
    errors: list[str] = []
    for idx, raw_state in df["state"].items():
        if _is_missing_or_blank(raw_state):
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
    allow_missing: bool = True,
    max_value: float | None = None,
) -> list[str]:
    """Validate that values in a column are finite, non-boolean numbers within bounds.

    When ``allow_missing`` is True (default), missing values (NaN/None) are preserved
    and NOT converted to 0. When False, missing and blank values are rejected.
    """
    if column not in df.columns or _has_duplicate_column(df, column):
        return []
    errors: list[str] = []
    series = df[column]

    bool_mask = _boolean_mask(series)
    if bool_mask.any():
        bad_rows = list(df.index[bool_mask])
        errors.append(
            f"[{dataset_name}] Column '{column}' has boolean value(s) at row(s): {bad_rows}"
        )

    blank_mask = series.map(lambda v: isinstance(v, str) and not v.strip()).astype(bool)
    if not allow_missing:
        missing_mask = series.isna() | blank_mask
        if missing_mask.any():
            bad_rows = list(df.index[missing_mask])
            errors.append(
                f"[{dataset_name}] Column '{column}' has missing value(s) at row(s): {bad_rows}"
            )

    if pd.api.types.is_bool_dtype(series):
        return errors

    sanitized = series.mask(bool_mask, np.nan) if bool_mask.any() else series
    coerced = pd.to_numeric(sanitized, errors="coerce")

    if allow_missing:
        invalid_mask = series.notna() & ~bool_mask & coerced.isna()
    else:
        invalid_mask = series.notna() & ~bool_mask & ~blank_mask & coerced.isna()
    if invalid_mask.any():
        bad_rows = list(df.index[invalid_mask])
        errors.append(
            f"[{dataset_name}] Column '{column}' has non-numeric value(s) at row(s): {bad_rows}"
        )

    non_finite_mask = coerced.notna() & ~np.isfinite(coerced)
    if non_finite_mask.any():
        bad_rows = list(df.index[non_finite_mask])
        errors.append(
            f"[{dataset_name}] Column '{column}' has non-finite value(s) at row(s): {bad_rows}"
        )

    finite_values = coerced.where(np.isfinite(coerced)).dropna()
    if must_be_positive and (finite_values <= 0).any():
        bad_rows = list(finite_values.index[finite_values <= 0])
        errors.append(
            f"[{dataset_name}] Column '{column}' must be > 0; invalid at row(s): {bad_rows}"
        )
    elif not allow_negative and (finite_values < 0).any():
        bad_rows = list(finite_values.index[finite_values < 0])
        errors.append(
            f"[{dataset_name}] Column '{column}' must be >= 0; invalid at row(s): {bad_rows}"
        )

    if max_value is not None and (finite_values > max_value).any():
        bad_rows = list(finite_values.index[finite_values > max_value])
        bound_label = int(max_value) if float(max_value).is_integer() else max_value
        errors.append(
            f"[{dataset_name}] Column '{column}' must be <= {bound_label}; "
            f"invalid at row(s): {bad_rows}"
        )

    return errors


def validate_schema_numeric_columns(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Validate all numeric columns and bounds declared on a CsvSchema."""
    errors: list[str] = []
    upper_bounds = dict(schema.upper_bounded_columns)
    for col in schema.numeric_columns:
        must_be_positive = col in schema.strictly_positive_columns
        allow_negative = (col not in schema.non_negative_columns) and not must_be_positive
        allow_missing = col in schema.nullable_numeric_columns
        errors.extend(
            validate_numeric_column(
                df,
                col,
                schema.name,
                allow_negative=allow_negative,
                must_be_positive=must_be_positive,
                allow_missing=allow_missing,
                max_value=upper_bounds.get(col),
            )
        )
    return errors


def validate_food_composition(
    df: pd.DataFrame,
    *,
    metadata_columns: Collection[str] | None = None,
) -> pd.DataFrame:
    """Validate a food composition DataFrame while preserving missing nutrients and text metadata.

    Parameters
    ----------
    df:
        Food composition table to validate.
    metadata_columns:
        Optional additional text metadata column names to exclude from numeric nutrient
        validation (combined with ``FOOD_COMPOSITION_SCHEMA.metadata_columns``).
    """
    schema = FOOD_COMPOSITION_SCHEMA
    errors: list[str] = []

    dup_cols = _duplicate_column_names(df)
    if dup_cols:
        errors.append(f"[{schema.name}] Duplicate column name(s): {', '.join(dup_cols)}")

    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_required_string_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_food_states(df, schema))
    errors.extend(validate_schema_numeric_columns(df, schema))

    # Validate optional explicit nutrient_basis column when present
    if "nutrient_basis" in df.columns and not _has_duplicate_column(df, "nutrient_basis"):
        for idx, raw_basis in df["nutrient_basis"].items():
            if _is_missing_or_blank(raw_basis) or (
                _normalize_text(raw_basis) not in ALLOWED_NUTRIENT_BASES
            ):
                errors.append(
                    f"[{schema.name}] Row {idx}: invalid 'nutrient_basis' {raw_basis!r}; "
                    f"expected one of {sorted(ALLOWED_NUTRIENT_BASES)}."
                )

    # Separate optional metadata text columns from numeric nutrient columns
    effective_metadata = set(schema.metadata_columns)
    if metadata_columns is not None:
        effective_metadata.update(metadata_columns)
    excluded = (
        set(schema.required_columns)
        | set(schema.numeric_columns)
        | {"nutrient_basis"}
        | effective_metadata
    )
    nutrient_cols = [
        c for c in df.columns if c not in excluded and not _has_duplicate_column(df, c)
    ]
    for col in nutrient_cols:
        errors.extend(validate_numeric_column(df, col, schema.name, allow_negative=False))

    if errors:
        raise DataValidationError(errors)

    # Return a copy with numeric columns parsed as floats, preserving NaN as NaN
    result = df.copy()
    schema_numeric_cols = [c for c in schema.numeric_columns if c in result.columns]
    for col in schema_numeric_cols + nutrient_cols:
        result[col] = pd.to_numeric(result[col], errors="raise")
    return result


def validate_market_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Validate a market prices DataFrame."""
    schema = MARKET_PRICE_SCHEMA
    errors: list[str] = []

    dup_cols = _duplicate_column_names(df)
    if dup_cols:
        errors.append(f"[{schema.name}] Duplicate column name(s): {', '.join(dup_cols)}")

    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_required_string_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_food_states(df, schema))
    errors.extend(validate_schema_numeric_columns(df, schema))

    if errors:
        raise DataValidationError(errors)

    result = df.copy()
    for col in schema.numeric_columns:
        result[col] = pd.to_numeric(result[col], errors="raise")
    return result


def validate_nutrient_requirements(df: pd.DataFrame) -> pd.DataFrame:
    """Validate a nutrient requirements DataFrame."""
    schema = NUTRIENT_REQUIREMENT_SCHEMA
    errors: list[str] = []

    dup_cols = _duplicate_column_names(df)
    if dup_cols:
        errors.append(f"[{schema.name}] Duplicate column name(s): {', '.join(dup_cols)}")

    errors.extend(validate_required_columns(df, schema))
    errors.extend(validate_required_string_columns(df, schema))
    errors.extend(validate_no_duplicates(df, schema))
    errors.extend(validate_schema_numeric_columns(df, schema))

    if (
        "min_daily" in df.columns
        and "max_daily" in df.columns
        and not _has_duplicate_column(df, "min_daily")
        and not _has_duplicate_column(df, "max_daily")
    ):
        both_missing = df["min_daily"].isna() & df["max_daily"].isna()
        if both_missing.any():
            errors.append(
                f"[{schema.name}] At least one of 'min_daily' or 'max_daily' must be provided; "
                f"both missing at row(s): {list(df.index[both_missing])}"
            )
        min_vals = _extract_finite_numeric(df["min_daily"])
        max_vals = _extract_finite_numeric(df["max_daily"])
        bad_bounds = min_vals.notna() & max_vals.notna() & (max_vals < min_vals)
        if bad_bounds.any():
            errors.append(
                f"[{schema.name}] 'max_daily' must be >= 'min_daily'; "
                f"invalid at row(s): {list(df.index[bad_bounds])}"
            )

    if errors:
        raise DataValidationError(errors)

    result = df.copy()
    for col in schema.numeric_columns:
        result[col] = pd.to_numeric(result[col], errors="raise")
    return result


def _inspect_unit_compatibility(
    food_df: pd.DataFrame, price_df: pd.DataFrame
) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for unit compatibility across matching (food_id, state) rows.

    Matching normalizes food_id (stripped) and state (stripped + lowercased).
    Rows with missing/blank food_id or state are ignored so missing values never
    match as the literal string ``"nan"``.
    """
    required_food = ("food_id", "state", "basis_unit")
    required_price = ("food_id", "state", "unit")
    schema_errors: list[str] = []
    missing_food = [col for col in required_food if col not in food_df.columns]
    if missing_food:
        schema_errors.append(
            f"[food_composition] Missing required columns: {', '.join(missing_food)}"
        )
    missing_price = [col for col in required_price if col not in price_df.columns]
    if missing_price:
        schema_errors.append(
            f"[market_prices] Missing required columns: {', '.join(missing_price)}"
        )
    dup_food = [col for col in required_food if _has_duplicate_column(food_df, col)]
    if dup_food:
        schema_errors.append(
            f"[food_composition] Duplicate column name(s): {', '.join(dup_food)}"
        )
    dup_price = [col for col in required_price if _has_duplicate_column(price_df, col)]
    if dup_price:
        schema_errors.append(
            f"[market_prices] Duplicate column name(s): {', '.join(dup_price)}"
        )
    if schema_errors:
        raise DataValidationError(schema_errors)

    errors: list[str] = []
    warnings: list[str] = []

    left = food_df[list(required_food)].copy()
    left["_id"] = left["food_id"].map(lambda v: _normalize_key_value("food_id", v))
    left["_state"] = left["state"].map(lambda v: _normalize_key_value("state", v))
    left = left.dropna(subset=["_id", "_state"])

    right = price_df[list(required_price)].copy()
    right["_id"] = right["food_id"].map(lambda v: _normalize_key_value("food_id", v))
    right["_state"] = right["state"].map(lambda v: _normalize_key_value("state", v))
    right = right.dropna(subset=["_id", "_state"])

    merged = left.merge(right, on=["_id", "_state"], how="inner", suffixes=("_comp", "_price"))
    for _, row in merged.iterrows():
        comp_unit = row["basis_unit"]
        price_unit = row["unit"]
        if _is_missing_or_blank(comp_unit) or _is_missing_or_blank(price_unit):
            errors.append(
                f"Missing unit for ({row['_id']!r}, {row['_state']!r}): "
                f"composition uses {comp_unit!r}, market price uses {price_unit!r}."
            )
            continue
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
    return errors, warnings


def validate_unit_compatibility(food_df: pd.DataFrame, price_df: pd.DataFrame) -> list[str]:
    """Verify matching (food_id, state) entries do not mix incompatible unit families.

    Matching normalizes food_id (stripped) and state (stripped + lowercased).
    Rows with missing/blank food_id or state are ignored so missing values never
    match as the literal string ``"nan"``.
    Returns a list of warning strings when an unknown/custom unit is paired with
    a known physical unit or another unknown unit so uncertainty is exposed clearly.
    """
    errors, warnings = _inspect_unit_compatibility(food_df, price_df)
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
