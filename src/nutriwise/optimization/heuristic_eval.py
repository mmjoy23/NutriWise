"""Shared heuristic optimization problem, evaluator, and result schema.

Implements the NW-02 mathematical formulation with explicit per-decision-unit
inputs so Exact, GA, and SA solvers evaluate the exact same problem instance.
Never substitutes missing (NaN) nutrient or cost values with zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(frozen=True)
class PenaltyWeights:
    """Weights used only during heuristic candidate comparison (never reported as cost)."""

    budget: float = 1000.0
    nutrient_min: float = 1000.0
    nutrient_max: float = 1000.0

    def __post_init__(self) -> None:
        for name, value in (
            ("budget", self.budget),
            ("nutrient_min", self.nutrient_min),
            ("nutrient_max", self.nutrient_max),
        ):
            if not np.isfinite(value) or value < 0.0:
                raise ValueError(f"Penalty weight '{name}' must be finite and >= 0, got {value}.")


@dataclass(frozen=True)
class HeuristicProblem:
    """Validated optimization instance shared across GA and SA.

    Unit contract:
        Each decision variable x[i] is expressed in ``units[i]``.
        Both ``costs[i]`` (BDT per 1 unit) and ``nutrient_matrix[i, n]``
        (nutrient n per 1 unit) MUST already be converted to that same basis
        (including edible-portion conversion when applicable).
    """

    food_ids: tuple[str, ...]
    states: tuple[str, ...]
    units: tuple[str, ...]
    is_discrete: tuple[bool, ...]
    costs: np.ndarray
    nutrient_matrix: np.ndarray
    nutrient_names: tuple[str, ...]
    budget: float
    min_bounds: np.ndarray
    max_bounds: np.ndarray
    upper_limits: np.ndarray

    def __post_init__(self) -> None:
        n_foods = len(self.food_ids)
        n_nutrients = len(self.nutrient_names)

        if n_foods == 0:
            raise ValueError("HeuristicProblem requires at least one food item.")
        if n_nutrients == 0:
            raise ValueError("HeuristicProblem requires at least one tracked nutrient.")

        for name, seq in (
            ("states", self.states),
            ("units", self.units),
            ("is_discrete", self.is_discrete),
        ):
            if len(seq) != n_foods:
                raise ValueError(f"'{name}' length ({len(seq)}) must match food_ids ({n_foods}).")

        costs = np.asarray(self.costs, dtype=float)
        nutrient_matrix = np.asarray(self.nutrient_matrix, dtype=float)
        min_bounds = np.asarray(self.min_bounds, dtype=float)
        max_bounds = np.asarray(self.max_bounds, dtype=float)
        upper_limits = np.asarray(self.upper_limits, dtype=float)

        if costs.shape != (n_foods,):
            raise ValueError(f"'costs' must have shape ({n_foods},), got {costs.shape}.")
        if nutrient_matrix.shape != (n_foods, n_nutrients):
            raise ValueError(
                f"'nutrient_matrix' must have shape ({n_foods}, {n_nutrients}), "
                f"got {nutrient_matrix.shape}."
            )
        if min_bounds.shape != (n_nutrients,):
            raise ValueError(
                f"'min_bounds' must have shape ({n_nutrients},), got {min_bounds.shape}."
            )
        if max_bounds.shape != (n_nutrients,):
            raise ValueError(
                f"'max_bounds' must have shape ({n_nutrients},), got {max_bounds.shape}."
            )
        if upper_limits.shape != (n_foods,):
            raise ValueError(
                f"'upper_limits' must have shape ({n_foods},), got {upper_limits.shape}."
            )

        if not np.all(np.isfinite(costs)) or np.any(costs < 0.0):
            raise ValueError("'costs' must contain finite values >= 0 (no NaN/inf).")
        if not np.all(np.isfinite(nutrient_matrix)):
            raise ValueError(
                "'nutrient_matrix' must not contain NaN or infinite values; "
                "exclude or explicitly handle missing nutrients before solving."
            )
        if np.any(nutrient_matrix < 0.0):
            raise ValueError("'nutrient_matrix' must contain values >= 0.")
        if not np.isfinite(self.budget) or self.budget < 0.0:
            raise ValueError(f"'budget' must be finite and >= 0, got {self.budget}.")
        if not np.all(np.isfinite(upper_limits)) or np.any(upper_limits < 0.0):
            raise ValueError("'upper_limits' must contain finite values >= 0.")

        for idx in range(n_nutrients):
            low = min_bounds[idx]
            high = max_bounds[idx]
            if not np.isnan(low) and (not np.isfinite(low) or low < 0.0):
                raise ValueError(
                    f"'min_bounds[{self.nutrient_names[idx]}]' must be NaN or finite >= 0."
                )
            if not np.isnan(high) and (not np.isfinite(high) or high < 0.0):
                raise ValueError(
                    f"'max_bounds[{self.nutrient_names[idx]}]' must be NaN or finite >= 0."
                )
            if not np.isnan(low) and not np.isnan(high) and high < low:
                raise ValueError(
                    f"Nutrient '{self.nutrient_names[idx]}' has max_bound ({high}) < min_bound ({low})."
                )

        # Make arrays read-only so shared instances cannot be mutated across solvers.
        for arr in (costs, nutrient_matrix, min_bounds, max_bounds, upper_limits):
            arr.setflags(write=False)

        object.__setattr__(self, "costs", costs)
        object.__setattr__(self, "nutrient_matrix", nutrient_matrix)
        object.__setattr__(self, "min_bounds", min_bounds)
        object.__setattr__(self, "max_bounds", max_bounds)
        object.__setattr__(self, "upper_limits", upper_limits)

    @property
    def n_foods(self) -> int:
        return len(self.food_ids)

    @property
    def n_nutrients(self) -> int:
        return len(self.nutrient_names)


@dataclass(frozen=True)
class EvaluationResult:
    """Detailed evaluation of a single candidate decision vector x."""

    quantities: np.ndarray
    total_cost: float
    nutrient_totals: dict[str, float]
    is_feasible: bool
    budget_violation: float
    nutrient_min_violations: dict[str, float]
    nutrient_max_violations: dict[str, float]
    bound_violations: dict[str, float]
    penalized_score: float


@dataclass(frozen=True)
class OptimizationResult:
    """Common result schema returned by GA and SA (aligned with NW-02 / Handoff §10)."""

    algorithm: str
    status: str  # "feasible" or "infeasible" (heuristics do not prove global optimality)
    is_feasible: bool
    quantities: dict[str, float]
    item_costs: dict[str, float]
    total_cost: float
    nutrient_totals: dict[str, float]
    budget: float
    remaining_budget: float
    budget_utilization: float | None
    budget_violation: float
    nutrient_min_violations: dict[str, float]
    nutrient_max_violations: dict[str, float]
    bound_violations: dict[str, float]
    runtime_ms: float
    seed: int | None
    termination_reason: str
    config: dict[str, Any] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()


def _item_key(food_id: str, state: str) -> str:
    return f"{food_id}:{state}"


def validate_decision_vector(problem: HeuristicProblem, x: np.ndarray) -> np.ndarray:
    """Return a validated 1-D float array matching ``problem.n_foods``."""
    arr = np.asarray(x, dtype=float)
    if arr.shape != (problem.n_foods,):
        raise ValueError(
            f"Decision vector must have shape ({problem.n_foods},), got {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise ValueError("Decision vector must contain only finite numbers.")
    return arr.copy()


def repair_bounds(problem: HeuristicProblem, x: np.ndarray) -> np.ndarray:
    """Clip quantities to [0, x_i^max] and round discrete items (I_D) to integers."""
    arr = validate_decision_vector(problem, x)
    arr = np.clip(arr, 0.0, problem.upper_limits)
    for idx, discrete in enumerate(problem.is_discrete):
        if discrete:
            arr[idx] = float(np.rint(arr[idx]))
            # Re-clip in case upper_limit is fractional for a discrete unit.
            arr[idx] = float(np.clip(arr[idx], 0.0, np.floor(problem.upper_limits[idx])))
    return arr


def _normalized_violation(violation: float, bound: float) -> float:
    """Normalize violation by positive bound; fall back to raw violation if bound == 0."""
    if violation <= 0.0:
        return 0.0
    return violation / bound if bound > 0.0 else violation


def evaluate_solution(
    problem: HeuristicProblem,
    x: np.ndarray,
    weights: PenaltyWeights | None = None,
    tolerance: float = 1e-9,
) -> EvaluationResult:
    """Evaluate raw cost, nutrient totals, constraint violations, and penalty score."""
    if tolerance < 0.0 or not np.isfinite(tolerance):
        raise ValueError(f"'tolerance' must be finite and >= 0, got {tolerance}.")

    pen = weights if weights is not None else PenaltyWeights()
    vec = validate_decision_vector(problem, x)

    total_cost = float(np.dot(problem.costs, vec))
    totals_arr = vec @ problem.nutrient_matrix
    nutrient_totals = {
        name: float(totals_arr[idx]) for idx, name in enumerate(problem.nutrient_names)
    }

    # Bound and integrality checks
    bound_violations: dict[str, float] = {}
    bound_penalty_ratio = 0.0
    for idx in range(problem.n_foods):
        key = _item_key(problem.food_ids[idx], problem.states[idx])
        val = float(vec[idx])
        limit = float(problem.upper_limits[idx])
        viol = 0.0
        if val < -tolerance:
            viol += -val
        if val > limit + tolerance:
            viol += val - limit
        if problem.is_discrete[idx] and abs(val - round(val)) > tolerance:
            viol += abs(val - round(val))
        if viol > 0.0:
            bound_violations[key] = viol
            bound_penalty_ratio += _normalized_violation(viol, max(limit, 1.0))

    # Budget constraint: sum(c_i * x_i) <= B
    raw_budget_viol = max(0.0, total_cost - problem.budget)
    budget_violation = raw_budget_viol if raw_budget_viol > tolerance else 0.0
    budget_penalty_ratio = _normalized_violation(budget_violation, problem.budget)

    # Nutrient lower/upper constraints
    nutrient_min_violations: dict[str, float] = {}
    nutrient_max_violations: dict[str, float] = {}
    min_penalty_ratio = 0.0
    max_penalty_ratio = 0.0

    for idx, name in enumerate(problem.nutrient_names):
        supplied = float(totals_arr[idx])
        low = float(problem.min_bounds[idx])
        high = float(problem.max_bounds[idx])

        if not np.isnan(low):
            raw_deficit = max(0.0, low - supplied)
            if raw_deficit > tolerance:
                nutrient_min_violations[name] = raw_deficit
                min_penalty_ratio += _normalized_violation(raw_deficit, low)

        if not np.isnan(high):
            raw_excess = max(0.0, supplied - high)
            if raw_excess > tolerance:
                nutrient_max_violations[name] = raw_excess
                max_penalty_ratio += _normalized_violation(raw_excess, high)

    is_feasible = (
        budget_violation == 0.0
        and not nutrient_min_violations
        and not nutrient_max_violations
        and not bound_violations
    )

    penalized_score = (
        total_cost
        + pen.budget * budget_penalty_ratio
        + pen.nutrient_min * min_penalty_ratio
        + pen.nutrient_max * max_penalty_ratio
        + max(pen.budget, pen.nutrient_min, pen.nutrient_max) * bound_penalty_ratio
    )

    return EvaluationResult(
        quantities=vec,
        total_cost=total_cost,
        nutrient_totals=nutrient_totals,
        is_feasible=is_feasible,
        budget_violation=budget_violation,
        nutrient_min_violations=nutrient_min_violations,
        nutrient_max_violations=nutrient_max_violations,
        bound_violations=bound_violations,
        penalized_score=float(penalized_score),
    )


def is_better_candidate(candidate: EvaluationResult, incumbent: EvaluationResult) -> bool:
    """Compare two evaluations: feasible beats infeasible; then lower raw cost; then score."""
    if candidate.is_feasible != incumbent.is_feasible:
        return candidate.is_feasible
    if candidate.is_feasible:
        return candidate.total_cost < incumbent.total_cost
    return candidate.penalized_score < incumbent.penalized_score


def build_optimization_result(
    *,
    algorithm: str,
    problem: HeuristicProblem,
    evaluation: EvaluationResult,
    runtime_ms: float,
    seed: int | None,
    termination_reason: str,
    config: dict[str, Any],
    warnings: tuple[str, ...] = (),
) -> OptimizationResult:
    """Convert an ``EvaluationResult`` into the shared ``OptimizationResult`` schema."""
    quantities: dict[str, float] = {}
    item_costs: dict[str, float] = {}

    for idx in range(problem.n_foods):
        key = _item_key(problem.food_ids[idx], problem.states[idx])
        qty = float(evaluation.quantities[idx])
        quantities[key] = qty
        item_costs[key] = qty * float(problem.costs[idx])

    remaining_budget = problem.budget - evaluation.total_cost
    budget_utilization = (
        evaluation.total_cost / problem.budget if problem.budget > 0.0 else None
    )

    return OptimizationResult(
        algorithm=algorithm,
        status="feasible" if evaluation.is_feasible else "infeasible",
        is_feasible=evaluation.is_feasible,
        quantities=quantities,
        item_costs=item_costs,
        total_cost=evaluation.total_cost,
        nutrient_totals=evaluation.nutrient_totals,
        budget=problem.budget,
        remaining_budget=remaining_budget,
        budget_utilization=budget_utilization,
        budget_violation=evaluation.budget_violation,
        nutrient_min_violations=evaluation.nutrient_min_violations,
        nutrient_max_violations=evaluation.nutrient_max_violations,
        bound_violations=evaluation.bound_violations,
        runtime_ms=float(runtime_ms),
        seed=seed,
        termination_reason=termination_reason,
        config=config,
        warnings=warnings,
    )
