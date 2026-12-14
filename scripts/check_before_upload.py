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
            "⚠️  未找到 pytest。请先: pip install -e \".[dev]\"\n"
            "⚠️  尚未通过冒烟/单元测试，请谨慎上传到 PyPI。",
            file=sys.stderr,
        )
        return 1

    print("Running pytest (Rule 3 pre-PyPI gate)...")
    proc = subprocess.run([pytest], cwd=ROOT)
    if proc.returncode != 0:
        print(
            "\n⚠️  冒烟/单元测试未通过，请谨慎上传到 PyPI。"
            " 修复后再运行: python scripts/check_before_upload.py",
            file=sys.stderr,
        )
        return 1

    print("\n✓ 测试通过。可按规则1升版本后打包上传 PyPI。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
