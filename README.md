# M4L Map Mods

<p align="center">
  <a href="https://dannyherbert.gumroad.com/l/m4lmapmod"><strong>Get M4L Map Mods on Gumroad — pay what you want — it's appreciated!</strong></a>
</p>

<p align="center">
  <img src="devices/multimapmod/assets/MultimapMod.png?v=3" alt="MultiMapMod" width="300" height="179">
  <img src="devices/map8mod/assets/Map8Mod.png?v=3" alt="Map8Mod" width="300" height="179">
</p>

Improved Max for Live mapping devices for Ableton Live, sharing one tested
mapping resolver and build pipeline:

- **MultiMapMod** — improved MultiMap
- **Map8Mod** — improved Map8

Both devices fix Ableton's stock mapping problems: mappings survive track
reordering, keep controlling the right parameters, and relabel correctly.
Mappings whose target is deleted clear themselves cleanly.

## Download

Grab the latest packaged release from the repository's **Releases** page. Each
release zip contains:

```text
MultiMapMod.amxd
Map8Mod.amxd
README.md
docs/MultiMapMod.md
docs/Map8Mod.md
```

## Install

Copy the `.amxd` files into:

`~/Music/Ableton/User Library/Max Audio Effect/Control Devices/`

Then reload your Live Set, or remove and re-add the device from **Max Audio
Effect > Control Devices** in Live's browser.

## Features

- Mappings survive track reordering and keep controlling the right parameters.
- Clearer mapping labels: `Track Name | Vol`, `Track Name | pan`,
  `Track Name | Off`, `Track Name | SndA`, `Track Name | SndB`, and mapped
  device parameters as `Track Name | Parameter` (e.g. `BASS | Frequency`).
- Hidden one-click Unmap X button appears only when a mapping exists.
- One Map button can be armed at a time, avoiding duplicate remote-control
  conflicts.
- Collapsible mapping sections: hide the Min/Max and Curve detail columns, or
  collapse the whole mapping section to show only the parameter controls, with
  the layout adapting to each state.
- Cleaner layout and matching Live theme colours.

## Repository layout

```text
devices/multimapmod/   MultiMapMod base patcher, layout, docs, image
devices/map8mod/       Map8Mod base patcher, layout, docs, image
shared/src/            Shared slot resolver, hub, and string formatter JS
shared/base/           Shared MapButton layout/routing and unmap SVG
shared/tests/          Shared JavaScriptCore test suites
tools/                 Deterministic device builders, test runner, packager
dist/                  Local build output (generated, ignored by git)
```

## Development

Requires Python 3 and macOS's JavaScriptCore `jsc` (or set `JSC=/path/to/jsc`).

```bash
python3 tools/run_tests.py
python3 tools/build_all.py --check
python3 tools/package_release.py --tag v1.3.1
```

The builders run from the stock base `.amxd` files and regenerate both devices
deterministically, embedding the shared JS/SVG/layout sources. The release zip
uses fixed timestamps so packaging is byte-reproducible too.

GitHub releases are published manually via the `Release` workflow:

```bash
git tag v1.3.1
git push origin v1.3.1
gh workflow run release.yml -f tag=v1.3.1
```

## Device details

- [MultiMapMod](devices/multimapmod/README.md)
- [Map8Mod](devices/map8mod/README.md)
