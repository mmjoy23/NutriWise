"""Reusable CSV loading utilities for NutriWise."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .validators import (
    validate_food_composition,
    validate_market_prices,
    validate_nutrient_requirements,
)


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a CSV file with Pandas while preserving missing values as NaN."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    return pd.read_csv(csv_path, keep_default_na=True)


def load_food_composition(path: str | Path) -> pd.DataFrame:
    """Load and validate a food composition CSV file."""
    return validate_food_composition(load_csv(path))


def load_market_prices(path: str | Path) -> pd.DataFrame:
    """Load and validate a market prices CSV file."""
    return validate_market_prices(load_csv(path))


def load_nutrient_requirements(path: str | Path) -> pd.DataFrame:
    """Load and validate a nutrient requirements CSV file."""
    return validate_nutrient_requirements(load_csv(path))
