# MultiMapMod — Max for Live device

Working repository for the custom `MultiMapMod.amxd` device (based on Ableton's
MultiMap control device from Max for Live Essentials).

## Layout

- `src/` — embedded JavaScript sources:
  - `MultiMapMod.MappingHub.js`: root persistent mapping registry
  - `MultiMapMod.SlotStore.js`: per-slot target resolution and label formatting
  - `stringFormat.js`: per-slot display text formatter (custom label aware)
- `base/MultiMapMod.before-redesign.amxd` — base device snapshot used by the build
- `base/UserLayout.json` — user Max-saved layout/parameter/control deletion snapshot
- `base/multimap-unmap.svg` — native Envelope Follower unmap X icon
- `tools/build_multimapmod.py` — assembles `dist/MultiMapMod.amxd` from the base
  device, layout snapshot and `src/` JavaScript files
- `dist/MultiMapMod.amxd` — built device, copied to Ableton's User Library for use
- `tests/test_display_labels.js` — JSC tests for custom mapping labels

## Build

```sh
python3 tools/build_multimapmod.py
```

The build reads the base `.amxd`, embeds the JS files and unmap SVG, applies
the saved layout and styling, patches the root and MapButton patchers, and
writes `dist/MultiMapMod.amxd`. Output is deterministic (fixed metadata
timestamps), so rebuilding without source changes does not create a dirty diff.

## Deploy

Copy the built device to Ableton's User Library:

```sh
cp dist/MultiMapMod.amxd \
  "$HOME/Music/Ableton/User Library/Max Audio Effect/Control Devices/MultiMapMod.amxd"
```

Then reopen the Live Set or remove/re-add the device from Live's browser.

## Map button colours

The Map button's mapped/unmapped state colours are owned by `p Mapping`:
- unassigned: `activebgcolor "LCD Background"` (dark/transparent fill) and
  `activetextcolor "LCD Text / Icon"` (yellow label)
- mapped: `activebgcolor "LCD Text / Icon"` (yellow fill) and
  `activetextcolor "LCD Background"` (dark label)

The MapButton root loadbang only applies state-independent dynamic theme
colours; it does not set `activebgcolor` or `activetextcolor`, so an unassigned
slot never starts with the mapped yellow background before `p Mapping` sends a
state message. The static fallback is transparent (`activebgcolor` clear) with
yellow text and border.

## Track reorder handling

Track reordering is handled event-driven with no polling. The root patcher
watches the Song's `tracks` and `return_tracks` child lists via
`live.path live_set` + `live.observer` (through a `deferlow` out of the
notification context), and broadcasts `---mmmod_tracks` to every slot's
`p Mapping`. Selecting a track (`live.path live_set view selected_track`) also
triggers that broadcast. Each mapped slot debounces it with a 150 ms one-shot
`Task`, resolves its target, writes any relocated path back to the hub,
updates the label, and **forces a non-zero target reassert** even when the
stored path and parameter id are unchanged.

Each `SlotStore` also has a dedicated 6th outlet that sends the resolved
non-zero `id <n>` directly into the same zero-dropping filter that feeds
`live.remote~`'s right inlet. This is separate from the `id <n>` sent to the
slot's `live.observer` right inlet: after a track move the parameter id often
does not change, so relying on `live.observer` to re-emit its `id` property
back through the remote chain is not reliable. The direct reassert is kept off
`p Mapping`'s `obj-40` display/Range~ input because retriggering that chain
changes the Map button's active state/background compared with the Recolour
build.

Legacy/internal `id 0` messages to `live.remote~` (from start-up, bypass/value
changes, and the observer/display path-change chain) are filtered out at all
times, since an internal `id 0` after start-up would otherwise wipe the
natively persistent remote target when a track is dragged. Only the explicit
user Unmap/X path (`obj-14`, driven solely by `p Mapping`'s clear inlet) sends
`id 0` to `live.remote~` to clear the target and its native persistence.

The X Unmap button is a momentary (button-mode) `live.text` unmap icon
(`multimap-unmap.svg`, matching Envelope Follower's native unmap control) that starts hidden
and is shown only while a mapping exists. `p changeButtonStates` mirrors the
mapped state onto it: mapped sends `hidden 0` / `ignoreclick 0` / `active 1`;
unassigned sends `hidden 1` / `ignoreclick 1` / `active 0`, so after one click
X disappears and cannot be clicked again until another mapping is made. Its
icon uses Envelope Follower's yellow border and yellow X with a transparent
interior. Its click (a bang in button mode) goes through a `0` message box
into `p Mapping`'s clear inlet, which clears the hub record and `live.remote~`.
Keeping X in button mode and only sending it visibility/active messages
prevents UI refreshes or a transient observer `id 0` from programmatically
clearing the mapping.

If a mapped target is permanently deleted (for example its track is removed),
the failed track-list resolution starts a short 4 x 250 ms retry and then
clears the slot's hub record, resets the Map button back to its unmapped text
and colours, clears the observer id, and hides the Unmap icon.

Caveat: relocating stored paths/labels still depends on Live emitting a change
notification for the `tracks` / `return_tracks` child list or selected track
when tracks are dragged (the documented LOM behavior). If a specific Live
version omits a notification for a gesture, there is deliberately no
periodic-poll fallback; the existing bounded retry still covers targets that
report as lost, and the explicit `id <n>` reassert path is exercised whenever
any track event or observer confirmation arrives.

## Branches

- `main` — current merged device (Recolour styling/layout + TrackReorder
  event-driven recovery + custom labels + hidden one-click SVG Unmap icon)
- `TrackReorder` — historical branch (merged into `main`)
- `Recolour` — historical branch (merged into `main`)
