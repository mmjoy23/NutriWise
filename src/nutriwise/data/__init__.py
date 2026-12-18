"""Data loading and validation foundation for NutriWise."""

from .loader import (
    load_csv,
    load_food_composition,
    load_market_prices,
    load_nutrient_requirements,
)
from .schemas import (
    ALLOWED_FOOD_STATES,
    ALLOWED_NUTRIENT_BASES,
    FOOD_COMPOSITION_SCHEMA,
    MARKET_PRICE_SCHEMA,
    NUTRIENT_REQUIREMENT_SCHEMA,
    UNIT_FAMILIES,
    CsvSchema,
)
from .validators import (
    DataValidationError,
    require_edible_portion,
    validate_food_composition,
    validate_market_prices,
    validate_nutrient_requirements,
    validate_unit_compatibility,
)

__all__ = [
    "ALLOWED_FOOD_STATES",
    "ALLOWED_NUTRIENT_BASES",
    "CsvSchema",
    "DataValidationError",
    "FOOD_COMPOSITION_SCHEMA",
    "MARKET_PRICE_SCHEMA",
    "NUTRIENT_REQUIREMENT_SCHEMA",
    "UNIT_FAMILIES",
    "load_csv",
    "load_food_composition",
    "load_market_prices",
    "load_nutrient_requirements",
    "require_edible_portion",
    "validate_food_composition",
    "validate_market_prices",
    "validate_nutrient_requirements",
    "validate_unit_compatibility",
]
