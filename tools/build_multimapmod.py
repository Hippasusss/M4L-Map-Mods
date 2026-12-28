#!/usr/bin/env python3
"""Rebuild MultiMapMod.amxd (merged Recolour + TrackReorder device).

Features:
  * persistent, path-aware mapping registry in [pattr mapmods_maps] plus
    device-local ---mapmods_* hub/slot messaging and per-slot resolver JS
  * event-driven track reorder recovery: root live.path/live.observer watches
    tracks/return_tracks (no polling); SlotStore owns target-id routing to
    live.observer/Range~ and live.remote~ (id 0 only on Unmap/X/loss), display
    text and Map-button colours
  * deterministic Range~ target sync: each target min/max reply updates the
    scaling flonums and emits a range-ready pulse that bangs the shared root
    Input live.dial so its restored value is re-emitted through the untouched
    scaler path (no timers or handshake)
  * Envelope Follower-style styling with Live dynamic theme colours, user
    layout/deletions from base/UserLayout.json, native LCD Background panel
    binding, custom mapping labels (Vol/Off/pan/SndA...), hidden one-click
    SVG X unmaps icon, and deterministic reproducible builds (fixed metadata
    timestamps, no unused cover-bpatcher assets)
"""

from __future__ import annotations

import copy
import copy
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path

from build_common import (
    remove_patcher_boxes,
    sha256,
    parse_amxd,
    pad4,
    chunk,
    u32_chunk,
    build_amxd,
    all_ids,
    newobj,
    newmsg,
    inlet_box,
    line,
    cord_set,
    find_p_mapping,
    assert_color,
    set_color,
    top_box,
    find_box_by_text,
    patcher_stats,
    iter_boxes,
    add_details_collapse_ui,
    multimap_collapse_ui_root_layout,
    legacy_pattr_box,
)
from build_mapbutton import (
    load_shared_mapbutton_patcher,
    verify_shared_mapbutton_patcher,
)

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"
DEVICE_DIR = ROOT / "devices" / "multimapmod"
TARGET = ROOT / "dist" / "MultiMapMod.amxd"
BASE = DEVICE_DIR / "base" / "MultiMapMod.before-redesign.amxd"
HUB_JS_PATH = SHARED / "src" / "MappingHub.js"
SLOT_JS_PATH = SHARED / "src" / "SlotStore.js"
FMT_JS_PATH = SHARED / "src" / "stringFormat.js"

HUB_NAME = "MappingHub.js"
SLOT_NAME = "SlotStore.js"
S_HUB = "---mapmods_hub"
S_REPLY = "---mapmods_hub_reply"
S_TRACKS = "---mapmods_tracks"
MAX_LAYOUT_PATH = DEVICE_DIR / "base" / "UserLayout.json"
UNMAP_SVG_PATH = SHARED / "base" / "multimap-unmap.svg"
MAPBUTTON_FALLBACK = "0.614173"

MAP_INSTANCES = [
    ("obj-16", 1),
    ("obj-5", 2),
    ("obj-8", 3),
    ("obj-3", 4),
    ("obj-10", 5),
    ("obj-11", 6),
    ("obj-12", 7),
    ("obj-13", 8),
]
MAP_BY_SLOT = {slot: bid for bid, slot in MAP_INSTANCES}
CURVE_BY_SLOT = {
    1: "obj-146", 2: "obj-31", 3: "obj-32", 4: "obj-34",
    5: "obj-36", 6: "obj-38", 7: "obj-40", 8: "obj-42",
}
PCURVE_BY_SLOT = {
    1: "obj-72", 2: "obj-29", 3: "obj-33", 4: "obj-35",
    5: "obj-37", 6: "obj-39", 7: "obj-41", 8: "obj-43",
}
LOADMESS_BY_SLOT = {
    1: "obj-294", 2: "obj-295", 3: "obj-296", 4: "obj-297",
    5: "obj-298", 6: "obj-299", 7: "obj-300", 8: "obj-301",
}
GROUP_MEMBER_MAPS = {
    "curve": CURVE_BY_SLOT,
    "pcurve": PCURVE_BY_SLOT,
    "loadmess": LOADMESS_BY_SLOT,
    "mapbutton": MAP_BY_SLOT,
}
GROUP_MEMBER_ORDER = ("curve", "pcurve", "loadmess", "mapbutton")
PLOOKS_ROOT_IDS = [f"obj-{i}" for i in range(44, 52)]
OLD_LAYOUT_DELETED = [
    "obj-14", "obj-30", "obj-54", "obj-55", "obj-56", "obj-57", "obj-58",
    "obj-59", "obj-60", "obj-69", "obj-70", "obj-71", "obj-73", "obj-74",
    "obj-75", "obj-76", "obj-77", "obj-80", "obj-15", "obj-28", "obj-90",
    "obj-92",
]
BACKGROUND_BOXES = [
    "obj-9", "obj-17", "obj-18", "obj-19", "obj-20", "obj-21", "obj-22",
    "obj-23", "obj-25",
]
COLLAPSE_WIDE_BOXES = [
    "obj-52", "obj-61", "obj-62", "obj-64", "obj-65", "obj-68", "obj-78",
    "obj-81", "obj-164", "obj-173", "obj-175", "obj-178", "obj-179",
    "obj-181", "obj-182",
]
LEGACY_DELAY_IDS = ["obj-26"]
LEGACY_REFRESH_ROOT = ["obj-280"]
ROOT_DELETE_IDS = set(
    OLD_LAYOUT_DELETED + BACKGROUND_BOXES + COLLAPSE_WIDE_BOXES
    + LEGACY_DELAY_IDS + LEGACY_REFRESH_ROOT + PLOOKS_ROOT_IDS
    + ["obj-6", "obj-66"]
)
# Legacy boxes with these ids are deleted first, then rebuilt as the
# intentional wireless input-feedback pair (s/r inputfeedback).
INPUT_FEEDBACK_IDS = {"obj-9", "obj-14"}

NUMBOX_THEME_EXPRESSIONS = {
    "activeslidercolor": "themecolor.live_control_fg",
    "activetricolor": "themecolor.live_control_fg",
    "activetricolor2": "themecolor.live_control_fg",
    "bordercolor": "themecolor.live_control_fg",
    "focusbordercolor": "themecolor.live_control_fg",
    "textcolor": "themecolor.live_control_fg",
    "tricolor2": "themecolor.live_control_fg",
}
DIAL_THEME_EXPRESSIONS = {
    "textcolor": "themecolor.live_control_fg",
    "activedialcolor": "themecolor.live_lcd_control_fg_alt",
    "activeneedlecolor": "themecolor.live_lcd_control_fg_alt",
    "needlecolor": "themecolor.live_control_fg",
    "tricolor": "themecolor.live_lcd_control_fg_alt",
    "tribordercolor": "themecolor.live_lcd_control_fg_alt",
    "panelcolor": "themecolor.live_lcd_bg",
    "bordercolor": "themecolor.live_control_fg",
    "focusbordercolor": "themecolor.live_lcd_control_fg_alt",
}
GROUP_PANEL_TEMPLATE = {
    "angle": 270.0,
    "bgcolor": [0.9450980392156862, 0.6039215686274509, 0.6039215686274509, 0.09803921568627452],
    "bordercolor": [0.0, 0.0, 0.0, 1.0],
    "maxclass": "panel",
    "mode": 0,
    "numinlets": 1,
    "numoutlets": 0,
    "proportion": 0.39,
    "saved_attribute_attributes": {"bgfillcolor": {"expression": ""}},
}

