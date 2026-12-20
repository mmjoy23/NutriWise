"""Reusable CSV loading utilities for NutriWise."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from pathlib import Path

import pandas as pd

from .schemas import (
    FOOD_COMPOSITION_SCHEMA,
    MARKET_PRICE_SCHEMA,
    NUTRIENT_REQUIREMENT_SCHEMA,
)
from .validators import (
    validate_food_composition,
    validate_market_prices,
    validate_nutrient_requirements,
)

DEFAULT_STRING_COLUMNS: tuple[str, ...] = tuple(
    dict.fromkeys(
        FOOD_COMPOSITION_SCHEMA.required_string_columns
        + ("state", "nutrient_basis")
        + FOOD_COMPOSITION_SCHEMA.metadata_columns
        + MARKET_PRICE_SCHEMA.required_string_columns
        + NUTRIENT_REQUIREMENT_SCHEMA.required_string_columns
    )
)


def load_csv(
    path: str | Path,
    *,
    string_columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Load a CSV file with Pandas while preserving missing values and string IDs.

    Columns listed in ``string_columns`` (or ``DEFAULT_STRING_COLUMNS`` when omitted)
    are read as ``str`` so identifiers with leading zeros (e.g. ``"001"``) are preserved.
    """
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    cols = DEFAULT_STRING_COLUMNS if string_columns is None else string_columns
    dtype_map = {col: str for col in cols}
    return pd.read_csv(csv_path, dtype=dtype_map, keep_default_na=True)


def load_food_composition(
    path: str | Path,
    *,
    metadata_columns: Collection[str] | None = None,
) -> pd.DataFrame:
    """Load and validate a food composition CSV file."""
    string_cols = list(
        dict.fromkeys(
            list(FOOD_COMPOSITION_SCHEMA.required_string_columns)
            + ["state", "nutrient_basis"]
            + list(FOOD_COMPOSITION_SCHEMA.metadata_columns)
            + (list(metadata_columns) if metadata_columns is not None else [])
        )
    )
    return validate_food_composition(
        load_csv(path, string_columns=string_cols),
        metadata_columns=metadata_columns,
    )


def load_market_prices(path: str | Path) -> pd.DataFrame:
    """Load and validate a market prices CSV file."""
    string_cols = list(MARKET_PRICE_SCHEMA.required_string_columns) + ["state"]
    return validate_market_prices(load_csv(path, string_columns=string_cols))


def load_nutrient_requirements(path: str | Path) -> pd.DataFrame:
    """Load and validate a nutrient requirements CSV file."""
    return validate_nutrient_requirements(
        load_csv(path, string_columns=NUTRIENT_REQUIREMENT_SCHEMA.required_string_columns)
    )
