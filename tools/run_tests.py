#!/usr/bin/env python3
"""Run the shared JavaScriptCore test suites for M4L Map Mods."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSC = (
    "/System/Library/Frameworks/JavaScriptCore.framework/"
    "Versions/Current/Helpers/jsc"
)


def find_jsc() -> str:
    override = os.environ.get("JSC")
    if override and Path(override).is_file():
        return override
    if Path(DEFAULT_JSC).is_file():
        return DEFAULT_JSC
    found = shutil.which("jsc")
    if found:
        return found
    raise SystemExit(
        "JavaScriptCore jsc not found. Set JSC=/path/to/jsc to run the tests."
    )


def main() -> int:
    jsc = find_jsc()
    tests = sorted((ROOT / "shared" / "tests").glob("test_*.js"))
    if not tests:
        raise SystemExit("No tests found in shared/tests")
    failed = False
    for test in tests:
        result = subprocess.run(
            [jsc, str(test.relative_to(ROOT))],
            cwd=str(ROOT),
            text=True,
            capture_output=True,
            check=False,
        )
        output = result.stdout + result.stderr
        if output:
            sys.stdout.write(output)
        if result.returncode != 0 or "failed 0" not in output:
            failed = True
            sys.stderr.write(f"FAILED: {test.relative_to(ROOT)}\n")
    if failed:
        return 1
    print(f"All {len(tests)} test suites passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
