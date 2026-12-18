"""CSV schema definitions for NutriWise data inputs.

These schemas define column names, allowed food states, and unit families
without hardcoding real food items, prices, or nutritional values.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CsvSchema:
    """Simple schema descriptor for a CSV dataset."""

    name: str
    required_columns: tuple[str, ...]
    key_columns: tuple[str, ...]
    numeric_columns: tuple[str, ...]
    non_negative_columns: tuple[str, ...] = ()
    strictly_positive_columns: tuple[str, ...] = ()


# Distinguishable food preparation states
ALLOWED_FOOD_STATES: frozenset[str] = frozenset({"raw", "cooked"})

# Explicit nutrient basis values distinguishing edible-portion vs as-purchased composition.
ALLOWED_NUTRIENT_BASES: frozenset[str] = frozenset({
    "per_100g_edible_portion",
    "per_100g_as_purchased",
})

# Unit families used only to catch clearly incompatible pairings (e.g. mass vs volume).
# Custom/unlisted units (e.g. "bundle", "cup", "bowl") are allowed and not forced into kg/litre/piece.
UNIT_FAMILIES: dict[str, str] = {
    "mg": "mass",
    "g": "mass",
    "100g": "mass",
    "kg": "mass",
    "ml": "volume",
    "100ml": "volume",
    "l": "volume",
    "litre": "volume",
    "liter": "volume",
    "piece": "count",
    "pcs": "count",
    "dozen": "count",
}

FOOD_COMPOSITION_SCHEMA = CsvSchema(
    name="food_composition",
    required_columns=("food_id", "food_name", "state", "basis_unit"),
    key_columns=("food_id", "state"),
    numeric_columns=("edible_portion",),
    non_negative_columns=(),
    strictly_positive_columns=("edible_portion",),
)

MARKET_PRICE_SCHEMA = CsvSchema(
    name="market_prices",
    required_columns=("food_id", "state", "price_bdt", "unit", "unit_quantity"),
    key_columns=("food_id", "state"),
    numeric_columns=("price_bdt", "unit_quantity"),
    non_negative_columns=("price_bdt",),
    strictly_positive_columns=("unit_quantity",),
)

NUTRIENT_REQUIREMENT_SCHEMA = CsvSchema(
    name="nutrient_requirements",
    required_columns=("nutrient", "unit", "min_daily", "max_daily"),
    key_columns=("nutrient",),
    numeric_columns=("min_daily", "max_daily"),
    non_negative_columns=("min_daily", "max_daily"),
    strictly_positive_columns=(),
)
