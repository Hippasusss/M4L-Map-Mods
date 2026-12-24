#!/usr/bin/env python3
"""Package the built devices into a GitHub release zip."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
RELEASE_DIR = DIST / "release"
FIXED_ZIP_TIME = (2020, 1, 1, 0, 0, 0)


def main() -> int:
    tag = "dev"
    args = sys.argv[1:]
    if "--tag" in args:
        index = args.index("--tag")
        if index + 1 >= len(args):
            raise SystemExit("--tag requires a value")
        tag = args[index + 1]

    files = [
        (DIST / "MultiMapMod.amxd", "MultiMapMod.amxd"),
        (DIST / "Map8Mod.amxd", "Map8Mod.amxd"),
        (ROOT / "README.md", "README.md"),
        (ROOT / "devices" / "multimapmod" / "README.md", "docs/MultiMapMod.md"),
        (ROOT / "devices" / "map8mod" / "README.md", "docs/Map8Mod.md"),
    ]
    folder = f"M4L-Map-Mods-{tag}"
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    archive = RELEASE_DIR / f"{folder}.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src, dst_rel in files:
            if not src.is_file():
                raise SystemExit(f"Missing release input: {src}")
            info = zipfile.ZipInfo(f"{folder}/{dst_rel}", date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, src.read_bytes())
    print(archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
