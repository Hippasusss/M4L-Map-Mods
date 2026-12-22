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

## Track reorder handling

Track reordering is handled event-driven with no polling. The root patcher
watches the Song's `tracks` and `return_tracks` child lists via
`live.path live_set` + `live.observer`, and broadcasts `---mmmod_tracks` to
every slot's `p Mapping`. Each mapped slot debounces that broadcast with a
150 ms one-shot `Task`, calls its existing `attemptResolve()` path, writes any
relocated path back to the hub, and re-emits `id <n>` so the slot's observer /
`live.remote~` reattach.

Caveat: recovery depends on Live emitting a change notification for the
`tracks` / `return_tracks` child list when tracks are dragged (the documented
LOM behavior). If a specific Live version omits a notification for a gesture,
there is deliberately no periodic-poll fallback; the existing bounded retry
still covers targets that report as lost.

## Branches

- `main` — baseline working device state
- `TrackReorder` — `live.remote~` uses native Persistent Mapping so Live keeps
  the target attached across reloads and track reordering; the legacy load-time
  `id 0` clears are filtered out for the first 2.2 s so the restored target is
  not wiped. A root `live.observer` on `tracks`/`return_tracks` broadcasts
  track-list changes (event-driven, no polling) so labels/registry paths refresh.
- `Recolour` — colour scheme aligned with Ableton's native Max for Live devices
  (Envelope Follower / LFO as references)
