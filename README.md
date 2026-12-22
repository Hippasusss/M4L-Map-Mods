# MultiMapMod — Max for Live device

Working repository for the custom `MultiMapMod.amxd` device (based on Ableton's
MultiMap control device from Max for Live Essentials).

## Layout

- `src/` — embedded JavaScript sources:
  - `MultiMapMod.MappingHub.js`: root persistent mapping registry
  - `MultiMapMod.SlotStore.js`: per-slot target resolution and label formatting
  - `stringFormat.js`: per-slot display text formatter (custom label aware)
- `base/MultiMapMod.before-redesign.amxd` — base device snapshot used by the build
- `tools/build_multimapmod.py` — assembles `dist/MultiMapMod.amxd` from the base
  device and `src/` JavaScript files
- `dist/MultiMapMod.amxd` — built device, copied to Ableton's User Library for use

## Build

```sh
python3 tools/build_multimapmod.py
```

The build reads the base `.amxd`, embeds the three JS files, patches the root and
MapButton patchers (hidden registry pattr, slot metadata handling, label
formatter inlet, device-local send/receive names), and writes
`dist/MultiMapMod.amxd`.

## Deploy

Copy the built device to Ableton's User Library:

```sh
cp dist/MultiMapMod.amxd \
  "$HOME/Music/Ableton/User Library/Max Audio Effect/Control Devices/MultiMapMod.amxd"
```

Then reopen the Live Set or remove/re-add the device from Live's browser.

## Branches

- `main` — baseline working device state
- `TrackReorder` — event-driven recovery of mappings when tracks are reordered
  (no constant polling)
- `Recolour` — colour scheme aligned with Ableton's native Max for Live devices
  (Envelope Follower / LFO as references)