# =============================================================================
# Native palette (sampled from factory Envelope Follower / LFO / mapping UI)
# =============================================================================
# Darker panels / patch canvases: black, per explicit user request.
BLACK = [0.094118, 0.094118, 0.094118, 1.0]  # rgb(24,24,24)
BLACK_20 = [0.094118, 0.094118, 0.094118, 0.2]  # live.dial panelcolor
# Yellow Map accent from the Live 12 factory mapping UI used by Envelope
# Follower/LFO: liveui.map.maxpat + media/multimap-*.svg (#FFB532).
YELLOW = [0.956863, 0.694118, 0.4, 1.0]  # rgb(244,177,102)
# Native EF/LFO control accent (dial / curve numboxes), intentionally kept.
CYAN_OLD = [0.278431, 0.839216, 1.0, 1.0]  # legacy #47D6FF
CYAN = [0.345098, 0.752941, 0.823529, 1.0]  # rgb(88,192,210)
# Neutral transparent (replaces legacy blue/grey-tinted alpha-0 colours).
CLEAR = [0.0, 0.0, 0.0, 0.0]
# Native EF/LFO live.* text/border opacity levels.
WHITE_60 = [1.0, 1.0, 1.0, 0.6]
WHITE_40 = [1.0, 1.0, 1.0, 0.4]
WHITE_20 = [1.0, 1.0, 1.0, 0.2]
DARK_TEXT = [0.0, 0.0, 0.0, 1.0]  # text on yellow (EF Map label)
MUTED_GREY = [0.556863, 0.556863, 0.556863, 1.0]  # native numbox tricolor2
NEEDLE_GREY = [0.321569, 0.321569, 0.321569, 0.6]  # LFO dial needle
YELLOW_CORD = [0.956863, 0.694118, 0.4, 0.9]
CYAN_CORD = [0.345098, 0.752941, 0.823529, 0.9]

# Native colour-message payloads (Max message boxes take space-separated floats).
MSG_YELLOW_1 = "0.956863 0.694118 0.4 1."
MSG_YELLOW_05 = "0.956863 0.694118 0.4 0.5"
MSG_YELLOW_0 = "0.956863 0.694118 0.4 0."
MSG_BLACK = "0. 0. 0. 1."
# Native Live UI panel fallback for dynamic theme color "LCD Background"
# (same static value used by liveui.multimap.maxpat's panel).
LCD_BG_FALLBACK = [0.156862745098039, 0.156862745098039, 0.156862745098039, 1.0]
















class IdAlloc:
    def __init__(self, existing):
        nums = [int(m.group(1)) for m in (re.match(r"obj-(\d+)$", x) for x in existing) if m]
        self.n = max(nums + [0]) + 1

    def take(self):
        v = f"obj-{self.n}"
        self.n += 1
        return v














def set_color_expression(box, attr, expression):
    attrs = box.setdefault("saved_attribute_attributes", {})
    entry = attrs.get(attr)
    if isinstance(entry, dict):
        entry["expression"] = expression
    else:
        attrs[attr] = {"expression": expression}


def color_expressions(box):
    out = {}
    for key, value in box.get("saved_attribute_attributes", {}).items():
        if key == "valueof":
            continue
        if isinstance(value, dict) and value.get("expression"):
            out[key] = value["expression"]
    return out




# =============================================================================
# Native palette helpers
# =============================================================================














def recolour_comments(patcher):
    """Give every comment an explicit readable white-60 colour on the dark UI."""
    for _, box in iter_boxes(patcher):
        if box.get("maxclass") == "comment":
            box["textcolor"] = list(WHITE_60)


def blacken_nested_patchers(patcher):
    """Paint every nested (subpatcher / bpatcher) patch canvas black."""
    for _, box in iter_boxes(patcher):
        if "patcher" in box:
            box["patcher"]["bgcolor"] = list(BLACK)


def apply_user_layout(rp):
    """Apply the saved presentation/patching layout, root attrs and params."""
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    for bid, rect in layout["presentation_rects"].items():
        box = top_box(rp, bid)
        assert "presentation_rect" in box, bid
        box["presentation_rect"] = list(rect)
    for bid, rect in layout["patching_rects"].items():
        box = top_box(rp, bid)
        assert "patching_rect" in box, bid
        box["patching_rect"] = list(rect)
    for bid, attrs in layout.get("box_attrs", {}).items():
        box = top_box(rp, bid)
        for key, value in attrs.items():
            if key in ("patching_rect", "presentation_rect"):
                continue
            box[key] = copy.deepcopy(value)
    for key in layout.get("remove_root_attrs", []):
        rp.pop(key, None)
    for key, value in layout.get("root_attrs", {}).items():
        rp[key] = copy.deepcopy(value)
    rp["parameters"] = copy.deepcopy(layout["parameters"])

    # Clear stale base/previous cord routing, then apply the user's saved
    # midpoints/order so hand-routed patch cords survive a rebuild.
    for ln in rp.get("lines", []):
        pl = ln["patchline"]
        pl.pop("midpoints", None)
        pl.pop("order", None)
        pl.pop("color", None)
    routing = layout.get("line_routing", {})
    if routing:
        lines_by_key = {}
        for ln in rp.get("lines", []):
            pl = ln["patchline"]
            key = (
                f"{pl['source'][0]}:{pl['source'][1]}->"
                f"{pl['destination'][0]}:{pl['destination'][1]}"
            )
            assert key not in lines_by_key, key
            lines_by_key[key] = pl
        missing = sorted(set(routing) - set(lines_by_key))
        assert not missing, missing
        for key, attrs in routing.items():
            pl = lines_by_key[key]
            if "midpoints" in attrs:
                pl["midpoints"] = copy.deepcopy(attrs["midpoints"])
            if "order" in attrs:
                pl["order"] = attrs["order"]
            if "color" in attrs:
                pl["color"] = copy.deepcopy(attrs["color"])


def add_group_panels(rp, alloc, allocated):
    """Add the eight 4x2 edit-mode group panels behind the slot controls."""
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    group_rects = layout["group_panel_rects"]
    assert sorted(group_rects) == [str(i) for i in range(1, 9)]
    panel_ids = {}
    for slot in range(1, 9):
        panel_id = alloc.take()
        allocated.append(panel_id)
        panel = copy.deepcopy(GROUP_PANEL_TEMPLATE)
        panel["id"] = panel_id
        panel["patching_rect"] = list(group_rects[str(slot)])
        rp["boxes"].append({"box": panel})
        panel_ids[slot] = panel_id
    return panel_ids


