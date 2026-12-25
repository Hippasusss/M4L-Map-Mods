# Map8Mod

<p align="center">
  <img src="assets/Map8Mod.png?v=3" alt="Map8Mod" width="636" height="380">
</p>

Map8Mod is an improved version of Ableton Live's Map8 device.

The standard Map8 is buggy when you move or reorder tracks. Mappings can get lost, stop responding, or show the wrong names. Map8Mod fixes that: you can reorder your tracks and your mappings keep working and stay correctly labelled. If you delete a mapped track, the slot clears itself instead of getting stuck.

It also follows Ableton's colour scheme and theme, so it looks at home in Live and matches the look of devices like Envelope Follower.

## What's better

- Mappings survive track reordering and keep controlling the right parameters.
- Clearer mapping labels: track volume shows as `Track Name | Vol`, speaker on as `Track Name | Off`, sends as `Track Name | SndA`, `SndB`, etc., pan as `Track Name | pan`, and device parameters as `Track Name | Parameter` (e.g. `BASS | Frequency`).
- The Unmap button only appears when a mapping exists and clears the mapping in one click.
- Hide/Show controls collapse the Min/Max and Curve columns, or hide the mapping section and show only the parameter values; the layout adapts to each state.
- A cleaner layout with no Bypass row numbers or column titles, and matching Live theme colours.

## Install

Copy `Map8Mod.amxd` from the latest release (or `dist/Map8Mod.amxd` after building) into:

`~/Music/Ableton/User Library/Max Audio Effect/Control Devices/`

Then reload your Live Set, or remove and re-add Map8Mod from **Max Audio Effect > Control Devices** in Live's browser.
