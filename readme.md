# Max-SAT Solver Using Simulated Annealing

A small, dependency-free Max-SAT solver written in Python. Given a formula in
conjunctive normal form, it searches for a variable assignment that satisfies
as many clauses as possible, using simulated annealing with random restarts.

> **Origin and authorship.** This repository is a fork of
> [mehrdadmms/max-sat-simulated-annealing](https://github.com/mehrdadmms/max-sat-simulated-annealing),
> written by mehrdadmms for an AI class at IUT. The algorithm, the
> sample formulas and `HW1.pdf` come from that project. The changes made in this
> fork (bug fixes, package structure, CLI, tests and CI) are listed in
> [Changes in this fork](#changes-in-this-fork).

## Requirements

* Python 3.10 or newer
* no third-party runtime dependencies

## Usage

```bash
git clone https://github.com/alzbetasmolenova/max-sat-simulated-annealing.git
cd max-sat-simulated-annealing
python -m maxsat_sa samples/Q1_20_90.txt --seed 1
```

Output follows the usual SAT-competition conventions:

```text
s SATISFIED
o 90/90
v -1 -2 -3 4 5 -6 ... 0
c assignment bits: 00011001001010001100
c best per restart: 90.00 +- 0.00 over 1 restart(s)
c 1761 iterations in 0.04s
```

* `s`: `SATISFIED` when every clause is satisfied, or `UNKNOWN` when the best
  assignment found leaves some clauses unsatisfied. Simulated annealing cannot
  prove that a formula is unsatisfiable or that a Max-SAT result is optimal.
* `o`: the number of satisfied clauses out of the total.
* `v`: the best assignment found, in DIMACS literal form.

The exit code is `0` when the formula is satisfied, `1` when only a partial
result was found and `2` for invalid input.

Options (see `python -m maxsat_sa --help`):

| Option | Default | Meaning |
| --- | --- | --- |
| `--seed` | random | seed for reproducible runs |
| `--restarts` | 10 | number of independent restarts |
| `--iterations` | 50000 | iterations per restart |
| `--t0`, `--tf` | 5, 0.001 | initial and final temperature |
| `--flip-probability` | 0.01 | probability of flipping each variable in a move |
| `-q` | off | print only the `s`/`o`/`v` lines |

The original entry point still works: `python sat-solver-v2.py [FILE]`. Without
arguments it solves `samples/Q1_20_90.txt`.

You can also install the solver as a command:

```bash
pip install .
maxsat-sa samples/ez.txt
```

### Examples

`examples/small.cnf` encodes `(x1 ∨ x2) ∧ (¬x1 ∨ ¬x2) ∧ (x2 ∨ x3)`:

```text
$ python -m maxsat_sa examples/small.cnf --seed 1
s SATISFIED
o 3/3
v 1 -2 3 0
...
```

`examples/unsat-3.cnf` contains all eight clauses over three variables, so
every assignment violates exactly one of them. The best possible Max-SAT
answer is 7/8, and the exit code is 1:

```text
$ python -m maxsat_sa examples/unsat-3.cnf --seed 1 --restarts 3 --iterations 2000
s UNKNOWN
o 7/8
v 1 -2 -3 0
...
```

### Using it as a library

```python
from maxsat_sa import parse_cnf, solve, AnnealingParams

cnf = parse_cnf("3 2\n1 -2 0\n2 3 0\n")
result = solve(cnf, AnnealingParams(max_restarts=3), seed=0)
print(result.satisfied, result.assignment)  # 2 [False, False, True]
```

## Input format

The solver accepts two formats:

* the simple format used in `samples/`: a header line `<variables> <clauses>`,
  followed by one clause per line, each terminated by `0`;
* standard [DIMACS CNF](https://jix.github.io/varisat/manual/0.2.0/formats/dimacs.html),
  with `c` comments, a `p cnf <variables> <clauses>` header and clauses that may
  span several lines. A trailing `%` line, as used in SATLIB benchmarks, is
  also accepted.

`samples/Q2_*` belong to a different question of the homework and are not CNF
files, so the solver rejects them.

## How it works

1. Start from a random assignment.
2. Propose a neighbour by flipping each variable with probability
   `flip-probability`, and always flip at least one.
3. Always accept the neighbour if it satisfies at least as many clauses.
   Otherwise accept it with probability `exp(delta / T)`.
4. Lower the temperature as `T(i) = (t0 - tf) / cosh(restarts * i / iterations) + tf`.
5. Repeat for the given number of restarts and keep the best assignment seen.
   Stop as soon as all clauses are satisfied.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest
ruff check . && ruff format --check .
```

CI on GitHub Actions runs the same checks on Python 3.10 to 3.14.

## Changes in this fork

* **Bug fix: wrong assignment reported.** The original script built the printed
  "best set" from the literals in the clauses, not from the solution. For
  `(x1 ∨ x2) ∧ (¬x1 ∨ ¬x2)` it printed `satisfied … 00`, an assignment that
  violates the first clause. The solver now reports the actual best assignment,
  and a regression test covers this case.
* **Bug fix: shared state.** Clauses were stored in a class attribute, so solving
  a second formula with the same process mixed in the clauses of the first.
* **Bug fix: no more `quit()`** from inside the solver. Results are returned,
  which makes the solver usable as a library.
* The input file is a command-line argument instead of a hard-coded path that
  only worked from one directory. Input is validated, with clear error
  messages, and DIMACS CNF is supported.
* Optional seeding for reproducible runs. Results use standard SAT output with
  meaningful exit codes.
* Dropped the NumPy dependency. Only `math`, `random` and `statistics` were
  needed.
* Tests (pytest): unit tests, regression tests for the bugs above and a
  property test on random satisfiable formulas, which checks that the
  reported assignment really satisfies the reported number of clauses. Also
  linting and formatting (ruff) and GitHub Actions CI.

## Licence

The upstream repository does not include a licence, so this fork does not add
one either: only the original author can license their code. If you want to
reuse this code, please ask
[mehrdadmms](https://github.com/mehrdadmms/max-sat-simulated-annealing) first.
