#!/usr/bin/env python3
"""Prepare a ready-to-pack Ableton Live Project folder for M4L Map Mods.

This script builds and verifies the current devices, stages them in the
category-folder layout used by Ableton device Packs, writes customer-facing
documentation, and reports the remaining Live-only packing steps. It never
deletes user project files such as a saved demo Set or Ableton Project Info.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DEFAULT_OUTPUT = Path.home() / "Desktop" / "M4L Map Mods"
MANAGED_DEVICES = ("MultiMapMod.amxd", "Map8Mod.amxd")
DEVICE_SUBDIR = Path("Max Audio Effect") / "Control Devices"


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
{'=' * (13 + len(version))}

Reliable mapping devices for Ableton Live.

INCLUDED DEVICES
----------------
- MultiMapMod.amxd
- Map8Mod.amxd

Both are improved versions of Ableton Live's MultiMap and Map8 mapping
devices. They share the same reliability and interface improvements, so you
can use whichever layout fits your workflow.

WHAT'S BETTER
-------------
- Mappings follow your tracks. Move or reorder tracks and mappings keep
  controlling the correct parameters.
- Mapped tracks that are deleted clear their slot cleanly instead of getting
  stuck.
- Clear mapping labels put the track name first, for example:
    BASS | Frequency
    DRUMS | Vol
    VOCALS | pan
    RETURNS | SndA
- A one-click X button appears only on slots that are mapped.
- Only one Map button can be armed at a time, preventing conflicting
  duplicate remote mappings.
- Collapsible interface: hide the Min/Max and Curve detail columns, or
  collapse the whole mapping section to show only the parameter controls.
  The layout adapts to each state.
- Cleaner layout with matching Live theme colours in light and dark themes.

REQUIREMENTS
------------
- Ableton Live with Max for Live.

INSTALLATION
------------
If you installed this as an Ableton Pack, the devices are available under:
  Packs > M4L Map Mods > Max Audio Effect > Control Devices
They also appear in the Max for Live section of Live's browser.

The original device files are included in this folder under:
  Max Audio Effect/Control Devices/

To install the standalone .amxd files manually, copy them into:
  Mac:
    ~/Music/Ableton/User Library/Presets/Audio Effects/Max Audio Effect/
  Windows:
    Documents\\Ableton\\User Library\\Presets\\Audio Effects\\Max Audio Effect\\

Then reload Live, or remove and re-add the devices from Max Audio Effect in
the browser.

Thank you for supporting M4L Map Mods.
"""


def render_quick_start(version: str) -> str:
    return f"""M4L Map Mods {version} - Quick Start
{'=' * (30 + len(version))}

GETTING STARTED
---------------
1. Add MultiMapMod or Map8Mod to an audio track (or return track) in Live.
2. Click an empty Map button in the device.
3. Click the parameter you want to control in Live.
4. Repeat for the other slots you want to map.

Mappings follow your tracks when you move or reorder them. If a mapped track
is deleted, the slot clears itself cleanly.

UNMAPPING
---------
A small X appears on mapped slots. Click the X to clear that mapping.

COLLAPSING THE INTERFACE
------------------------
The collapse controls are invisible click areas along the top strip of the
device:

- The area above the Map button / mapping controls toggles the Min/Max and
  Curve detail columns.
- The area above the parameter section collapses the mapping section, leaving
  only the parameter controls visible.

Click the same area again to restore the full interface.

REQUIREMENTS
------------
- Ableton Live with Max for Live.

TROUBLESHOOTING
---------------
- If a device is missing after installing a Pack, check:
  Packs > M4L Map Mods > Max Audio Effect > Control Devices
- If a Pack or device does not load, confirm that Max for Live is available
  in your Live edition and that your Live version supports the Pack.
- If installing manually, make sure the .amxd files are in the Max Audio
  Effect folder of your User Library, then reload Live.
"""


def verify_managed_devices(output: Path) -> tuple[list[tuple[str, str, int]], list[Path]]:
    device_dir = output / DEVICE_SUBDIR
    results: list[tuple[str, str, int]] = []
    expected_paths = {(device_dir / name).resolve() for name in MANAGED_DEVICES}
    for name in MANAGED_DEVICES:
        src = DIST / name
        dst = device_dir / name
        if not src.is_file():
            raise SystemExit(f"Missing built device: {src}")
        if not dst.is_file():
            raise SystemExit(f"Missing staged device: {dst}")
        src_data = src.read_bytes()
        dst_data = dst.read_bytes()
        if src_data != dst_data:
            raise SystemExit(f"Staged device does not match build: {dst}")
        results.append((name, sha256(dst_data), len(dst_data)))
    other_amxd = sorted(
        path for path in output.rglob("*.amxd")
        if path.resolve() not in expected_paths
    )
    return results, other_amxd


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build and stage the M4L Map Mods Ableton Live Project folder "
            "for Live's Create Pack command."
        )
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Staging Project folder (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="Version/tag to show in generated docs (default: latest git tag)",
    )
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip shared tests and deterministic build verification",
    )
    args = parser.parse_args()

    output = args.output.expanduser()
    version = args.tag or latest_git_tag()

    if not args.skip_checks:
        run_check("Running shared tests", [sys.executable, str(ROOT / "tools" / "run_tests.py")])
        run_check(
            "Building devices and verifying determinism",
            [sys.executable, str(ROOT / "tools" / "build_all.py"), "--check"],
        )

    device_dir = output / DEVICE_SUBDIR
    device_dir.mkdir(parents=True, exist_ok=True)

    print(f"==> Staging devices in {device_dir}")
    for name in MANAGED_DEVICES:
        src = DIST / name
        if not src.is_file():
            raise SystemExit(f"Missing built device: {src}")
        dst = device_dir / name
        dst.write_bytes(src.read_bytes())

    readme_path = output / "README.txt"
    quick_start_path = output / "Quick Start.txt"
    readme_path.write_text(render_readme(version), encoding="utf-8")
    quick_start_path.write_text(render_quick_start(version), encoding="utf-8")

    results, other_amxd = verify_managed_devices(output)
    print("    Staged and verified:")
    for name, digest, size in results:
        print(f"      {name}  {digest}  ({size} bytes)")
    print(f"      README.txt")
    print(f"      Quick Start.txt")

    if other_amxd:
        print("    Warning: other .amxd files exist in this project folder and were left untouched:")
        for path in other_amxd:
            print(f"      {path.relative_to(output)}")

    als_files = sorted(output.glob("*.als"))
    project_info = output / "Ableton Project Info"
    print(f"==> Project folder: {output}")
    if als_files:
        print("    Existing Live Set(s) preserved:")
        for path in als_files:
            print(f"      {path.name}")
    else:
        print("    No .als Live Set found in the project root yet.")
    if project_info.is_dir():
        print("    Ableton Project Info found.")
    else:
        print("    Ableton Project Info not found yet (Live creates it when saving a Set).")

    print()
    print("==> Finish in Ableton Live:")
    print("    1. Open the project folder in Live and save your demo Set")
    print("       (e.g. 'M4L Map Mods Demo.als') directly in the project root.")
    print("    2. Make sure both devices are loaded from:")
    print("       Max Audio Effect/Control Devices/")
    print("    3. File > Collect All and Save.")
    print("    4. File > Manage Files > Manage Project > Packing > Create Pack.")
    print(f"    5. Save as 'M4L Map Mods {version}.alp' and test-install it")
    print("       into a separate Third-Party Packs folder.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
