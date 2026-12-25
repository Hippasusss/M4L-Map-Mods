# M4L Map Mods

<p align="center">
  <a href="https://dannyherbert.gumroad.com/l/m4lmapmod"><strong>Get M4L Map Mods on Gumroad — it's appreciated!</strong></a>
</p>

<p align="center">
  <img src="assets/MMM-and-M8M.png" alt="Map8Mod and MultiMapMod" width="880" height="265">
</p>

Improved Max for Live mapping devices (MultiMap & Map8) for Ableton Live, sharing one tested
mapping resolver and build pipeline. Made to be reliable and look nicer. 


## Install

Get the latest release from the release section on this page (scroll up a wee bit and its on the right).

or get it on Gumroad and send me some cash! (link at top). 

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
- Should be hot-swappable with existin MultiMaps and Map8s.

## Device details

- [MultiMapMod](devices/multimapmod/README.md)
- [Map8Mod](devices/map8mod/README.md)