def recolour_root(rp):
    """Apply the rgb(54,54,54) / black / yellow (EF/LFO) palette to the root patcher."""
    stats_before = patcher_stats(rp)
    assert "bgcolor" not in rp

    # User layout: grey background panel obj-6 is deleted; the remaining black
    # panel (obj-7) sits behind the map buttons with a dynamic LCD Background
    # fill matching the user's saved copy.
    assert all(h["box"]["id"] != "obj-6" for h in rp["boxes"])
    panel = top_box(rp, "obj-7")
    assert panel["maxclass"] == "panel"
    assert_color(panel.get("bgcolor"), [0.094118, 0.117647, 0.137255, 1.0])
    # Native Live panel dynamic-colour binding (as in liveui.multimap): the
    # panel's fill attribute is bgfillcolor, bound to Max/Live's dynamic LCD
    # Background theme colour, with a non-black LCD Background fallback.
    panel["bgcolor"] = list(LCD_BG_FALLBACK)
    panel["saved_attribute_attributes"] = {
        "bgfillcolor": {"expression": "themecolor.live_lcd_bg"},
    }
    set_color(
        panel,
        "bordercolor",
        CLEAR,
        old=[0.0, 0.019608, 0.078431, 0.0],
    )

    # Curve numboxes: native EF/LFO white borders/text, cyan active track.
    curve_numboxes = [
        h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    assert len(curve_numboxes) == 8, len(curve_numboxes)
    for box in curve_numboxes:
        assert box.get("varname", "").startswith(("Curve", "mapmods_curve_")), box.get("varname")
        set_color(box, "activebgcolor", CLEAR, old=[0.0, 0.0, 0.0, 0.0])
        set_color(box, "activetricolor", CYAN, old=MUTED_GREY)
        set_color(box, "activetricolor2", CYAN, old=CYAN_OLD)
        set_color(box, "activeslidercolor", CYAN, old=CYAN_OLD)
        set_color(box, "tricolor2", MUTED_GREY, old=MUTED_GREY)
        set_color(
            box,
            "bordercolor",
            WHITE_20,
            old=[0.270588, 0.290196, 0.309804, 1.0],
        )
        set_color(
            box,
            "focusbordercolor",
            WHITE_20,
            old=[0.27451, 0.294118, 0.309804, 1.0],
        )
        set_color(box, "textcolor", WHITE_60, old=[1.0, 1.0, 1.0, 0.5])

    # Input dial: native EF/LFO cyan active arc, LFO needle grey, white 0.6 label.
    dial = top_box(rp, "obj-4")
    assert dial["maxclass"] == "live.dial" and dial.get("varname") == "Input"
    set_color(dial, "activedialcolor", CYAN, old=CYAN_OLD)
    set_color(dial, "activeneedlecolor", WHITE_40, old=WHITE_40)
    set_color(dial, "needlecolor", NEEDLE_GREY, old=[0.4, 0.4, 0.4, 0.6])
    set_color(dial, "bordercolor", WHITE_20, old=WHITE_20)
    set_color(dial, "focusbordercolor", WHITE_20, old=WHITE_20)
    set_color(dial, "textcolor", WHITE_60, old=WHITE_60)
    set_color(dial, "panelcolor", BLACK_20, old=[0.0, 0.0, 0.0, 0.2])
    set_color(dial, "tricolor", CYAN, old=CYAN_OLD)
    set_color(dial, "tribordercolor", CYAN, old=CYAN_OLD)

    recolour_comments(rp)
    blacken_nested_patchers(rp)

    assert patcher_stats(rp) == stats_before


DYN_YELLOW = '"LCD Text / Icon"'
DYN_BLUE = '"LCD Text / Icon Variant"'
DYN_DARK = '"LCD Background"'
DYN_TEXT = '"Text / Icon"'
DYN_TEXT_BG = '"Text Background"'
DYN_INACTIVE = '"LCD Text / Icon (Inactive)"'


def apply_theme_dynamic_root(rp):
    """Bind controls directly to native Live dynamic theme expressions."""
    curve_boxes = [
        h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    assert len(curve_boxes) == 8, len(curve_boxes)
    for box in curve_boxes:
        box["activebgcolor"] = list(CLEAR)
        box.get("saved_attribute_attributes", {}).pop("activebgcolor", None)
        for attr, expression in NUMBOX_THEME_EXPRESSIONS.items():
            set_color_expression(box, attr, expression)
    dial = top_box(rp, "obj-4")
    assert dial["maxclass"] == "live.dial" and dial.get("varname") == "Input"
    for attr, expression in DIAL_THEME_EXPRESSIONS.items():
        set_color_expression(dial, attr, expression)
    assert "bgcolor" not in rp


def finalize_user_layout(rp, expected_parameters=None):
    """Keep the user panel last (behind controls) and verify saved layout."""
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))

    panel_holder = next(h for h in rp["boxes"] if h["box"]["id"] == "obj-7")
    rp["boxes"] = [h for h in rp["boxes"] if h["box"]["id"] != "obj-7"] + [panel_holder]
    panel = top_box(rp, "obj-7")
    assert panel.get("background") == 1
    assert panel.get("rounded") == layout["box_attrs"]["obj-7"]["rounded"]
    assert panel.get("saved_attribute_attributes", {}).get("bgfillcolor", {}).get("expression") == "themecolor.live_lcd_bg"
    assert_color(panel.get("bgcolor"), LCD_BG_FALLBACK)

    for bid, rect in layout["presentation_rects"].items():
        assert top_box(rp, bid)["presentation_rect"] == rect, bid
    for bid, rect in layout["patching_rects"].items():
        assert top_box(rp, bid)["patching_rect"] == rect, (bid, top_box(rp, bid)["patching_rect"], rect)
    for key, value in layout.get("root_attrs", {}).items():
        assert rp.get(key) == value, key
    for key in layout.get("remove_root_attrs", []):
        assert key not in rp, key
    if expected_parameters is None:
        expected_parameters = layout["parameters"]
    assert rp["parameters"] == expected_parameters
    assert rp["boxes"][-1]["box"]["id"] == "obj-7"

    routing = layout.get("line_routing", {})
    lines_by_key = {}
    for l in rp["lines"]:
        pl = l["patchline"]
        key = (
            f"{pl['source'][0]}:{pl['source'][1]}->"
            f"{pl['destination'][0]}:{pl['destination'][1]}"
        )
        lines_by_key[key] = pl
    for key, attrs in routing.items():
        pl = lines_by_key[key]
        if "midpoints" in attrs:
            assert pl.get("midpoints") == attrs["midpoints"], (key, "midpoints")
        else:
            assert "midpoints" not in pl, (key, "stale midpoints")
        if "order" in attrs:
            assert pl.get("order") == attrs["order"], (key, "order")
        else:
            assert "order" not in pl, (key, "stale order")
        if "color" in attrs:
            assert pl.get("color") == attrs["color"], (key, "color")
        else:
            assert "color" not in pl, (key, "stale color")

    remaining = {h["box"]["id"] for h in rp["boxes"]}
    for l in rp["lines"]:
        pl = l["patchline"]
        assert pl["source"][0] in remaining, pl
        assert pl["destination"][0] in remaining, pl


