"""Command-line interface: ``python -m maxsat_sa FILE``."""

from __future__ import annotations

import argparse
import sys
import time

from .cnf import CNFError, read_cnf
from .solver import AnnealingParams, solve, summarize


def build_parser() -> argparse.ArgumentParser:
    defaults = AnnealingParams()
    p = argparse.ArgumentParser(
        prog="python -m maxsat_sa",
        description="Max-SAT solver using simulated annealing.",
    )
    p.add_argument("file", help="CNF file (DIMACS or '<vars> <clauses>' header)")
    p.add_argument("--seed", type=int, help="random seed for reproducible runs")
    p.add_argument("--restarts", type=int, default=defaults.max_restarts)
    p.add_argument("--iterations", type=int, default=defaults.max_iterations)
    p.add_argument("--t0", type=float, default=defaults.t0, help="initial temperature")
    p.add_argument("--tf", type=float, default=defaults.tf, help="final temperature")
    p.add_argument("--flip-probability", type=float, default=defaults.flip_probability)
    p.add_argument("-q", "--quiet", action="store_true", help="print only the result lines")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cnf = read_cnf(args.file)
        params = AnnealingParams(
            max_restarts=args.restarts,
            max_iterations=args.iterations,
            t0=args.t0,
            tf=args.tf,
            flip_probability=args.flip_probability,
        )
    except (OSError, CNFError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    start = time.perf_counter()
    result = solve(cnf, params, seed=args.seed)
    elapsed = time.perf_counter() - start

    status = "SATISFIED" if result.is_satisfying else "UNKNOWN"
    print(f"s {status}")
    print(f"o {result.satisfied}/{result.n_clauses}")
    print(f"v {result.assignment_dimacs()}")
    if not args.quiet:
        print(f"c assignment bits: {result.assignment_bits()}")
        print(f"c best per restart: {summarize(result)}")
        print(f"c {result.iterations} iterations in {elapsed:.2f}s")
    # 0 = all clauses satisfied, 1 = best effort only (Max-SAT optimum unknown)
    return 0 if result.is_satisfying else 1


if __name__ == "__main__":
    sys.exit(main())
