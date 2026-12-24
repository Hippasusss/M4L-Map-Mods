#!/usr/bin/env python3
"""Build both M4L Map Mods devices and optionally verify reproducibility."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_SCRIPTS = [
    ROOT / "tools" / "build_multimapmod.py",
    ROOT / "tools" / "build_map8mod.py",
]
OUTPUTS = [
    ROOT / "dist" / "MultiMapMod.amxd",
    ROOT / "dist" / "Map8Mod.amxd",
]


def build_once(verbose: bool = False) -> dict[str, str]:
    for script in BUILD_SCRIPTS:
        result = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(ROOT),
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            if result.stdout:
                sys.stderr.write(result.stdout)
            if result.stderr:
                sys.stderr.write(result.stderr)
            raise SystemExit(f"Build failed: {script}")
        if verbose:
            sys.stdout.write(result.stdout)
    hashes = {}
    for path in OUTPUTS:
        if not path.is_file():
            raise SystemExit(f"Missing build output: {path}")
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    verbose = "--verbose" in args
    first = build_once(verbose)
    if check:
        second = build_once(False)
        if first != second:
            raise SystemExit(
                "Non-deterministic build:\n"
                f"first:  {first}\nsecond: {second}"
            )
    for name, digest in sorted(first.items()):
        print(f"{name}: sha256={digest}")
    if check:
        print("Deterministic rebuild verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
