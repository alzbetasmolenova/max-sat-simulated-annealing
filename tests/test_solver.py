from itertools import pairwise
from pathlib import Path

import pytest

from maxsat_sa import AnnealingParams, count_satisfied, parse_cnf, read_cnf, solve

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
FAST = AnnealingParams(max_restarts=3, max_iterations=3000)


def test_reported_assignment_really_satisfies_formula():
    # Regression test: the original script derived the printed assignment from
    # the literals of the clauses instead of from the solution, which for this
    # formula yields x1=0, x2=0 -- violating the first clause.
    cnf = parse_cnf("2 2\n1 2 0\n-1 -2 0\n")
    result = solve(cnf, FAST, seed=1)
    assert result.is_satisfying
    assert count_satisfied(cnf, result.assignment) == result.satisfied == 2


@pytest.mark.parametrize("name", ["ez.txt", "Q1_20_80.txt", "Q1_20_90.txt"])
def test_samples_are_solved(name):
    cnf = read_cnf(SAMPLES / name)
    result = solve(cnf, AnnealingParams(max_restarts=10, max_iterations=20_000), seed=0)
    assert result.is_satisfying, name
    assert count_satisfied(cnf, result.assignment) == cnf.n_clauses


def test_unsatisfiable_formula_reports_best_effort():
    cnf = parse_cnf("1 2\n1 0\n-1 0\n")
    result = solve(cnf, FAST, seed=3)
    assert not result.is_satisfying
    assert result.satisfied == 1
    assert len(result.best_per_restart) == FAST.max_restarts
    assert count_satisfied(cnf, result.assignment) == 1


def test_seed_makes_runs_reproducible():
    cnf = read_cnf(SAMPLES / "Q1_20_90.txt")
    a = solve(cnf, FAST, seed=42)
    b = solve(cnf, FAST, seed=42)
    assert a.assignment == b.assignment and a.iterations == b.iterations


def test_solver_instances_do_not_share_state():
    # The original Solver stored clauses in a class attribute, so a second
    # solve() call accumulated the clauses of the first one.
    first = solve(parse_cnf("1 1\n1 0\n"), FAST, seed=0)
    second = solve(parse_cnf("1 1\n-1 0\n"), FAST, seed=0)
    assert first.assignment == [True]
    assert second.assignment == [False]


def test_temperature_schedule_is_monotonic_and_bounded():
    p = AnnealingParams()
    temps = [p.temperature(i) for i in range(0, p.max_iterations, 500)]
    assert temps[0] == pytest.approx(p.t0)
    assert all(a >= b for a, b in pairwise(temps))
    assert p.temperature(10**12) == p.tf


@pytest.mark.parametrize(
    "kwargs", [{"max_restarts": 0}, {"tf": 0}, {"t0": 0.0001}, {"flip_probability": 0}]
)
def test_invalid_params(kwargs):
    with pytest.raises(ValueError):
        AnnealingParams(**kwargs)


def test_dimacs_output_format():
    cnf = parse_cnf("3 1\n1 -2 3 0\n")
    result = solve(cnf, FAST, seed=0)
    lits = result.assignment_dimacs().split()
    assert lits[-1] == "0" and len(lits) == 4