def main() -> int:
    old_bytes = BASE.read_bytes()
    old_hash = sha256(old_bytes)
    print(f"base: {BASE} ({len(old_bytes)} bytes, sha256={old_hash})")

    hub_js = HUB_JS_PATH.read_bytes()
    slot_js = SLOT_JS_PATH.read_bytes()
    fmt_js = FMT_JS_PATH.read_bytes()
    unmap_svg = UNMAP_SVG_PATH.read_bytes()

    header, entries = parse_amxd(old_bytes)
    fixed_mdat = entries[0]["mdat"]
    old_names = [e["name"] for e in entries]
    assert old_names == [
        "MultiMapMod.amxd",
        "MultiMapMod.MapButton.maxpat",
        "stringFormat.js",
        "ArrowOn.svg",
        "ArrowOff.svg",
    ], old_names
    old_root_obj = json.loads(entries[0]["payload"].rstrip(b"\0").decode("utf-8"))
    root = copy.deepcopy(old_root_obj)

    # =====================================================================
    # ROOT
    # =====================================================================
    rp = root["patcher"]
    root_alloc = IdAlloc(all_ids(old_root_obj))
    ids_allocated = []

    # Remove legacy background/collapse/refresh/delay/p-looks/loadbang-colour
    # boxes immediately (same cleanup as Map8Mod).
    remove_patcher_boxes(rp, ROOT_DELETE_IDS)

    # dependency cache: describe the new JS files and remove obsolete cover
    # bpatcher arrow assets (the cover bpatcher was deleted by the user).
    dep_cache = rp["dependency_cache"]
    dep_cache[:] = [
        d for d in dep_cache if d["name"] not in ("ArrowOn.svg", "ArrowOff.svg")
    ]
    assert [d["name"] for d in dep_cache][:2] == ["MultiMapMod.MapButton.maxpat", "stringFormat.js"]
    assert all(d["name"] not in (HUB_NAME, SLOT_NAME) for d in dep_cache)
    dep_cache.insert(2, {"name": HUB_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})
    dep_cache.insert(3, {"name": SLOT_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})
    dep_cache.append({"name": "multimap-unmap.svg", "bootpath": "", "type": "svg ", "implicit": 1})
    media = rp.setdefault("project", {}).setdefault("contents", {}).setdefault("media", {})
    media.pop("ArrowOn.svg", None)
    media.pop("ArrowOff.svg", None)
    media["multimap-unmap.svg"] = {"kind": "vectorimagefile", "local": 1}

    # new root objects
    pr_id = root_alloc.take(); ids_allocated.append(pr_id)
    hub_id = root_alloc.take(); ids_allocated.append(hub_id)
    r_hub_id = root_alloc.take(); ids_allocated.append(r_hub_id)
    pre_id = root_alloc.take(); ids_allocated.append(pre_id)
    s_reply_id = root_alloc.take(); ids_allocated.append(s_reply_id)
    d250_id = root_alloc.take(); ids_allocated.append(d250_id)
    lp_tracks_id = root_alloc.take(); ids_allocated.append(lp_tracks_id)
    root_alloc.take()  # keep stable root IDs; selected-track observer removed
    d_path_id = root_alloc.take(); ids_allocated.append(d_path_id)
    obs_tracks_id = root_alloc.take(); ids_allocated.append(obs_tracks_id)
    obs_return_id = root_alloc.take(); ids_allocated.append(obs_return_id)
    t_tracks_id = root_alloc.take(); ids_allocated.append(t_tracks_id)
    s_tracks_id = root_alloc.take(); ids_allocated.append(s_tracks_id)

    pattr_box = {
        "box": {
            "fontname": "Arial Bold",
            "fontsize": 10.0,
            "id": pr_id,
            "maxclass": "newobj",
            "numinlets": 1,
            "numoutlets": 3,
            "outlettype": ["", "", ""],
            "patching_rect": [330.0, 236.0, 180.0, 20.0],
            "restore": ["MAPMODS1:%7B%7D"],
            "saved_attribute_attributes": {
                "valueof": {
                    "parameter_mmin": 0.0,
                    "parameter_type": 3,
                    "parameter_initial_enable": 0,
                    "parameter_shortname": "mapmods_maps",
                    "parameter_invisible": 1,
                    "parameter_modmax": 127.0,
                    "parameter_annotation_name": "",
                    "parameter_longname": "mapmods_maps",
                    "parameter_modmin": 0.0,
                    "parameter_linknames": 0,
                    "parameter_modmode": 0,
                    "parameter_info": "",
                    "parameter_order": 0,
                    "parameter_units": "",
                    "parameter_speedlim": 0.0,
                    "parameter_steps": 0,
                    "parameter_exponent": 1.0,
                    "parameter_unitstyle": 10,
                    "parameter_mmax": 127.0,
                }
            },
            "saved_object_attributes": {"parameter_enable": 1},
            "style": "",
            "text": "pattr mapmods_maps @invisible 1 @thru 1 @autorestore 0",
            "varname": "mapmods_maps",
        }
    }
    hub_box = newobj(hub_id, f"js {HUB_NAME}", [540.0, 236.0, 210.0, 20.0], 1, 2, ["", ""])
    r_hub_box = newobj(r_hub_id, f"r {S_HUB}", [330.0, 192.0, 140.0, 20.0])
    pre_box = newobj(pre_id, "prepend map_state", [540.0, 192.0, 150.0, 20.0])
    s_reply_box = newobj(s_reply_id, f"s {S_REPLY}", [540.0, 280.0, 160.0, 20.0])
    d250_box = newobj(d250_id, "delay 250", [94.0, 312.0, 64.0, 20.0])
    lp_tracks_box = newobj(lp_tracks_id, "live.path live_set", [330.0, 360.0, 130.0, 20.0], 1, 3, ["", "", ""])
    d_path_box = newobj(d_path_id, "deferlow", [430.0, 330.0, 52.0, 20.0])
    obs_tracks_box = newobj(obs_tracks_id, "live.observer tracks", [500.0, 330.0, 150.0, 20.0], 2, 2, ["", ""])
    obs_return_box = newobj(obs_return_id, "live.observer return_tracks", [500.0, 362.0, 180.0, 20.0], 2, 2, ["", ""])
    t_tracks_box = newobj(t_tracks_id, "t b", [720.0, 346.0, 32.0, 20.0], 1, 1, ["bang"])
    s_tracks_box = newobj(s_tracks_id, f"s {S_TRACKS}", [780.0, 346.0, 160.0, 20.0])

    rp["boxes"].extend(
        [
            pattr_box,
            hub_box,
            r_hub_box,
            pre_box,
            s_reply_box,
            d250_box,
            lp_tracks_box,
            d_path_box,
            obs_tracks_box,
            obs_return_box,
            t_tracks_box,
            s_tracks_box,
        ]
    )
    rp["lines"].extend(
        [
            line(r_hub_id, 0, hub_id, 0),
            line(pre_id, 0, hub_id, 0),
            line(pr_id, 0, pre_id, 0),
            line(hub_id, 0, pr_id, 0),
            line(hub_id, 1, s_reply_id, 0),
            line("obj-27", 0, d250_id, 0),
            # After live.thisdevice + 250 ms, enable the hub (replaying
            # cached state) and bang pattr through a native Max cord so the
            # registry is requested even if pattr did not emit during patcher
            # load. Either order is safe: the hub caches while disabled and
            # dedupes replay.
            line(d250_id, 0, hub_id, 0),
            line(d250_id, 0, pr_id, 0),
            # Event-driven track-list observation (no polling): live.path sends
            # the Song id to both observers (deferred out of the notification
            # context); any tracks/return_tracks change is reduced to a bang
            # and broadcast device-locally to every slot.
            line(lp_tracks_id, 1, d_path_id, 0),
            line(d_path_id, 0, obs_tracks_id, 1),
            line(d_path_id, 0, obs_return_id, 1),
            line(obs_tracks_id, 0, t_tracks_id, 0),
            line(obs_return_id, 0, t_tracks_id, 0),
            line(t_tracks_id, 0, s_tracks_id, 0),
        ]
    )

    # MapButton bpatcher instances: after cleanup they have 2 inlets
    # (signal, slot index) and no outlets (the old colour-message bus to
    # Curve numboxes is gone; those numboxes use native theme expressions).
    bp_ids = {bid for bid, _ in MAP_INSTANCES}
    kept_lines = []
    removed_bp_sources = 0
    for ln in rp["lines"]:
        pl = ln["patchline"]
        if pl["source"][0] in bp_ids:
            assert pl["source"][1] == 3, (pl["source"], pl)
            removed_bp_sources += 1
            continue
        if pl["destination"][0] in bp_ids:
            assert pl["destination"][1] == 0, (pl["destination"], pl)
        kept_lines.append(ln)
    rp["lines"] = kept_lines
    assert removed_bp_sources == len(MAP_INSTANCES), removed_bp_sources

    root_boxes_by_id = {h["box"]["id"]: h["box"] for h in rp["boxes"]}
    for bid, n in MAP_INSTANCES:
        bx = root_boxes_by_id[bid]
        assert bx.get("maxclass") == "bpatcher", bid
        assert bx.get("varname", "").startswith("M4L.MapButtonMultiSingle"), (bid, bx.get("varname"))
        assert bx.get("numinlets") == 3, (bid, bx.get("numinlets"))
        bx["numinlets"] = 2
        bx["numoutlets"] = 1
        bx["outlettype"] = [""]
        bx["varname"] = f"mapmods_map_{n}"
        lm_id = root_alloc.take(); ids_allocated.append(lm_id)
        lm = newobj(lm_id, f"loadmess setindex {n}", [940.0, 520.0 + n * 26.0, 120.0, 20.0])
        rp["boxes"].append(lm)
        rp["lines"].append(line(lm_id, 0, bid, 1))
    # Range~ range-ready pulses travel over the wireless inputfeedback pair
    # to the shared Input dial (restored from the user's Max layout below).
    feedback_r = newobj(
        "obj-14", "r inputfeedback",
        [30.6239060435295, -33.0, 83.0, 20.0], 0, 1, [""],
    )
    feedback_s = newobj(
        "obj-9", "s inputfeedback",
        [31.62390604352951, 505.0, 85.0, 20.0], 1, 0, [],
    )
    rp["boxes"].extend([feedback_r, feedback_s])
    rp["lines"].append(line("obj-14", 0, "obj-4", 0))
    for bid, _ in MAP_INSTANCES:
        rp["lines"].append(line(bid, 0, "obj-9", 0))

    # apply presentation + new patching layout, then add group panels
    apply_user_layout(rp)
    expected_parameters = copy.deepcopy(rp["parameters"])
    group_panel_ids = add_group_panels(rp, root_alloc, ids_allocated)
    # Clean scripting names for curve controls moved by the layout subpatcher;
    # their user-visible parameter names remain unchanged in parameter metadata.
    for slot, bid in CURVE_BY_SLOT.items():
        curve_box = top_box(rp, bid)
        assert curve_box.get("maxclass") == "live.numbox", (slot, bid)
        assert curve_box.get("varname", "").startswith("Curve"), (
            slot, bid, curve_box.get("varname"),
        )
        curve_box["varname"] = f"mapmods_curve_{slot}"
    panel_rect_expanded = list(top_box(rp, "obj-7")["presentation_rect"])
    panel_rect_collapsed = [
        panel_rect_expanded[0], panel_rect_expanded[1],
        183.0 - panel_rect_expanded[0], panel_rect_expanded[3],
    ]
    compact_layout = json.loads(
        MAX_LAYOUT_PATH.read_text(encoding="utf-8")
    )["compact_layout"]
    compact_rects = {
        bid: list(rect)
        for bid, rect in compact_layout["presentation_rects"].items()
    }
    expected_compact_ids = (
        {"obj-4"}
        | set(CURVE_BY_SLOT.values())
        | {bid for bid, _slot in MAP_INSTANCES}
    )
    assert set(compact_rects) == expected_compact_ids, (
        sorted(set(compact_rects) ^ expected_compact_ids)
    )
    panel_rect_compact_expanded = list(compact_layout["panel"])
    panel_rect_compact_collapsed = [
        panel_rect_compact_expanded[0], panel_rect_compact_expanded[1],
        panel_rect_collapsed[2], panel_rect_collapsed[3],
    ]
    details_toggle_rect = [
        72.00000321865082, -0.4285714477300644,
        91.71428981423378, 14.428572073578835,
    ]
    map_toggle_rect = [
        2.857142984867096, -0.2857142984867096,
        67.14286014437675, 14.28571492433548,
    ]
    collapse_ids = add_details_collapse_ui(
        rp, root_alloc, ids_allocated,
        live_this_id=None,
        panel_id="obj-7",
        panel_expanded=panel_rect_expanded,
        panel_collapsed=panel_rect_collapsed,
        panel_compact_expanded=panel_rect_compact_expanded,
        panel_compact_collapsed=panel_rect_compact_collapsed,
        device_width_expanded=312,
        device_width_collapsed=184,
        device_width_compact=100,
        compact_rects=compact_rects,
        details_toggle_presentation_rect=details_toggle_rect,
        details_toggle_compact_rect=list(compact_layout["details_toggle"]),
        map_toggle_presentation_rect=map_toggle_rect,
        map_toggle_compact_rect=list(compact_layout["map_toggle"]),
        patching_rects=multimap_collapse_ui_root_layout(),
        layout_mode="mirror",
    )

    # Legacy pre-v1.0 registry parameter; keeps old mmmod_maps state readable
    # and is written in parallel when the hub saves converted state.
    legacy_pattr_id = root_alloc.take(); ids_allocated.append(legacy_pattr_id)
    legacy_pre_id = root_alloc.take(); ids_allocated.append(legacy_pre_id)
    legacy_pattr = legacy_pattr_box(
        legacy_pattr_id, "mmmod_maps", "MMMOD1:",
        [462.0, 92.0, 289.0, 20.0],
    )
    legacy_pre = newobj(
        legacy_pre_id, "prepend map_legacy_state",
        [462.0, 118.0, 160.0, 20.0],
    )
    rp["boxes"].extend([legacy_pattr, legacy_pre])
    rp["lines"].extend([
        line(legacy_pattr_id, 0, legacy_pre_id, 0),
        line(legacy_pre_id, 0, hub_id, 0),
        line(d250_id, 0, legacy_pattr_id, 0),
        line(hub_id, 0, legacy_pattr_id, 0),
    ])
    expected_parameters[legacy_pattr_id] = ["mmmod_maps", "mmmod_maps", 0]
    rp["parameters"][legacy_pattr_id] = ["mmmod_maps", "mmmod_maps", 0]

    # sanity on root expected wires
    root_cords = cord_set(rp["lines"])
    for required in [
        ((r_hub_id, 0), (hub_id, 0)),
        ((pre_id, 0), (hub_id, 0)),
        ((pr_id, 0), (pre_id, 0)),
        ((hub_id, 0), (pr_id, 0)),
        ((hub_id, 1), (s_reply_id, 0)),
        (("obj-27", 0), (d250_id, 0)),
        ((d250_id, 0), (hub_id, 0)),
        ((d250_id, 0), (pr_id, 0)),
        ((d250_id, 0), (legacy_pattr_id, 0)),
        ((legacy_pattr_id, 0), (legacy_pre_id, 0)),
        ((legacy_pre_id, 0), (hub_id, 0)),
        ((hub_id, 0), (legacy_pattr_id, 0)),
        ((lp_tracks_id, 1), (d_path_id, 0)),
        ((d_path_id, 0), (obs_tracks_id, 1)),
        ((d_path_id, 0), (obs_return_id, 1)),
        ((obs_tracks_id, 0), (t_tracks_id, 0)),
        ((obs_return_id, 0), (t_tracks_id, 0)),
        ((t_tracks_id, 0), (s_tracks_id, 0)),
    ]:
        assert required in root_cords, required
    for bid, n in MAP_INSTANCES:
        assert any(c[1] == (bid, 1) for c in root_cords), bid

    # =====================================================================
    # MAPBUTTON: shared canonical patcher
    # =====================================================================
    mb = load_shared_mapbutton_patcher(MAPBUTTON_FALLBACK)
    mp = mb["patcher"]

    # =====================================================================
    # NATIVE ABLETON RECOLOUR (root styling attributes only)
    # =====================================================================
    recolour_root(rp)
    apply_theme_dynamic_root(rp)
    finalize_user_layout(rp, expected_parameters)

    # =====================================================================
    # SERIALIZE + REBUILD CONTAINER
    # =====================================================================
    root_text = json.dumps(root, ensure_ascii=False, indent="\t") + "\n"
    root_payload = root_text.encode("utf-8") + b"\0"
    mb_text = json.dumps(mb, ensure_ascii=False, indent="\t") + "\n"
    mb_payload = mb_text.encode("utf-8")

    new_entries = []
    for e in entries:
        if e["name"] == "MultiMapMod.amxd":
            ne = dict(e); ne["payload"] = root_payload; new_entries.append(ne)
        elif e["name"] == "MultiMapMod.MapButton.maxpat":
            ne = dict(e); ne["payload"] = mb_payload; new_entries.append(ne)
        elif e["name"] == "stringFormat.js":
            ne = dict(e); ne["payload"] = fmt_js; ne["sz32"] = len(fmt_js); new_entries.append(ne)
            new_entries.append({"name": HUB_NAME, "type": "TEXT", "payload": hub_js, "vers": 0, "flag": 0, "mdat": fixed_mdat})
            new_entries.append({"name": SLOT_NAME, "type": "TEXT", "payload": slot_js, "vers": 0, "flag": 0, "mdat": fixed_mdat})
        elif e["name"] in ("ArrowOn.svg", "ArrowOff.svg"):
            continue
        else:
            new_entries.append(dict(e))
    new_entries.append({
        "name": "multimap-unmap.svg", "type": "svg ", "payload": unmap_svg,
        "vers": 0, "flag": 0, "mdat": fixed_mdat,
    })
    assert [e["name"] for e in new_entries] == [
        "MultiMapMod.amxd",
        "MultiMapMod.MapButton.maxpat",
        "stringFormat.js",
        HUB_NAME,
        SLOT_NAME,
        "multimap-unmap.svg",
    ], [e["name"] for e in new_entries]
    new_bytes = build_amxd(header, new_entries)

    # =====================================================================
    # RE-PARSE + CHECKS
    # =====================================================================
    re_header, re_entries = parse_amxd(new_bytes)
    assert [e["name"] for e in re_entries] == [e["name"] for e in new_entries]
    re_root = json.loads(re_entries[0]["payload"].rstrip(b"\0").decode("utf-8"))
    re_mb = json.loads(re_entries[1]["payload"].decode("utf-8"))
    assert re_root == root and re_mb == mb
    by_name = {e["name"]: e for e in re_entries}
    assert by_name[HUB_NAME]["payload"] == hub_js
    assert by_name[SLOT_NAME]["payload"] == slot_js
    assert by_name["stringFormat.js"]["payload"] == fmt_js
    assert by_name["stringFormat.js"]["sz32"] == len(fmt_js)
    assert by_name["multimap-unmap.svg"]["payload"] == unmap_svg
    assert by_name["multimap-unmap.svg"]["type"] == "svg "
    for name in (HUB_NAME, SLOT_NAME):
        assert by_name[name]["type"] == "TEXT"

    # no accidental un-scoped send/receive names introduced
    re_root_text = re_entries[0]["payload"].decode("utf-8", "ignore")
    re_mb_text = re_entries[1]["payload"].decode("utf-8", "ignore")
    for txt in (re_root_text, re_mb_text):
        assert '"text" : "r mapmods_refresh"' not in txt
        assert '"text" : "s mapmods_refresh"' not in txt
        assert '"text" : "r mapmods_hub"' not in txt
        assert '"text" : "s mapmods_hub"' not in txt
        assert '"text" : "r mapmods_tracks"' not in txt
        assert '"text" : "s mapmods_tracks"' not in txt
    assert f'"{S_HUB}"' in re_root_text or S_HUB in re_root_text
    assert S_HUB in re_mb_text and S_REPLY in re_mb_text
    assert S_TRACKS in re_root_text and S_TRACKS in re_mb_text
    assert '"text": "set 1"' not in re_mb_text
    re_root_boxes = {h["box"]["id"]: h["box"] for h in re_root["patcher"]["boxes"]}
    assert re_root_boxes[lp_tracks_id]["text"] == "live.path live_set"
    assert re_root_boxes[d_path_id]["text"] == "deferlow"
    assert re_root_boxes[obs_tracks_id]["text"] == "live.observer tracks"
    assert re_root_boxes[obs_return_id]["text"] == "live.observer return_tracks"
    assert re_root_boxes[t_tracks_id]["text"] == "t b"
    assert re_root_boxes[s_tracks_id]["text"] == f"s {S_TRACKS}"
    assert not any(
        box.get("text") == "live.path live_set view selected_track"
        for _, box in iter_boxes(re_root["patcher"])
    )

    # check top-level object ids unique in root and p Mapping/MapButton root
    top_ids = [h["box"]["id"] for h in re_root["patcher"]["boxes"]]
    assert len(top_ids) == len(set(top_ids))
    re_pm = find_p_mapping(re_mb["patcher"])[1]["patcher"]
    pm_ids = [h["box"]["id"] for h in re_pm["boxes"]]
    assert len(pm_ids) == len(set(pm_ids))
    assert all(re.match(r"obj-\d+$", i) for i in ids_allocated)

    # pattr box attributes survived serialization
    pr_box = {h["box"]["id"]: h["box"] for h in re_root["patcher"]["boxes"]}[pr_id]
    assert pr_box["saved_object_attributes"]["parameter_enable"] == 1
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_type"] == 3
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_invisible"] == 1
    assert pr_box["restore"] == ["MAPMODS1:%7B%7D"]
    dep_names = [d["name"] for d in re_root["patcher"]["dependency_cache"]]
    assert dep_names[:4] == ["MultiMapMod.MapButton.maxpat", "stringFormat.js", HUB_NAME, SLOT_NAME], dep_names

    # ---------------------------------------------------------------------
    # Palette checks (post-serialization)
    # ---------------------------------------------------------------------
    rrp = re_root["patcher"]
    rmp = re_mb["patcher"]
    verify_shared_mapbutton_patcher(rmp, MAPBUTTON_FALLBACK)
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    deleted_ids = set(ROOT_DELETE_IDS) - INPUT_FEEDBACK_IDS
    assert "bgcolor" not in rrp
    assert_color(rmp["bgcolor"], BLACK)
    assert all(h["box"]["id"] not in deleted_ids for h in rrp["boxes"])
    root_box_ids = [h["box"]["id"] for h in rrp["boxes"]]
    assert root_box_ids[-1] == "obj-7"
    for l in rrp["lines"]:
        pl = l["patchline"]
        assert pl["source"][0] not in deleted_ids, pl
        assert pl["destination"][0] not in deleted_ids, pl
    re_panel_bg = top_box(rrp, "obj-7")
    assert_color(re_panel_bg["bgcolor"], LCD_BG_FALLBACK)
    assert_color(re_panel_bg["bordercolor"], CLEAR)
    assert re_panel_bg["saved_attribute_attributes"]["bgfillcolor"]["expression"] == "themecolor.live_lcd_bg"
    assert re_panel_bg["rounded"] == layout["box_attrs"]["obj-7"]["rounded"]
    assert re_panel_bg.get("background") == 1
    assert_color(top_box(rrp, "obj-4")["needlecolor"], NEEDLE_GREY)
    assert_color(top_box(rrp, "obj-4")["activedialcolor"], CYAN)

    # Every nested patch canvas (p curve, p scale, p color,
    # p changeButtonStates, p Mapping, Range~, ...) is black.
    nested_root = [b["patcher"] for _, b in iter_boxes(rrp) if "patcher" in b]
    assert nested_root
    for sub in nested_root:
        assert_color(sub.get("bgcolor"), BLACK)
    nested_mb = [b["patcher"] for _, b in iter_boxes(rmp) if "patcher" in b]
    assert len(nested_mb) == 7, len(nested_mb)
    for sub in nested_mb:
        assert_color(sub.get("bgcolor"), BLACK)

    assert all(h["box"]["id"] != "obj-80" for h in rrp["boxes"])

    # All comments readable white 0.6 on the dark background.
    for label, patcher in (("root", rrp), ("mapbutton", rmp)):
        for tr, box in iter_boxes(patcher):
            if box.get("maxclass") == "comment":
                assert_color(box.get("textcolor"), WHITE_60)

    assert all(h["box"]["id"] != "obj-69" for h in rrp["boxes"])
    assert top_box(rrp, "obj-14")["text"] == "r inputfeedback"
    assert top_box(rrp, "obj-9")["text"] == "s inputfeedback"

    re_curves = [
        h["box"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    assert len(re_curves) == 8
    for box in re_curves:
        assert_color(box["bordercolor"], WHITE_20)
        assert_color(box["focusbordercolor"], WHITE_20)
        assert_color(box["textcolor"], WHITE_60)
        assert_color(box["activetricolor"], CYAN)
        assert_color(box["activetricolor2"], CYAN)
        assert_color(box["activeslidercolor"], CYAN)
        assert_color(box["tricolor2"], MUTED_GREY)
        assert_color(box["activebgcolor"], CLEAR)

    # Saved presentation layout and new patching layout survived.
    for bid, rect in layout["presentation_rects"].items():
        assert top_box(rrp, bid)["presentation_rect"] == rect, bid
    for bid, rect in layout["patching_rects"].items():
        assert top_box(rrp, bid)["patching_rect"] == rect, (bid, top_box(rrp, bid)["patching_rect"], rect)
    re_dial = top_box(rrp, "obj-4")
    assert re_dial["presentation_rect"] == layout["presentation_rects"]["obj-4"]
    re_panel = top_box(rrp, "obj-7")
    assert re_panel["presentation_rect"] == layout["presentation_rects"]["obj-7"]
    assert re_panel["rounded"] == layout["box_attrs"]["obj-7"]["rounded"]
    assert re_panel.get("background") == 1
    assert_color(re_panel["bgcolor"], LCD_BG_FALLBACK)
    assert re_panel["saved_attribute_attributes"]["bgfillcolor"]["expression"] == "themecolor.live_lcd_bg"
    for key in ("devicewidth", "openrect", "rect", "openrectmode", "openinpresentation"):
        assert rrp.get(key) == layout["root_attrs"][key], key
    assert rrp["parameters"] == expected_parameters

    # Edit-mode group panels and member positions (4x2 grid).
    assert len(group_panel_ids) == 8
    group_member_ids = {
        bid for mapping in GROUP_MEMBER_MAPS.values() for bid in mapping.values()
    }
    # obj-9 (s inputfeedback) sits below the map panels by design.
    header_ids = set(layout["patching_rects"]) - group_member_ids - {"obj-7", "obj-9"}
    panel_rects = [
        tuple(layout["group_panel_rects"][str(slot)]) for slot in range(1, 9)
    ]
    panel_id_set = set(group_panel_ids.values())

    def rects_overlap(a, b):
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        return (
            ax < bx + bw - 1e-6 and bx < ax + aw - 1e-6
            and ay < by + bh - 1e-6 and by < ay + ah - 1e-6
        )

    def rect_contains(outer, inner):
        ox, oy, ow, oh = outer
        ix, iy, iw, ih = inner
        return (
            ix >= ox - 1e-6 and iy >= oy - 1e-6
            and ix + iw <= ox + ow + 1e-6
            and iy + ih <= oy + oh + 1e-6
        )

    for slot in range(1, 9):
        pid = group_panel_ids[slot]
        pbox = top_box(rrp, pid)
        assert pbox["patching_rect"] == layout["group_panel_rects"][str(slot)]
        assert "presentation_rect" not in pbox and "presentation" not in pbox
        assert not rects_overlap(re_panel["patching_rect"], pbox["patching_rect"])
        for kind in GROUP_MEMBER_ORDER:
            mid = GROUP_MEMBER_MAPS[kind][slot]
            mrect = top_box(rrp, mid)["patching_rect"]
            assert mrect == layout["patching_rects"][mid], (slot, kind, mid)
            px, py, pw, ph = pbox["patching_rect"]
            mx, my, mw, mh = mrect
            assert mx >= px - 1e-6 and my >= py - 1e-6
            assert mx + mw <= px + pw + 1e-6 and my + mh <= py + ph + 1e-6
    for i in range(8):
        for j in range(i + 1, 8):
            assert not rects_overlap(panel_rects[i], panel_rects[j])
    for bid in sorted(header_ids):
        assert rect_contains(
            re_panel["patching_rect"], top_box(rrp, bid)["patching_rect"]
        ), bid
    visible_root = [
        (h["box"]["id"], tuple(h["box"]["patching_rect"]))
        for h in rrp["boxes"]
        if h["box"]["id"] not in panel_id_set and h["box"]["id"] != "obj-7"
    ]
    assert len(visible_root) == 64, len(visible_root)
    for i in range(len(visible_root)):
        for j in range(i + 1, len(visible_root)):
            assert not rects_overlap(visible_root[i][1], visible_root[j][1]), (
                visible_root[i][0], visible_root[j][0],
            )

    # Dynamic theme colours are scoped by patcher and sent as individual
    # valid Max messages (no semicolons, which would target named objects):
    #   * MapButton bpatcher (Map/X + Min/Max): every control accent/stroke/
    #     text uses LCD Text / Icon yellow, with LCD Background dark fills and
    #     dark text on yellow.
    #   * Root controls keep neutral text and Variant blue accents; the
    #     bypass/toggle/tab controls removed in Max remain deleted.
    allowed_root_dyn = {
        DYN_YELLOW, DYN_BLUE, DYN_DARK, DYN_TEXT, DYN_INACTIVE,
    }
    allowed_mb_dyn = {DYN_YELLOW, DYN_DARK, DYN_TEXT, DYN_TEXT_BG}

    def all_message_texts(patcher):
        out = []
        for h in patcher.get("boxes", []):
            box = h["box"]
            if box.get("maxclass") == "message":
                out.append(box.get("text", ""))
            if "patcher" in box:
                out.extend(all_message_texts(box["patcher"]))
        return out

    root_msgs = all_message_texts(rrp)
    mb_msgs = all_message_texts(rmp)
    assert mb_msgs
    for label, msgs, allowed in (
        ("root", root_msgs, allowed_root_dyn),
        ("mapbutton", mb_msgs, allowed_mb_dyn),
    ):
        for msg in msgs:
            assert ";" not in msg, (label, "semicolon colour message", msg)
            for quoted in re.findall(r'"[^"]*"', msg):
                assert quoted in allowed, (label, quoted, msg)
    for banned in (DYN_BLUE, DYN_INACTIVE):
        for msg in mb_msgs:
            assert banned not in msg, ("mapbutton", banned, msg)

    colour_attr_names = {
        "bgcolor", "bgoncolor", "activebgcolor", "activebgoncolor",
        "bordercolor", "textcolor", "activetextcolor", "activetextoncolor",
        "focusbordercolor", "panelcolor", "textoncolor", "tricolor",
        "tricolor2", "tribordercolor", "activetricolor", "activetricolor2",
        "activeslidercolor", "activedialcolor", "activeneedlecolor",
        "needlecolor", "lcdcolor", "lcdbgcolor", "inactivelcdcolor",
    }

    def msgs_targeting(patcher, target_ids):
        target_ids = set(target_ids)
        source_ids = {
            l["patchline"]["source"][0]
            for l in patcher.get("lines", [])
            if l["patchline"]["destination"][0] in target_ids
        }
        return [
            h["box"]["text"] for h in patcher["boxes"]
            if h["box"].get("maxclass") == "message"
            and h["box"].get("id") in source_ids
        ]

    def colour_attrs_targeting(patcher, target_ids):
        out = {}
        for msg in msgs_targeting(patcher, target_ids):
            attr, sep, value = msg.partition(" ")
            if attr not in colour_attr_names:
                continue
            assert sep == " " and " " not in attr, msg
            assert attr not in out, ("duplicate attribute", attr, out[attr], msg)
            out[attr] = value
        return out

    # Native dynamic-theme expressions (no loadbang colour messages).
    curves = [h["box"]["id"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.numbox"]
    assert len(curves) == 8
    assert colour_attrs_targeting(rrp, curves) == {}
    for bid in curves:
        assert color_expressions(top_box(rrp, bid)) == NUMBOX_THEME_EXPRESSIONS, bid
    assert colour_attrs_targeting(rrp, ["obj-4"]) == {}
    assert color_expressions(top_box(rrp, "obj-4")) == DIAL_THEME_EXPRESSIONS
    assert colour_attrs_targeting(rrp, ["obj-7"]) == {}
    assert color_expressions(top_box(rrp, "obj-7")) == {"bgfillcolor": "themecolor.live_lcd_bg"}
    assert all(h["box"]["id"] not in deleted_ids for h in rrp["boxes"])
    assert not any(
        box.get("maxclass") == "newobj" and box.get("text") == "loadbang"
        for _, box in iter_boxes(rrp)
    )
    for msg in all_message_texts(rrp):
        assert not re.findall(r'"[^"]*"', msg), ("root colour message", msg)

    # Legacy background/collapse/p-looks cleanup and single live.thisdevice.
    re_root_boxes = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}
    assert not any(
        z.get("text") in ("s mapmods_refresh", "r mapmods_refresh")
        for _, z in iter_boxes(rrp)
    )
    assert not any(
        z.get("text") in ("s mapmods_refresh", "r mapmods_refresh")
        for _, z in iter_boxes(rmp)
    )
    re_root_cords = cord_set(rrp["lines"])
    assert (("obj-14", 0), ("obj-4", 0)) in re_root_cords
    assert top_box(rrp, "obj-9").get("color") == layout["box_attrs"]["obj-9"]["color"]
    assert top_box(rrp, "obj-14").get("color") == layout["box_attrs"]["obj-14"]["color"]
    for bid, _ in MAP_INSTANCES:
        bp = re_root_boxes[bid]
        assert bp["numinlets"] == 2 and bp["numoutlets"] == 1, bid
        assert bp.get("outlettype") == [""], bid
        assert ((bid, 0), ("obj-9", 0)) in re_root_cords, bid
        assert ((bid, 0), ("obj-4", 0)) not in re_root_cords, bid
        assert sorted(
            l["patchline"]["source"][1] for l in rrp["lines"]
            if l["patchline"]["source"][0] == bid
        ) == [0], bid
    live_this = [
        h["box"] for h in rrp["boxes"] if h["box"].get("text") == "live.thisdevice"
    ]
    assert sorted(b["id"] for b in live_this) == sorted(
        ["obj-27", collapse_ids["live_this"]]
    ), [b["id"] for b in live_this]
    root_cords_final = cord_set(rrp["lines"])
    assert (("obj-27", 0), (d250_id, 0)) in root_cords_final
    assert ((d250_id, 0), (hub_id, 0)) in root_cords_final
    assert ((d250_id, 0), (pr_id, 0)) in root_cords_final
    assert ((d250_id, 0), (legacy_pattr_id, 0)) in root_cords_final
    assert ((legacy_pattr_id, 0), (legacy_pre_id, 0)) in root_cords_final
    assert ((legacy_pre_id, 0), (hub_id, 0)) in root_cords_final
    assert ((hub_id, 0), (legacy_pattr_id, 0)) in root_cords_final
    assert "@thru 1 @autorestore 0" in pr_box["text"]
    legacy_pr_box = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}[legacy_pattr_id]
    assert legacy_pr_box["text"] == "pattr mmmod_maps @invisible 1 @thru 1 @autorestore 0"
    assert legacy_pr_box["varname"] == "mmmod_maps"
    assert legacy_pr_box["restore"] == ["MMMOD1:%7B%7D"]
    assert legacy_pr_box["saved_object_attributes"]["parameter_enable"] == 1

    # No legacy slate-blue/cyan palette values remain in either patcher.
    banned_colours = [
        [0.27, 0.29, 0.31, 1.0],
        [0.270588, 0.290196, 0.309804, 1.0],
        [0.27451, 0.294118, 0.309804, 1.0],
        [0.572549, 0.615686, 0.658824, 0.0],
        [0.572549, 0.615686, 0.658824, 1.0],
        [0.815686, 0.847059, 0.886275, 0.0],
        [0.65098, 0.666667, 0.662745, 1.0],
        [0.3, 0.34, 0.4, 1.0],
        [0.094118, 0.117647, 0.137255, 1.0],
        [0.137255, 0.145098, 0.160784, 0.4],
        [0.0, 0.019608, 0.078431, 0.0],
        [0.290196, 0.309804, 0.301961, 1.0],
        [0.282745, 0.287843, 0.298039, 1.0],
        [0.784314, 0.145098, 0.023529, 1.0],
        [0.784314, 0.145098, 0.023529, 0.9],
        [0.32549, 0.345098, 0.372549, 0.9],
        [0.6, 0.6, 0.6, 0.0],
        [0.196078, 0.196078, 0.196078, 0.0],
        [0.4, 0.4, 0.4, 0.6],
        [0.0, 0.0, 0.0, 0.14902],
        [0.0, 0.0, 0.0, 0.15],
        [0.28, 0.84, 1.0, 0.0],
        [0.28, 0.84, 1.0, 1.0],
        [1.0, 0.603922, 0.0, 1.0],
        [1.0, 0.603922, 0.0, 0.9],
    ]
    banned_tuples = {tuple(c) for c in banned_colours}
    for label, patcher in (("root", rrp), ("mapbutton", rmp)):
        for tr, box in iter_boxes(patcher):
            for key, value in box.items():
                if (
                    isinstance(value, list)
                    and len(value) == 4
                    and all(isinstance(x, (int, float)) for x in value)
                    and ("color" in key.lower() or key.startswith("bgfill"))
                ):
                    assert tuple(value) not in banned_tuples, (
                        label,
                        tr,
                        box.get("id"),
                        key,
                        value,
                    )
                if box.get("maxclass") == "message":
                    txt = box.get("text", "")
                    for frag in (
                        "0.27 0.29 0.31",
                        "0.28 0.84 1.",
                        "0.09 0.12 0.14",
                        "0.4 0.4 0.4 0.6",
                        "0.14902",
                        "1. 1. 1. 0.2",
                        "0. 0. 0. 0.15",
                    ):
                        assert frag not in txt, (label, tr, txt, frag)
    for old_fragment in (
        "0.27 0.29 0.31",
        "0.28 0.84 1.",
        "0.137255",
        "0.784314",
        "0.32549",
        "0.572549",
        "0.65098",
        "0.282745",
        "0.287843",
        "0.298039",
    ):
        assert old_fragment not in re_mb_text, ("mapbutton", old_fragment)
    # No cyan remains in MapButton UI colours (the cyan patch cord is allowed).
    for tr, box in iter_boxes(rmp):
        for key, value in box.items():
            if (
                isinstance(value, list)
                and len(value) == 4
                and all(isinstance(x, (int, float)) for x in value)
                and ("color" in key.lower() or key.startswith("bgfill"))
                and (value[:2] == [0.278431, 0.839216] or value[:2] == [0.345098, 0.752941])
            ):
                raise AssertionError(("cyan left in MapButton", tr, key, value))
    for old_fragment in (
        "0.27 0.29 0.31",
        "0.28 0.84 1.",
        "0.137255",
        "0.784314",
        "0.32549",
        "0.572549",
        "0.65098",
        "0.290196",
        "0.3, 0.34, 0.4",
        "0.282745",
        "0.287843",
        "0.298039",
    ):
        assert old_fragment not in re_root_text, ("root", old_fragment)

    # header/container invariants
    assert new_bytes[:24] == old_bytes[:24]
    assert new_bytes[24:28] == b"ptch"
    assert struct.unpack("<I", new_bytes[28:32])[0] + 32 == len(new_bytes)

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_name(TARGET.name + ".tmp")
    tmp.write_bytes(new_bytes)
    os.replace(tmp, TARGET)
    assert TARGET.read_bytes() == new_bytes

    print("\nnew dependency table:")
    for e in re_entries:
        print(f"  {e['name']} type={e['type']!r} size={len(e['payload'])} offset={e['of32']}")
    print(f"\nroot boxes {len(old_root_obj['patcher']['boxes'])} -> {len(re_root['patcher']['boxes'])}; lines {len(old_root_obj['patcher']['lines'])} -> {len(re_root['patcher']['lines'])}")
    print(f"MapButton shared patcher boxes {len(re_mb['patcher']['boxes'])} (incl. nested); p Mapping lines {len(re_pm['lines'])}")
    print(f"new object ids: {', '.join(ids_allocated)}")
    print(f"target after: {len(new_bytes)} bytes sha256={sha256(new_bytes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
