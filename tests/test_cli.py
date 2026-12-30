import subprocess
import sys
from pathlib import Path

from maxsat_sa.__main__ import main

ROOT = Path(__file__).resolve().parent.parent


def test_cli_satisfiable(capsys):
    assert main([str(ROOT / "samples" / "ez.txt"), "--seed", "1"]) == 0
    out = capsys.readouterr().out
    assert "s SATISFIED" in out and "o 3/3" in out


def test_cli_unsatisfiable_returns_1(tmp_path, capsys):
    f = tmp_path / "unsat.cnf"
    f.write_text("1 2\n1 0\n-1 0\n")
    assert main([str(f), "--seed", "0", "--restarts", "2", "--iterations", "100", "-q"]) == 1
    assert "s UNKNOWN" in capsys.readouterr().out


def test_cli_reports_errors(tmp_path, capsys):
    assert main([str(tmp_path / "missing.cnf")]) == 2
    bad = tmp_path / "bad.cnf"
    bad.write_text("2 1\n5 0\n")
    assert main([str(bad)]) == 2
    assert "error:" in capsys.readouterr().err


def test_legacy_script_still_works():
    proc = subprocess.run(
        [sys.executable, "sat-solver-v2.py", "samples/ez.txt", "--seed", "1"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "s SATISFIED" in proc.stdout
