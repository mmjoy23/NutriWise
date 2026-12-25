"""Cross-dataset integration and consistency checks for NutriWise.

Compares food composition and market price tables without modifying input
values, inventing dataset defaults, or performing unit/edible-portion conversions.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .schemas import FOOD_COMPOSITION_SCHEMA, MARKET_PRICE_SCHEMA, CsvSchema
from .validators import (
    DataValidationError,
    _inspect_unit_compatibility,
    _is_missing_or_blank,
    _normalize_key_value,
    validate_food_states,
    validate_no_duplicates,
)


@dataclass(frozen=True)
class ConsistencyReport:
    """Structured report of cross-dataset consistency checks."""

    matched_records: tuple[tuple[str, str], ...]
    unmatched_food_records: tuple[tuple[str, str], ...]
    unmatched_price_records: tuple[tuple[str, str], ...]
    missing_food_ids_in_prices: tuple[str, ...]
    missing_food_ids_in_composition: tuple[str, ...]
    state_mismatches: tuple[dict[str, object], ...]
    unit_errors: tuple[str, ...]
    unit_warnings: tuple[str, ...]
    key_issues: tuple[str, ...] = ()

    @property
    def is_consistent(self) -> bool:
        """True when there are no unmatched records, mismatches, key issues, or unit errors."""
        return not (
            self.unmatched_food_records
            or self.unmatched_price_records
            or self.state_mismatches
            or self.unit_errors
            or self.key_issues
        )

    @property
    def has_warnings(self) -> bool:
        """True when uncertain custom/unknown unit warnings were emitted."""
        return bool(self.unit_warnings)

    def to_errors(self) -> list[str]:
        """Flatten all blocking consistency issues into error messages."""
        errors: list[str] = list(self.key_issues)
        if self.missing_food_ids_in_prices:
            errors.append(
                "[consistency] Food ID(s) missing from market_prices: "
                f"{', '.join(self.missing_food_ids_in_prices)}"
            )
        if self.missing_food_ids_in_composition:
            errors.append(
                "[consistency] Food ID(s) missing from food_composition: "
                f"{', '.join(self.missing_food_ids_in_composition)}"
            )
        for mismatch in self.state_mismatches:
            errors.append(
                f"[consistency] State mismatch for food_id {mismatch['food_id']!r}: "
                f"food_composition has {list(mismatch['composition_states'])}, "
                f"market_prices has {list(mismatch['price_states'])}."
            )
        if self.unmatched_food_records:
            formatted = ", ".join(str(pair) for pair in self.unmatched_food_records)
            errors.append(
                f"[consistency] Unmatched food_composition record(s): {formatted}"
            )
        if self.unmatched_price_records:
            formatted = ", ".join(str(pair) for pair in self.unmatched_price_records)
            errors.append(
                f"[consistency] Unmatched market_prices record(s): {formatted}"
            )
        errors.extend(self.unit_errors)
        return errors

    def format_summary(self) -> str:
        """Return a readable multi-line summary of the consistency check results."""
        status = "CONSISTENT" if self.is_consistent else "INCONSISTENT"
        lines = [
            f"Consistency check status: {status}",
            f"- Matched (food_id, state) records: {len(self.matched_records)}",
            f"- Unmatched food_composition records: {len(self.unmatched_food_records)}",
            f"- Unmatched market_prices records: {len(self.unmatched_price_records)}",
            f"- Food IDs missing in market_prices: {len(self.missing_food_ids_in_prices)}",
            f"- Food IDs missing in food_composition: {len(self.missing_food_ids_in_composition)}",
            f"- Food state mismatches: {len(self.state_mismatches)}",
            f"- Key/state issues: {len(self.key_issues)}",
            f"- Unit errors: {len(self.unit_errors)}",
            f"- Unit warnings: {len(self.unit_warnings)}",
        ]
        for error in self.to_errors():
            lines.append(f"ERROR: {error}")
        for warning in self.unit_warnings:
            lines.append(f"WARNING: {warning}")
        return "\n".join(lines)


def _collect_key_issues(df: pd.DataFrame, schema: CsvSchema) -> list[str]:
    """Identify missing/blank food_id values, invalid food states, and duplicate normalized keys."""
    issues: list[str] = []
    for idx, value in df["food_id"].items():
        if _is_missing_or_blank(value):
            issues.append(f"[{schema.name}] Row {idx}: missing or blank 'food_id'.")
    issues.extend(validate_food_states(df, schema))
    issues.extend(validate_no_duplicates(df, schema))
    return issues


def _normalized_key_map(df: pd.DataFrame) -> tuple[set[tuple[str, str]], dict[str, set[str]]]:
    """Build normalized (food_id, state) pairs and food_id -> states mapping."""
    pairs: set[tuple[str, str]] = set()
    states_by_id: dict[str, set[str]] = {}
    for _, row in df[["food_id", "state"]].iterrows():
        food_id = _normalize_key_value("food_id", row["food_id"])
        state = _normalize_key_value("state", row["state"])
        if food_id is None or state is None:
            continue
        pairs.add((food_id, state))
        states_by_id.setdefault(food_id, set()).add(state)
    return pairs, states_by_id


def check_dataset_consistency(
    food_df: pd.DataFrame, price_df: pd.DataFrame
) -> ConsistencyReport:
    """Check cross-dataset integration and consistency between nutrition and price tables.

    Reuses the repository's existing key normalization (``food_id`` stripped,
    ``state`` stripped + lowercased), food-state validation, duplicate-key detection,
    and unit-family compatibility checks.

    Raises ``DataValidationError`` only when required join columns
    (``food_id``, ``state``, ``basis_unit`` / ``unit``) are missing or duplicated.
    All record-level mismatches, missing entries, state mismatches, key issues,
    and unit incompatibilities are captured in the returned ``ConsistencyReport``.
    """
    unit_errors, unit_warnings = _inspect_unit_compatibility(food_df, price_df)

    key_issues = _collect_key_issues(food_df, FOOD_COMPOSITION_SCHEMA)
    key_issues.extend(_collect_key_issues(price_df, MARKET_PRICE_SCHEMA))

    food_pairs, food_states_by_id = _normalized_key_map(food_df)
    price_pairs, price_states_by_id = _normalized_key_map(price_df)

    matched = tuple(sorted(food_pairs & price_pairs))
    unmatched_food = tuple(sorted(food_pairs - price_pairs))
    unmatched_price = tuple(sorted(price_pairs - food_pairs))

    food_ids = set(food_states_by_id)
    price_ids = set(price_states_by_id)
    missing_in_prices = tuple(sorted(food_ids - price_ids))
    missing_in_composition = tuple(sorted(price_ids - food_ids))

    state_mismatches: list[dict[str, object]] = []
    for food_id in sorted(food_ids & price_ids):
        comp_states = food_states_by_id[food_id]
        price_states = price_states_by_id[food_id]
        if comp_states != price_states:
            state_mismatches.append(
                {
                    "food_id": food_id,
                    "composition_states": tuple(sorted(comp_states)),
                    "price_states": tuple(sorted(price_states)),
                    "only_in_composition": tuple(sorted(comp_states - price_states)),
                    "only_in_prices": tuple(sorted(price_states - comp_states)),
                }
            )

    return ConsistencyReport(
        matched_records=matched,
        unmatched_food_records=unmatched_food,
        unmatched_price_records=unmatched_price,
        missing_food_ids_in_prices=missing_in_prices,
        missing_food_ids_in_composition=missing_in_composition,
        state_mismatches=tuple(state_mismatches),
        unit_errors=tuple(unit_errors),
        unit_warnings=tuple(unit_warnings),
        key_issues=tuple(key_issues),
    )


def validate_dataset_consistency(
    food_df: pd.DataFrame, price_df: pd.DataFrame
) -> ConsistencyReport:
    """Run consistency checks and raise DataValidationError if any blocking issue exists."""
    report = check_dataset_consistency(food_df, price_df)
    if not report.is_consistent:
        raise DataValidationError(report.to_errors())
    return report
