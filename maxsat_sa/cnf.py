"""Reading CNF formulas.

Two input formats are accepted:

* the simple format used by the samples in this repository, where the first
  line holds ``<variables> <clauses>`` and every following line is a clause
  terminated by ``0``;
* standard DIMACS CNF (``c`` comment lines, a ``p cnf <variables> <clauses>``
  header, clauses terminated by ``0``, optionally spanning several lines and an
  optional trailing ``%`` line as used by SATLIB benchmarks).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

Literal = tuple[int, bool]
"""A literal as ``(zero-based variable index, required truth value)``."""

Clause = tuple[Literal, ...]


class CNFError(ValueError):
    """Raised when the input is not a valid CNF formula."""


@dataclass(frozen=True)
class CNF:
    n_vars: int
    clauses: tuple[Clause, ...]

    @property
    def n_clauses(self) -> int:
        return len(self.clauses)


def _literal(value: int, n_vars: int) -> Literal:
    if abs(value) > n_vars:
        raise CNFError(f"literal {value} refers to a variable above the declared {n_vars}")
    return (abs(value) - 1, value > 0)


def parse_cnf(text: str) -> CNF:
    """Parse a CNF formula from a string."""
    header: tuple[int, int] | None = None
    tokens: list[int] = []

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("c"):
            continue
        if line.startswith("%"):
            break  # SATLIB end-of-data marker
        parts = line.split()
        if header is None:
            if parts[0] == "p":
                if len(parts) != 4 or parts[1] != "cnf":
                    raise CNFError(f"line {lineno}: expected 'p cnf <vars> <clauses>'")
                parts = parts[2:]
            if len(parts) != 2:
                raise CNFError(f"line {lineno}: expected a header '<vars> <clauses>'")
            try:
                header = (int(parts[0]), int(parts[1]))
            except ValueError:
                raise CNFError(f"line {lineno}: header values must be integers") from None
            if header[0] <= 0 or header[1] < 0:
                raise CNFError(f"line {lineno}: invalid header {header}")
            continue
        try:
            tokens.extend(int(p) for p in parts)
        except ValueError:
            raise CNFError(f"line {lineno}: clause contains a non-integer token") from None

    if header is None:
        raise CNFError("missing header")
    n_vars, n_clauses = header

    clauses: list[Clause] = []
    current: list[Literal] = []
    for value in tokens:
        if value == 0:
            if not current:
                raise CNFError("empty clause")
            clauses.append(tuple(current))
            current = []
        else:
            current.append(_literal(value, n_vars))
    if current:
        raise CNFError("last clause is not terminated by 0")
    if len(clauses) != n_clauses:
        raise CNFError(f"header declares {n_clauses} clauses but {len(clauses)} were found")
    return CNF(n_vars, tuple(clauses))


def read_cnf(path: str | Path) -> CNF:
    """Read a CNF formula from a file."""
    return parse_cnf(Path(path).read_text(encoding="utf-8"))
