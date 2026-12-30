"""Simulated Annealing (SA) solver for NutriWise food basket optimization.

Uses the exact same ``HeuristicProblem`` and ``evaluate_solution`` contract as
the Genetic Algorithm. Reproducible when given a fixed ``seed``.
"""

from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass

import numpy as np

from .heuristic_eval import (
    HeuristicProblem,
    OptimizationResult,
    PenaltyWeights,
    build_optimization_result,
    evaluate_solution,
    is_better_candidate,
    repair_bounds,
)


@dataclass(frozen=True)
class SAConfig:
    """Hyperparameters for Simulated Annealing."""

    initial_temp: float = 500.0
    final_temp: float = 0.5
    cooling_rate: float = 0.92
    iterations_per_temp: int = 25
    max_iterations: int = 3000
    step_scale: float = 0.1
    seed: int = 42
    penalty_weights: PenaltyWeights = PenaltyWeights()

    def __post_init__(self) -> None:
        if not np.isfinite(self.initial_temp) or self.initial_temp <= 0.0:
            raise ValueError("initial_temp must be finite and > 0.")
        if not np.isfinite(self.final_temp) or self.final_temp <= 0.0:
            raise ValueError("final_temp must be finite and > 0.")
        if self.final_temp >= self.initial_temp:
            raise ValueError("final_temp must be strictly less than initial_temp.")
        if not (0.0 < self.cooling_rate < 1.0):
            raise ValueError("cooling_rate must be in (0, 1).")
        if self.iterations_per_temp < 1:
            raise ValueError("iterations_per_temp must be >= 1.")
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be >= 1.")
        if not (0.0 < self.step_scale <= 1.0):
            raise ValueError("step_scale must be in (0, 1].")


def _generate_neighbour(
    current: np.ndarray,
    problem: HeuristicProblem,
    step_scale: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Perturb one or two decision variables within domain and integrality bounds."""
    candidate = current.copy()
    n_changes = 1 if problem.n_foods == 1 or rng.random() < 0.7 else 2
    indices = rng.choice(problem.n_foods, size=n_changes, replace=False)

    for idx in indices:
        i = int(idx)
        limit = float(problem.upper_limits[i])
        if limit <= 0.0:
            candidate[i] = 0.0
            continue
        if problem.is_discrete[i]:
            step = max(1, int(round(limit * step_scale)))
            delta = int(rng.integers(-step, step + 1))
            if delta == 0:
                delta = 1 if rng.random() < 0.5 else -1
            candidate[i] += delta
        else:
            sigma = limit * step_scale
            candidate[i] += float(rng.normal(0.0, sigma))

    return repair_bounds(problem, candidate)


def _accept_move(delta: float, temp: float, rng: np.random.Generator) -> bool:
    if delta <= 0.0:
        return True
    exponent = -delta / temp
    if exponent < -700.0:
        return False
    return rng.random() < math.exp(exponent)


def run_sa(
    problem: HeuristicProblem,
    config: SAConfig | None = None,
) -> OptimizationResult:
    """Run Simulated Annealing on ``problem`` and return an ``OptimizationResult``."""
    cfg = config if config is not None else SAConfig()
    rng = np.random.default_rng(cfg.seed)
    start = time.perf_counter()

    current_x = repair_bounds(problem, rng.uniform(0.0, problem.upper_limits))
    current = evaluate_solution(problem, current_x, cfg.penalty_weights)
    best = current

    temp = cfg.initial_temp
    total_iterations = 0
    termination_reason = "final_temperature_reached"

    while temp > cfg.final_temp:
        if total_iterations >= cfg.max_iterations:
            termination_reason = "max_iterations_reached"
            break

        for _ in range(cfg.iterations_per_temp):
            if total_iterations >= cfg.max_iterations:
                termination_reason = "max_iterations_reached"
                break

            total_iterations += 1
            neighbour_x = _generate_neighbour(current.quantities, problem, cfg.step_scale, rng)
            neighbour = evaluate_solution(problem, neighbour_x, cfg.penalty_weights)

            delta = neighbour.penalized_score - current.penalized_score
            if _accept_move(delta, temp, rng):
                current = neighbour
                if is_better_candidate(current, best):
                    best = current

        temp *= cfg.cooling_rate

    runtime_ms = (time.perf_counter() - start) * 1000.0
    warnings: tuple[str, ...] = ()
    if not best.is_feasible:
        warnings = (
            "No feasible solution found within the configured SA schedule; "
            "inspect constraint violations.",
        )

    return build_optimization_result(
        algorithm="SA",
        problem=problem,
        evaluation=best,
        runtime_ms=runtime_ms,
        seed=cfg.seed,
        termination_reason=termination_reason,
        config=asdict(cfg),
        warnings=warnings,
    )
