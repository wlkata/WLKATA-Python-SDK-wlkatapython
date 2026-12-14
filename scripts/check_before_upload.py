#!/usr/bin/env python3
"""Gate before PyPI upload: run smoke/unit tests (Rule 3).

Usage
-----
    python scripts/check_before_upload.py

Exit codes
----------
0  all tests passed — safe to bump version and upload
1  tests failed or pytest missing — do NOT upload without review
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    pytest = shutil.which("pytest")
    if pytest is None:
        print(
            "WARNING: pytest not found. Install first: pip install -e \".[dev]\"\n"
            "WARNING: smoke/unit tests have not passed — be careful uploading to PyPI.",
            file=sys.stderr,
        )
        return 1

    print("Running pytest (Rule 3 pre-PyPI gate)...")
    proc = subprocess.run([pytest], cwd=ROOT)
    if proc.returncode != 0:
        print(
            "\nWARNING: smoke/unit tests failed — do not upload to PyPI yet."
            " Fix issues, then re-run: python scripts/check_before_upload.py",
            file=sys.stderr,
        )
        return 1

    print("\nOK: tests passed. Bump version (Rule 1), then build and upload to PyPI.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
