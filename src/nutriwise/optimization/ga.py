"""Genetic Algorithm (GA) solver for NutriWise food basket optimization.

Uses the exact same ``HeuristicProblem`` and ``evaluate_solution`` contract as
Simulated Annealing. Reproducible when given a fixed ``seed``.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np

from .heuristic_eval import (
    EvaluationResult,
    HeuristicProblem,
    OptimizationResult,
    PenaltyWeights,
    build_optimization_result,
    evaluate_solution,
    is_better_candidate,
    repair_bounds,
)


@dataclass(frozen=True)
class GAConfig:
    """Hyperparameters for the Genetic Algorithm."""

    population_size: int = 40
    generations: int = 80
    crossover_rate: float = 0.85
    mutation_rate: float = 0.2
    mutation_sigma_ratio: float = 0.1
    tournament_size: int = 3
    elitism_count: int = 2
    seed: int = 42
    penalty_weights: PenaltyWeights = PenaltyWeights()

    def __post_init__(self) -> None:
        if self.population_size < 2:
            raise ValueError("population_size must be >= 2.")
        if self.generations < 1:
            raise ValueError("generations must be >= 1.")
        if not (0.0 <= self.crossover_rate <= 1.0):
            raise ValueError("crossover_rate must be in [0, 1].")
        if not (0.0 <= self.mutation_rate <= 1.0):
            raise ValueError("mutation_rate must be in [0, 1].")
        if not (0.0 < self.mutation_sigma_ratio <= 1.0):
            raise ValueError("mutation_sigma_ratio must be in (0, 1].")
        if not (1 <= self.tournament_size <= self.population_size):
            raise ValueError("tournament_size must be in [1, population_size].")
        if not (0 <= self.elitism_count < self.population_size):
            raise ValueError("elitism_count must be in [0, population_size - 1].")


def _random_individual(problem: HeuristicProblem, rng: np.random.Generator) -> np.ndarray:
    raw = rng.uniform(0.0, problem.upper_limits)
    return repair_bounds(problem, raw)


def _tournament_select(
    evaluated: list[EvaluationResult],
    tournament_size: int,
    rng: np.random.Generator,
) -> EvaluationResult:
    indices = rng.integers(0, len(evaluated), size=tournament_size)
    best = evaluated[int(indices[0])]
    for idx in indices[1:]:
        cand = evaluated[int(idx)]
        if is_better_candidate(cand, best):
            best = cand
    return best


def _crossover(
    parent_a: np.ndarray,
    parent_b: np.ndarray,
    problem: HeuristicProblem,
    crossover_rate: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    if rng.random() >= crossover_rate:
        return parent_a.copy(), parent_b.copy()

    alpha = rng.uniform(0.0, 1.0, size=problem.n_foods)
    child_a = alpha * parent_a + (1.0 - alpha) * parent_b
    child_b = (1.0 - alpha) * parent_a + alpha * parent_b
    return repair_bounds(problem, child_a), repair_bounds(problem, child_b)


def _mutate(
    individual: np.ndarray,
    problem: HeuristicProblem,
    config: GAConfig,
    rng: np.random.Generator,
) -> np.ndarray:
    mutated = individual.copy()
    for idx in range(problem.n_foods):
        if rng.random() >= config.mutation_rate:
            continue
        limit = float(problem.upper_limits[idx])
        if limit <= 0.0:
            mutated[idx] = 0.0
            continue
        if problem.is_discrete[idx]:
            step = max(1, int(round(limit * config.mutation_sigma_ratio)))
            delta = int(rng.integers(-step, step + 1))
            if delta == 0:
                delta = 1 if rng.random() < 0.5 else -1
            mutated[idx] += delta
        else:
            sigma = limit * config.mutation_sigma_ratio
            mutated[idx] += float(rng.normal(0.0, sigma))
    return repair_bounds(problem, mutated)


def _sort_key(ev: EvaluationResult) -> tuple[int, float, float]:
    return (0 if ev.is_feasible else 1, ev.total_cost if ev.is_feasible else ev.penalized_score, ev.total_cost)


def run_ga(
    problem: HeuristicProblem,
    config: GAConfig | None = None,
) -> OptimizationResult:
    """Run the Genetic Algorithm on ``problem`` and return an ``OptimizationResult``."""
    cfg = config if config is not None else GAConfig()
    rng = np.random.default_rng(cfg.seed)
    start = time.perf_counter()

    population = [_random_individual(problem, rng) for _ in range(cfg.population_size)]
    evaluated = [evaluate_solution(problem, ind, cfg.penalty_weights) for ind in population]
    evaluated.sort(key=_sort_key)
    best = evaluated[0]

    for _ in range(cfg.generations):
        next_pop: list[np.ndarray] = [
            ev.quantities.copy() for ev in evaluated[: cfg.elitism_count]
        ]

        while len(next_pop) < cfg.population_size:
            parent_a = _tournament_select(evaluated, cfg.tournament_size, rng).quantities
            parent_b = _tournament_select(evaluated, cfg.tournament_size, rng).quantities
            child_a, child_b = _crossover(parent_a, parent_b, problem, cfg.crossover_rate, rng)
            next_pop.append(_mutate(child_a, problem, cfg, rng))
            if len(next_pop) < cfg.population_size:
                next_pop.append(_mutate(child_b, problem, cfg, rng))

        evaluated = [evaluate_solution(problem, ind, cfg.penalty_weights) for ind in next_pop]
        evaluated.sort(key=_sort_key)
        if is_better_candidate(evaluated[0], best):
            best = evaluated[0]

    runtime_ms = (time.perf_counter() - start) * 1000.0
    warnings: tuple[str, ...] = ()
    if not best.is_feasible:
        warnings = (
            "No feasible solution found within the configured GA generations; "
            "inspect constraint violations.",
        )

    return build_optimization_result(
        algorithm="GA",
        problem=problem,
        evaluation=best,
        runtime_ms=runtime_ms,
        seed=cfg.seed,
        termination_reason="max_generations_reached",
        config=asdict(cfg),
        warnings=warnings,
    )
