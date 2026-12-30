"""Unit tests for the Genetic Algorithm (GA) solver on synthetic toy cases."""

from __future__ import annotations

import numpy as np
import pytest

from nutriwise.optimization.ga import GAConfig, run_ga
from nutriwise.optimization.heuristic_eval import HeuristicProblem


def _toy_problem(budget: float = 100.0) -> HeuristicProblem:
    return HeuristicProblem(
        food_ids=("SYN_A", "SYN_B", "SYN_C"),
        states=("raw", "raw", "raw"),
        units=("100g", "piece", "100g"),
        is_discrete=(False, True, False),
        costs=np.array([10.0, 20.0, 15.0]),
        nutrient_matrix=np.array(
            [
                [100.0, 5.0],
                [60.0, 12.0],
                [120.0, 4.0],
            ]
        ),
        nutrient_names=("energy_kcal", "protein_g"),
        budget=budget,
        min_bounds=np.array([250.0, 20.0]),
        max_bounds=np.array([700.0, np.nan]),
        upper_limits=np.array([5.0, 4.0, 5.0]),
    )


def test_ga_is_deterministic_with_fixed_seed() -> None:
    prob = _toy_problem()
    cfg = GAConfig(population_size=24, generations=30, seed=123)
    res_1 = run_ga(prob, cfg)
    res_2 = run_ga(prob, cfg)

    assert res_1.total_cost == pytest.approx(res_2.total_cost)
    assert res_1.quantities == res_2.quantities
    assert res_1.is_feasible == res_2.is_feasible
    assert res_1.algorithm == "GA"
    assert res_1.seed == 123
    assert res_1.termination_reason == "max_generations_reached"
    assert res_1.runtime_ms >= 0.0


def test_ga_respects_bounds_and_integrality() -> None:
    prob = _toy_problem()
    res = run_ga(prob, GAConfig(population_size=30, generations=40, seed=7))

    assert res.bound_violations == {}
    assert res.quantities["SYN_B:raw"].is_integer()
    assert 0.0 <= res.quantities["SYN_A:raw"] <= 5.0
    assert 0.0 <= res.quantities["SYN_B:raw"] <= 4.0
    assert 0.0 <= res.quantities["SYN_C:raw"] <= 5.0


def test_ga_finds_feasible_solution_on_toy_problem() -> None:
    prob = _toy_problem(budget=100.0)
    res = run_ga(prob, GAConfig(population_size=40, generations=60, seed=42))

    assert res.is_feasible is True
    assert res.status == "feasible"
    assert res.total_cost <= prob.budget
    assert res.remaining_budget == pytest.approx(prob.budget - res.total_cost)


def test_ga_reports_infeasible_honestly() -> None:
    prob = _toy_problem(budget=5.0)
    res = run_ga(prob, GAConfig(population_size=20, generations=20, seed=42))

    assert res.is_feasible is False
    assert res.status == "infeasible"
    assert len(res.warnings) > 0
    assert (
        res.budget_violation > 0.0
        or bool(res.nutrient_min_violations)
        or bool(res.nutrient_max_violations)
    )


def test_ga_config_validation() -> None:
    with pytest.raises(ValueError, match="population_size"):
        GAConfig(population_size=1)
    with pytest.raises(ValueError, match="elitism_count"):
        GAConfig(population_size=5, elitism_count=5)
