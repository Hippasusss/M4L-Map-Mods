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
relocated path back to the hub, updates the label, and re-emits `id <n>` to the
slot observer. `live.remote~` uses native Persistent Mapping and stays attached
to the persistent parameter id across the reorder.

Legacy/internal `id 0` messages to `live.remote~` (from start-up, bypass/value
changes, and the observer/display path-change chain) are filtered out at all
times, since an internal `id 0` after start-up would otherwise wipe the
natively persistent remote target when a track is dragged. Only the explicit
user Unmap/X path (`obj-14`, driven solely by `p Mapping`'s clear inlet) sends
`id 0` to `live.remote~` to clear the target and its native persistence.

Caveat: label/path refresh depends on Live emitting a change notification for
the `tracks` / `return_tracks` child list when tracks are dragged (the
documented LOM behavior). If a specific Live version omits a notification for a
gesture, there is deliberately no periodic-poll fallback; the native persistent
`live.remote~` target still survives because internal `id 0` clears are blocked
at all times, and the existing bounded retry still covers targets that report
as lost.

## Branches

- `main` — baseline working device state
- `TrackReorder` — `live.remote~` uses native Persistent Mapping so Live keeps
  the target attached across reloads and track reordering; legacy/internal
  `id 0` clears are filtered out at all times, while only the explicit Unmap/X
  path (`obj-14`) can clear the remote target and native persistence. A root
  `live.observer` on `tracks`/`return_tracks` broadcasts track-list changes
  (event-driven, no polling) so labels/registry paths refresh.
- `Recolour` — colour scheme aligned with Ableton's native Max for Live devices
  (Envelope Follower / LFO as references)
