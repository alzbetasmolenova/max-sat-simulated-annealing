# Changelog

## 0.2.0 (fork, unreleased)

### Fixed
- The reported "best set" was derived from the clause literals instead of
  the solution and could violate the formula.
- Clauses were stored in a class attribute and leaked between solver runs.
- The solver called `quit()` instead of returning a result.

### Added
- `maxsat_sa` package with a CLI (`python -m maxsat_sa`, `maxsat-sa`).
- DIMACS CNF input, input validation, `--seed` and tuning options.
- SAT-competition style output (`s`/`o`/`v` lines) and exit codes.
- Tests (including a property test on random satisfiable formulas), ruff
  configuration, GitHub Actions CI, examples.

### Removed
- NumPy dependency.

## 0.1.0 (upstream)

The original script by mehrdadmms, see
[mehrdadmms/max-sat-simulated-annealing](https://github.com/mehrdadmms/max-sat-simulated-annealing).
