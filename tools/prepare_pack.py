#!/usr/bin/env python3
"""Build a ready-to-sell installer zip for M4L Map Mods.

The zip contains both Max for Live devices, simple one-click install scripts
for macOS and Windows, and a plain README. The root folder inside the zip
includes the release version.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DEFAULT_OUTPUT_DIR = Path.home() / "Desktop"
MANAGED_DEVICES = ("MultiMapMod.amxd", "Map8Mod.amxd")
FIXED_ZIP_TIME = (2020, 1, 1, 0, 0, 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def latest_git_tag() -> str:
    try:
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return "dev"
    tag = result.stdout.strip()
    return tag if result.returncode == 0 and tag else "dev"


def run_check(label: str, command: list[str]) -> None:
    print(f"==> {label}")
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        if result.stdout:
            sys.stdout.write(result.stdout)
        if result.stderr:
            sys.stderr.write(result.stderr)
        raise SystemExit(f"{label} failed")
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    summary = lines[-1] if lines else "passed"
    print(f"    {summary}")


def render_readme(version: str) -> str:
    return f"""M4L Map Mods {version}

Files
-----
MultiMapMod.amxd
Map8Mod.amxd
InstallMac.command
InstallWindows.bat

Install on Mac
--------------
Double-click InstallMac.command. It copies both .amxd files into:

    ~/Music/Ableton/User Library/Presets/Audio Effects/Max Audio Effect/

Restart Live after running it.

If macOS won't open it, right-click InstallMac.command and choose Open.

Install on Windows
------------------
Double-click InstallWindows.bat. It copies both .amxd files into:

    Documents\\Ableton\\User Library\\Presets\\Audio Effects\\Max Audio Effect\\

Restart Live after running it.

If Windows shows a security prompt, choose Run or More info > Run anyway.

Where the devices show up
-------------------------
After installing, the devices appear under User Library and under:

    Max for Live > Max Audio Effect

You don't have to use the install scripts. You can drag the two .amxd files
into Live's browser, or into any folder you prefer, and add that folder to
Places in Live if you want. The install scripts are just a convenience.

If your User Library is in a custom location, copy the .amxd files into its
Presets/Audio Effects/Max Audio Effect folder yourself.

Using the devices
-----------------
1. Add MultiMapMod or Map8Mod to an audio track or return track.
2. Click an empty Map button, then click the parameter you want to control.
3. Click the X on a mapped slot to clear that mapping.
4. Move or reorder tracks - mappings follow the tracks and keep controlling
   the right parameters.
5. Two invisible click strips on the top bar control the layout:
   - Above the Map buttons: hide/show the Min/Max and Curve controls.
   - Above the parameter section: hide/show the whole mapping section.

Requirements
------------
Ableton Live with Max for Live.
"""


def render_mac_script() -> str:
    return """#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/Music/Ableton/User Library/Presets/Audio Effects/Max Audio Effect"

mkdir -p "$DEST"
cp -f "$SCRIPT_DIR/MultiMapMod.amxd" "$DEST/MultiMapMod.amxd"
cp -f "$SCRIPT_DIR/Map8Mod.amxd" "$DEST/Map8Mod.amxd"

echo "Installed to: $DEST"
echo "Restart Ableton Live to see the devices under User Library and Max for Live > Max Audio Effect."
echo
read -r -p "Press Return to close..." _ || true
"""


def render_windows_script() -> str:
    text = """@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "DEST=%USERPROFILE%\\Documents\\Ableton\\User Library\\Presets\\Audio Effects\\Max Audio Effect"

if not exist "%USERPROFILE%\\Documents" (
  if exist "%USERPROFILE%\\OneDrive\\Documents" (
    set "DEST=%USERPROFILE%\\OneDrive\\Documents\\Ableton\\User Library\\Presets\\Audio Effects\\Max Audio Effect"
  )
)

if not exist "%DEST%" mkdir "%DEST%"

copy /Y "%SCRIPT_DIR%MultiMapMod.amxd" "%DEST%\\MultiMapMod.amxd" >nul
if errorlevel 1 goto fail
copy /Y "%SCRIPT_DIR%Map8Mod.amxd" "%DEST%\\Map8Mod.amxd" >nul
if errorlevel 1 goto fail

echo Installed to: %DEST%
echo Restart Ableton Live to see the devices under User Library and Max for Live - Max Audio Effect.
pause
exit /b 0

:fail
echo Install failed. You can drag the .amxd files into Live's User Library manually.
pause
exit /b 1
"""
    return text.replace("\n", "\r\n")


def write_zip_file(zf: zipfile.ZipFile, arcname: str, data: bytes, executable: bool) -> None:
    info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    zf.writestr(info, data)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build a zip containing the latest M4L Map Mods devices, "
            "InstallMac.command, InstallWindows.bat, and README.txt."
        )
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory for the finished zip (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="Version/tag for the zip folder and docs (default: latest git tag)",
    )
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip shared tests and deterministic build verification",
    )
    args = parser.parse_args()

    version = args.tag or latest_git_tag()
    folder_name = f"M4L Map Mods {version}"
    output_dir = args.output_dir.expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / f"{folder_name}.zip"

    if not args.skip_checks:
        run_check("Running shared tests", [sys.executable, str(ROOT / "tools" / "run_tests.py")])
        run_check(
            "Building devices and verifying determinism",
            [sys.executable, str(ROOT / "tools" / "build_all.py"), "--check"],
        )

    device_data: dict[str, bytes] = {}
    for name in MANAGED_DEVICES:
        path = DIST / name
        if not path.is_file():
            raise SystemExit(f"Missing built device: {path}")
        device_data[name] = path.read_bytes()

    files: list[tuple[str, bytes, bool]] = []
    for name in MANAGED_DEVICES:
        files.append((name, device_data[name], False))
    files.append(("InstallMac.command", render_mac_script().encode("utf-8"), True))
    files.append(("InstallWindows.bat", render_windows_script().encode("utf-8"), False))
    files.append(("README.txt", render_readme(version).encode("utf-8"), False))

    print(f"==> Writing {zip_path}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data, executable in files:
            arcname = f"{folder_name}/{name}"
            write_zip_file(zf, arcname, data, executable)
            digest = sha256(data)
            print(f"    {arcname}  {digest}  ({len(data)} bytes)")

    print(f"==> Done: {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
