"""Backwards-compatible entry point.

The solver now lives in the ``maxsat_sa`` package; run
``python -m maxsat_sa --help`` for all options. Without arguments this script
solves ``samples/Q1_20_90.txt`` like the original version did.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from maxsat_sa.__main__ import main

if __name__ == "__main__":
    args = sys.argv[1:] or [str(Path(__file__).resolve().parent / "samples" / "Q1_20_90.txt")]
    sys.exit(main(args))
