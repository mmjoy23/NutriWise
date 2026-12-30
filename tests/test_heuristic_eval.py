"""Unit tests for shared heuristic problem validation and evaluation (synthetic toy data)."""

from __future__ import annotations

import numpy as np
import pytest

from nutriwise.optimization.heuristic_eval import (
    HeuristicProblem,
    PenaltyWeights,
    build_optimization_result,
    evaluate_solution,
    is_better_candidate,
    repair_bounds,
)


def _toy_problem(budget: float = 100.0) -> HeuristicProblem:
    """Two-item mixed continuous + discrete synthetic problem."""
    return HeuristicProblem(
        food_ids=("SYN_A", "SYN_B"),
        states=("raw", "raw"),
        units=("100g", "piece"),
        is_discrete=(False, True),
        costs=np.array([10.0, 20.0]),
        nutrient_matrix=np.array(
            [
                [100.0, 5.0],   # SYN_A: 100 kcal, 5g protein per 100g
                [50.0, 10.0],   # SYN_B: 50 kcal, 10g protein per piece
            ]
        ),
        nutrient_names=("energy_kcal", "protein_g"),
        budget=budget,
        min_bounds=np.array([250.0, 20.0]),
        max_bounds=np.array([600.0, np.nan]),
        upper_limits=np.array([5.0, 4.0]),
    )


def test_feasible_hand_checked_solution() -> None:
    """x = [2.0, 1.0] -> cost=40, energy=250, protein=20 (exact feasible)."""
    prob = _toy_problem(budget=100.0)
    ev = evaluate_solution(prob, np.array([2.0, 1.0]))

    assert ev.is_feasible is True
    assert ev.total_cost == pytest.approx(40.0)
    assert ev.nutrient_totals["energy_kcal"] == pytest.approx(250.0)
    assert ev.nutrient_totals["protein_g"] == pytest.approx(20.0)
    assert ev.budget_violation == 0.0
    assert ev.nutrient_min_violations == {}
    assert ev.nutrient_max_violations == {}
    assert ev.bound_violations == {}


def test_budget_and_nutrient_violations_detected() -> None:
    """Verify budget, min-nutrient, and max-nutrient violations are reported explicitly."""
    prob = _toy_problem(budget=30.0)
    ev = evaluate_solution(prob, np.array([5.0, 3.0]))

    assert ev.is_feasible is False
    assert ev.total_cost == pytest.approx(110.0)
    assert ev.budget_violation == pytest.approx(80.0)
    assert ev.nutrient_max_violations["energy_kcal"] == pytest.approx(50.0)  # 650 - 600

    deficit_ev = evaluate_solution(prob, np.array([1.0, 0.0]))
    assert deficit_ev.is_feasible is False
    assert deficit_ev.nutrient_min_violations["energy_kcal"] == pytest.approx(150.0)
    assert deficit_ev.nutrient_min_violations["protein_g"] == pytest.approx(15.0)


def test_zero_bound_division_guard() -> None:
    """Zero min/max/budget bounds must never raise ZeroDivisionError."""
    prob = HeuristicProblem(
        food_ids=("SYN_A",),
        states=("raw",),
        units=("100g",),
        is_discrete=(False,),
        costs=np.array([10.0]),
        nutrient_matrix=np.array([[5.0]]),
        nutrient_names=("sodium_mg",),
        budget=0.0,
        min_bounds=np.array([0.0]),
        max_bounds=np.array([0.0]),
        upper_limits=np.array([3.0]),
    )
    ev = evaluate_solution(prob, np.array([1.0]))
    assert ev.is_feasible is False
    assert ev.budget_violation == pytest.approx(10.0)
    assert ev.nutrient_max_violations["sodium_mg"] == pytest.approx(5.0)
    assert np.isfinite(ev.penalized_score)


def test_repair_bounds_and_integrality() -> None:
    """Continuous items clip to [0, x_max]; discrete items round and clip."""
    prob = _toy_problem()
    repaired = repair_bounds(prob, np.array([-1.5, 2.7]))
    assert repaired[0] == pytest.approx(0.0)
    assert repaired[1] == pytest.approx(3.0)

    ev = evaluate_solution(prob, np.array([2.0, 1.5]))
    assert ev.is_feasible is False
    assert "SYN_B:raw" in ev.bound_violations


def test_rejects_nan_nutrient_matrix() -> None:
    """Missing (NaN) nutrients must raise instead of silently becoming 0."""
    with pytest.raises(ValueError, match="NaN"):
        HeuristicProblem(
            food_ids=("SYN_A",),
            states=("raw",),
            units=("100g",),
            is_discrete=(False,),
            costs=np.array([10.0]),
            nutrient_matrix=np.array([[np.nan]]),
            nutrient_names=("energy_kcal",),
            budget=50.0,
            min_bounds=np.array([10.0]),
            max_bounds=np.array([np.nan]),
            upper_limits=np.array([5.0]),
        )


def test_rejects_inverted_nutrient_bounds_and_negative_weights() -> None:
    with pytest.raises(ValueError, match="max_bound"):
        HeuristicProblem(
            food_ids=("SYN_A",),
            states=("raw",),
            units=("100g",),
            is_discrete=(False,),
            costs=np.array([10.0]),
            nutrient_matrix=np.array([[10.0]]),
            nutrient_names=("energy_kcal",),
            budget=50.0,
            min_bounds=np.array([100.0]),
            max_bounds=np.array([50.0]),
            upper_limits=np.array([5.0]),
        )
    with pytest.raises(ValueError, match="Penalty weight"):
        PenaltyWeights(budget=-1.0)


def test_candidate_comparison_and_result_schema() -> None:
    prob = _toy_problem(budget=100.0)
    feasible_high = evaluate_solution(prob, np.array([3.0, 2.0]))  # cost 70
    feasible_low = evaluate_solution(prob, np.array([2.0, 1.0]))   # cost 40
    infeasible = evaluate_solution(prob, np.array([0.0, 0.0]))     # cost 0, infeasible

    assert is_better_candidate(feasible_low, feasible_high) is True
    assert is_better_candidate(feasible_high, infeasible) is True

    result = build_optimization_result(
        algorithm="TEST",
        problem=prob,
        evaluation=feasible_low,
        runtime_ms=1.25,
        seed=7,
        termination_reason="unit_test",
        config={},
    )
    assert result.is_feasible is True
    assert result.status == "feasible"
    assert result.remaining_budget == pytest.approx(60.0)
    assert result.budget_utilization == pytest.approx(0.4)
    assert result.item_costs["SYN_A:raw"] == pytest.approx(20.0)
    assert result.item_costs["SYN_B:raw"] == pytest.approx(20.0)
