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


def _planted_formula(rng, n_vars, n_clauses, k=3):
    """Random k-CNF formula that is satisfied by a hidden assignment."""
    hidden = [rng.random() < 0.5 for _ in range(n_vars)]
    lines = [f"{n_vars} {n_clauses}"]
    for _ in range(n_clauses):
        while True:
            variables = rng.sample(range(n_vars), k)
            lits = [v + 1 if rng.random() < 0.5 else -(v + 1) for v in variables]
            if any((lit > 0) == hidden[abs(lit) - 1] for lit in lits):
                break
        lines.append(" ".join(map(str, lits)) + " 0")
    return parse_cnf("\n".join(lines))


@pytest.mark.parametrize("seed", range(20))
def test_reported_result_is_always_consistent(seed):
    """Property: the reported assignment satisfies exactly the reported number
    of clauses, and satisfiable formulas of this size are solved."""
    import random

    rng = random.Random(seed)
    cnf = _planted_formula(rng, n_vars=rng.randint(5, 30), n_clauses=rng.randint(5, 90))
    result = solve(cnf, AnnealingParams(max_restarts=5, max_iterations=20_000), seed=seed)
    assert count_satisfied(cnf, result.assignment) == result.satisfied
    assert result.is_satisfying
    assert max(result.best_per_restart) == result.satisfied


def test_partial_result_is_consistent_for_unsatisfiable_formula():
    # All 8 clauses over 3 variables: exactly one is violated by any assignment.
    import itertools

    lines = ["3 8"] + [
        " ".join(str(v if s else -v) for v, s in zip((1, 2, 3), signs, strict=True)) + " 0"
        for signs in itertools.product([True, False], repeat=3)
    ]
    cnf = parse_cnf("\n".join(lines))
    result = solve(cnf, FAST, seed=0)
    assert result.satisfied == 7 == count_satisfied(cnf, result.assignment)
    assert not result.is_satisfying
