# MultiMapMod

<p align="center">
  <img src="assets/MultimapMod.png?v=3" alt="MultiMapMod" width="636" height="380">
</p>

MultiMapMod is an improved version of Ableton Live's MultiMap device.

The standard MultiMap is buggy when you move or reorder tracks. Mappings can get lost, stop responding, or show the wrong names. MultiMapMod fixes that: you can reorder your tracks and your mappings keep working and stay correctly labelled. If you delete a mapped track, the slot clears itself instead of getting stuck.

It also follows Ableton's colour scheme and theme, so it looks at home in Live and matches the look of devices like Envelope Follower.

## What's better

- Mappings survive track reordering and keep controlling the right parameters.
- Clearer mapping labels: track volume shows as `Track Name | Vol`, speaker on as `Track Name | Off`, sends as `Track Name | SndA`, `SndB`, etc., pan as `Track Name | pan`, and device parameters as `Track Name | Parameter` (e.g. `BASS | Frequency`).
- The Unmap button only appears when a mapping exists and clears the mapping in one click.
- Hide/Show controls collapse the Min/Max and Curve columns, or hide the mapping section and show only the Input dial; the layout adapts to each state.
- A cleaner layout and matching Live theme colours.

## Install

Copy `MultiMapMod.amxd` from the latest release (or `dist/MultiMapMod.amxd` after building) into:

`~/Music/Ableton/User Library/Max Audio Effect/Control Devices/`

Then reload your Live Set, or remove and re-add MultiMapMod from **Max Audio Effect > Control Devices** in Live's browser.
