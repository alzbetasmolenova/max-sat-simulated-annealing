"""Simulated annealing for (unweighted) Max-SAT.

The algorithm and its default parameters follow the original script
(``sat-solver-v2.py``): random restarts, a neighbourhood that flips every
variable with a small probability and a temperature schedule based on
``1 / cosh``.
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field

from .cnf import CNF, Clause


@dataclass(frozen=True)
class AnnealingParams:
    max_restarts: int = 10
    max_iterations: int = 50_000
    t0: float = 5.0
    tf: float = 0.001
    flip_probability: float = 0.01

    def __post_init__(self) -> None:
        if self.max_restarts < 1 or self.max_iterations < 1:
            raise ValueError("max_restarts and max_iterations must be positive")
        if not 0 < self.tf <= self.t0:
            raise ValueError("temperatures must satisfy 0 < tf <= t0")
        if not 0 < self.flip_probability <= 1:
            raise ValueError("flip_probability must be in (0, 1]")

    def temperature(self, iteration: int) -> float:
        x = self.max_restarts * iteration / self.max_iterations
        # cosh overflows for very large arguments; the limit is simply tf.
        if x > 700:
            return self.tf
        return (self.t0 - self.tf) / math.cosh(x) + self.tf


@dataclass
class Result:
    assignment: list[bool]
    satisfied: int
    n_clauses: int
    best_per_restart: list[int] = field(default_factory=list)
    iterations: int = 0

    @property
    def is_satisfying(self) -> bool:
        return self.satisfied == self.n_clauses

    def assignment_bits(self) -> str:
        return "".join("1" if v else "0" for v in self.assignment)

    def assignment_dimacs(self) -> str:
        """Assignment in DIMACS ``v`` style: ``1 -2 3 ... 0``."""
        lits = [str(i + 1) if v else str(-(i + 1)) for i, v in enumerate(self.assignment)]
        return " ".join([*lits, "0"])


def clause_satisfied(clause: Clause, assignment: list[bool]) -> bool:
    return any(assignment[var] == value for var, value in clause)


def count_satisfied(cnf: CNF, assignment: list[bool]) -> int:
    if len(assignment) != cnf.n_vars:
        raise ValueError("assignment length does not match the number of variables")
    return sum(clause_satisfied(c, assignment) for c in cnf.clauses)


def _neighbour(assignment: list[bool], p: float, rng: random.Random) -> list[bool]:
    new = [not v if rng.random() < p else v for v in assignment]
    if new == assignment:
        # Make sure every step actually moves; otherwise small formulas waste
        # most iterations re-evaluating the same assignment.
        i = rng.randrange(len(new))
        new[i] = not new[i]
    return new


def solve(
    cnf: CNF,
    params: AnnealingParams | None = None,
    seed: int | None = None,
) -> Result:
    """Search for an assignment that satisfies as many clauses as possible.

    The search stops early once every clause is satisfied. The returned
    assignment is always the best one seen across all restarts.
    """
    params = params or AnnealingParams()
    rng = random.Random(seed)

    best_assignment = [False] * cnf.n_vars
    best_score = -1
    per_restart: list[int] = []
    total_iterations = 0

    for _ in range(params.max_restarts):
        current = [rng.random() < 0.5 for _ in range(cnf.n_vars)]
        score = count_satisfied(cnf, current)
        restart_best = score
        if score > best_score:
            best_score, best_assignment = score, current

        for it in range(1, params.max_iterations + 1):
            if best_score == cnf.n_clauses:
                break
            temperature = params.temperature(it - 1)
            candidate = _neighbour(current, params.flip_probability, rng)
            new_score = count_satisfied(cnf, candidate)
            delta = new_score - score  # we maximise the number of satisfied clauses
            if delta >= 0 or rng.random() < math.exp(delta / temperature):
                current, score = candidate, new_score
                restart_best = max(restart_best, score)
                if score > best_score:
                    best_score, best_assignment = score, current
            total_iterations += 1

        per_restart.append(restart_best)
        if best_score == cnf.n_clauses:
            break

    return Result(
        assignment=list(best_assignment),
        satisfied=best_score,
        n_clauses=cnf.n_clauses,
        best_per_restart=per_restart,
        iterations=total_iterations,
    )


def summarize(result: Result) -> str:
    scores = result.best_per_restart
    spread = statistics.pstdev(scores) if len(scores) > 1 else 0.0
    return f"{statistics.fmean(scores):.2f} +- {spread:.2f} over {len(scores)} restart(s)"
