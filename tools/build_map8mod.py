#!/usr/bin/env python3
"""Rebuild Map8Mod.amxd from the factory Map8 device.

Ports the MultiMapMod architecture to Map8:
  * persistent, path-aware mapping registry in [pattr mapmods_maps] plus
    device-local ---mapmods_* hub/slot messaging and per-slot resolver JS
  * event-driven track-reorder recovery: root live.path/live.observer watches
    tracks/return_tracks (no polling); SlotStore owns target-id routing to
    live.observer/Range~ and live.remote~, display text and Map-button colours
  * deterministic Range~ target sync: each target min/max reply updates the
    scaling flonums and emits a range-ready pulse that bangs the slot's root
    macro live.numbox so its restored value is re-emitted through the untouched
    scaler path; the stale target-value display read-back is removed so it
    cannot overwrite the Macro value (no timers or handshake)
  * lost-target cleanup after a bounded 4 x 250 ms retry
  * Envelope Follower-style styling with Live dynamic theme colours, custom
    mapping labels, hidden one-click SVG X unmap, and the same layout cleanup
    as MultiMapMod: Bypass row numbers/toggles, column titles, and the
    collapsible table button/state are removed; the table is always expanded
  * deterministic reproducible builds (fixed metadata timestamps)
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import struct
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
    collapse_ui_root_layout,
    legacy_pattr_box,
)
from build_mapbutton import (
    load_shared_mapbutton_patcher,
    verify_shared_mapbutton_patcher,
)

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"
DEVICE_DIR = ROOT / "devices" / "map8mod"
TARGET = ROOT / "dist" / "Map8Mod.amxd"
BASE = DEVICE_DIR / "base" / "Map8.amxd"
HUB_JS_PATH = SHARED / "src" / "MappingHub.js"
SLOT_JS_PATH = SHARED / "src" / "SlotStore.js"
FMT_JS_PATH = SHARED / "src" / "stringFormat.js"
UNMAP_SVG_PATH = SHARED / "base" / "multimap-unmap.svg"
MAX_LAYOUT_PATH = DEVICE_DIR / "base" / "UserLayout.json"
MAPBUTTON_FALLBACK = "0.22041"

BASE_ENTRY = "Map8_macronames.amxd"
MB_ENTRY = "M4L.MapButtonMultiSingle.maxpat"
HUB_NAME = "MappingHub.js"
SLOT_NAME = "SlotStore.js"
S_HUB = "---mapmods_hub"
S_REPLY = "---mapmods_hub_reply"
S_TRACKS = "---mapmods_tracks"

MAP_INSTANCES = [
    ("obj-16", 1),
    ("obj-5", 2),
    ("obj-8", 3),
    ("obj-10", 4),
    ("obj-11", 5),
    ("obj-12", 6),
    ("obj-13", 7),
    ("obj-62", 8),
]

# noknob branch: the eight macro dials are replaced by live.numbox controls.
MACRO_BY_SLOT = {
    1: "obj-4",
    2: "obj-24",
    3: "obj-26",
    4: "obj-27",
    5: "obj-28",
    6: "obj-29",
    7: "obj-30",
    8: "obj-31",
}
MACRO_NUMBOX_WIDTH = 80.0

# Root objects belonging to each repeated control set (edit-mode layout).
MAP_BY_SLOT = {slot: bid for bid, slot in MAP_INSTANCES}
CURVE_BY_SLOT = {
    1: "obj-146", 2: "obj-83", 3: "obj-85", 4: "obj-87",
    5: "obj-89", 6: "obj-93", 7: "obj-95", 8: "obj-97",
}
PCURVE_BY_SLOT = {
    1: "obj-72", 2: "obj-82", 3: "obj-84", 4: "obj-86",
    5: "obj-88", 6: "obj-91", 7: "obj-94", 8: "obj-96",
}
PLOOKS_ROOT_IDS = [
    "obj-56", "obj-33", "obj-34", "obj-35",
    "obj-36", "obj-37", "obj-38", "obj-39",
]
LOADMESS_BY_SLOT = {
    1: "obj-196", 2: "obj-197", 3: "obj-198", 4: "obj-199",
    5: "obj-200", 6: "obj-201", 7: "obj-202", 8: "obj-203",
}
GROUP_MEMBER_MAPS = {
    "macro": MACRO_BY_SLOT,
    "pcurve": PCURVE_BY_SLOT,
    "loadmess": LOADMESS_BY_SLOT,
    "mapbutton": MAP_BY_SLOT,
    "curve": CURVE_BY_SLOT,
}
GROUP_MEMBER_ORDER = (
    "macro", "pcurve", "loadmess", "mapbutton", "curve",
)


# Removed from the factory Map8 layout to match the cleaned MultiMapMod UI.
BYPASS_TEXTS = ["obj-14", "obj-32", "obj-54", "obj-55", "obj-57", "obj-58", "obj-59", "obj-60"]
BYPASS_TOGGLES = ["obj-69", "obj-70", "obj-71", "obj-73", "obj-74", "obj-75", "obj-76", "obj-77"]
TITLES = ["obj-90", "obj-92", "obj-15", "obj-80", "obj-142"]
COLLAPSE_BOXES = [
    "obj-50", "obj-51", "obj-65", "obj-173", "obj-175", "obj-178", "obj-179",
    "obj-181", "obj-182", "obj-64", "obj-78", "obj-66", "obj-67", "obj-61",
    "obj-6", "obj-164",
]
DEAD_INIT_MESSAGES = ["obj-3", "obj-68"]
# Legacy background-colour chain plus the duplicate live.thisdevice (obj-20).
# The device background is set natively on the patcher via dynamic expressions.
BACKGROUND_BOXES = [
    "obj-9", "obj-17", "obj-18", "obj-19", "obj-20",
    "obj-21", "obj-22", "obj-23", "obj-25",
]
# Stock Map8's 2-second macro re-bang workaround; removed as legacy.
LEGACY_DELAY_IDS = ["obj-41"]
DELETED_ROOT_IDS = set(
    BYPASS_TEXTS + BYPASS_TOGGLES + TITLES + COLLAPSE_BOXES
    + DEAD_INIT_MESSAGES + BACKGROUND_BOXES + LEGACY_DELAY_IDS
    + PLOOKS_ROOT_IDS
)

# =============================================================================
# Native palette
# =============================================================================
BLACK = [0.094118, 0.094118, 0.094118, 1.0]  # rgb(24,24,24)
YELLOW = [0.956863, 0.694118, 0.4, 1.0]  # rgb(244,177,102)
CYAN_OLD = [0.278431, 0.839216, 1.0, 1.0]
CYAN = [0.345098, 0.752941, 0.823529, 1.0]
CLEAR = [0.0, 0.0, 0.0, 0.0]
WHITE_60 = [1.0, 1.0, 1.0, 0.6]
WHITE_20 = [1.0, 1.0, 1.0, 0.2]
DARK_TEXT = [0.0, 0.0, 0.0, 1.0]
MUTED_GREY = [0.556863, 0.556863, 0.556863, 1.0]
YELLOW_CORD = [0.956863, 0.694118, 0.4, 0.9]

MSG_YELLOW_1 = "0.956863 0.694118 0.4 1."
MSG_YELLOW_05 = "0.956863 0.694118 0.4 0.5"
MSG_YELLOW_0 = "0.956863 0.694118 0.4 0."
MSG_BLACK = "0. 0. 0. 1."
LCD_BG_FALLBACK = [0.156862745098039, 0.156862745098039, 0.156862745098039, 1.0]

DYN_YELLOW = '"LCD Text / Icon"'
DYN_BLUE = '"LCD Text / Icon Variant"'
DYN_DARK = '"LCD Background"'
DYN_TEXT = '"Text / Icon"'
DYN_TEXT_BG = '"Text Background"'
DYN_INACTIVE = '"LCD Text / Icon (Inactive)"'
















class IdAlloc:
    def __init__(self, existing):
        nums = [int(m.group(1)) for m in (re.match(r"obj-(\d+)$", x) for x in existing) if m]
        self.n = max(nums + [0]) + 1

    def take(self):
        v = f"obj-{self.n}"
        self.n += 1
        return v




















def set_color_expression(box, attr, expression):
    """Bind an attribute to a native Live dynamic-theme expression."""
    attrs = box.setdefault("saved_attribute_attributes", {})
    entry = attrs.get(attr)
    if isinstance(entry, dict):
        entry["expression"] = expression
    else:
        attrs[attr] = {"expression": expression}


def color_expressions(box):
    """Return {attribute: expression} for dynamic colour bindings on a box."""
    out = {}
    for key, value in box.get("saved_attribute_attributes", {}).items():
        if key == "valueof":
            continue
        if isinstance(value, dict) and isinstance(value.get("expression"), str) and value["expression"]:
            out[key] = value["expression"]
    return out












def recolour_comments(patcher):
    for _, box in iter_boxes(patcher):
        if box.get("maxclass") == "comment":
            box["textcolor"] = list(WHITE_60)


def blacken_nested_patchers(patcher):
    for _, box in iter_boxes(patcher):
        if "patcher" in box:
            box["patcher"]["bgcolor"] = list(BLACK)


def count_poll_objects(patcher):
    out = []

    def walk(p):
        for h in p.get("boxes", []):
            b = h["box"]
            t = (b.get("text") or "").strip()
            if t.split(" ")[0] in ("metro", "qmetro", "poll"):
                out.append((b.get("id"), t))
            if "patcher" in b:
                walk(b["patcher"])

    walk(patcher)
    return out


def convert_macro_dials_to_numboxes(rp):
    """Replace the eight Macro live.dial controls with live.numboxes.

    IDs, varnames, parameter metadata and all patch wiring are preserved, so
    each numbox still receives the MapButton feedback and drives its p curve.
    """
    for slot in range(1, 9):
        box = top_box(rp, MACRO_BY_SLOT[slot])
        assert box.get("maxclass") == "live.dial", box.get("id")
        assert box.get("varname") == f"Macro {slot}", box.get("varname")
        assert box.get("parameter_enable") == 1
        for key in (
            "activedialcolor", "activeneedlecolor", "needlecolor",
            "panelcolor", "tricolor", "tribordercolor",
        ):
            box.pop(key, None)
        rect = box["patching_rect"]
        box["patching_rect"] = [rect[0], rect[1], MACRO_NUMBOX_WIDTH, 20.0]
        box["maxclass"] = "live.numbox"
        box["appearance"] = 2  # Slider display
        # Legacy numbox palette; recolour_root converts these to the final one.
        box["activebgcolor"] = [0.0, 0.0, 0.0, 0.0]
        box["activetricolor"] = list(MUTED_GREY)
        box["activetricolor2"] = list(CYAN_OLD)
        box["activeslidercolor"] = list(CYAN_OLD)
        box["tricolor2"] = list(MUTED_GREY)
        box["bordercolor"] = [0.270588, 0.290196, 0.309804, 1.0]
        box["focusbordercolor"] = [0.27451, 0.294118, 0.309804, 1.0]
        box["textcolor"] = [1.0, 1.0, 1.0, 0.5]
        box["numinlets"] = 1
        box["numoutlets"] = 2
        box["outlettype"] = ["", "float"]
    assert not any(
        h["box"].get("maxclass") == "live.dial" for h in rp["boxes"]
    ), "macro dials must all be replaced"


def apply_user_layout(rp):
    """Apply the user's saved presentation/patching layout and root geometry."""
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    # Copy boxes added by the user in Max (currently the slot-1 group panel).
    for bid, box in layout.get("added_boxes", {}).items():
        existing = [h["box"] for h in rp["boxes"] if h["box"].get("id") == bid]
        assert not existing, ("layout box already exists", bid)
        assert box.get("id") == bid
        rp["boxes"].append({"box": copy.deepcopy(box)})
    for bid, rect in layout["presentation_rects"].items():
        box = top_box(rp, bid)
        assert "presentation_rect" in box, bid
        box["presentation_rect"] = list(rect)
    for bid, rect in layout.get("patching_rects", {}).items():
        box = top_box(rp, bid)
        assert "patching_rect" in box, bid
        box["patching_rect"] = list(rect)
    for key, value in layout["root_attrs"].items():
        rp[key] = copy.deepcopy(value)
    for key in layout.get("remove_root_attrs", []):
        rp.pop(key, None)

    # Clear stale base cord routing, then apply the user's saved midpoints/order.
    for ln in rp.get("lines", []):
        pl = ln["patchline"]
        pl.pop("midpoints", None)
        pl.pop("order", None)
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


def replicate_control_sets(rp, alloc, allocated):
    """Create the seven extra patching-only group panels.

    Member positions and the 4x2 grid of panel rectangles come from the
    user's saved layout (UserLayout.json); slot 1's panel obj-3 is the
    attribute template for the generated panels.
    """
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    template_panel = top_box(rp, "obj-3")
    assert template_panel.get("maxclass") == "panel"
    assert "presentation" not in template_panel
    assert "presentation_rect" not in template_panel
    group_rects = layout["group_panel_rects"]
    assert sorted(group_rects) == [str(i) for i in range(2, 9)], group_rects.keys()
    panel_ids = {1: "obj-3"}
    for slot in range(2, 9):
        panel_id = alloc.take()
        allocated.append(panel_id)
        new_panel = copy.deepcopy(template_panel)
        new_panel["id"] = panel_id
        new_panel["patching_rect"] = list(group_rects[str(slot)])
        rp["boxes"].append({"box": new_panel})
        panel_ids[slot] = panel_id
    return panel_ids


def recolour_root(rp):
    stats_before = patcher_stats(rp)
    assert "bgcolor" not in rp

    panel = top_box(rp, "obj-7")
    assert panel["maxclass"] == "panel"
    assert_color(panel.get("bgcolor"), [0.094118, 0.117647, 0.137255, 1.0])
    assert panel.get("presentation_rect") == [215.0, 4.0, 252.0, 163.0]
    assert panel.get("rounded") == 10
    panel["bgcolor"] = list(LCD_BG_FALLBACK)
    panel["saved_attribute_attributes"] = {
        "bgfillcolor": {"expression": "themecolor.live_lcd_bg"},
    }
    set_color(panel, "bordercolor", CLEAR, old=[0.094118, 0.117647, 0.160784, 0.0])
    panel["rounded"] = 18
    panel["background"] = 1

    numboxes = [
        h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    curves = [b for b in numboxes if b.get("varname", "").startswith("Curve")]
    macros = [b for b in numboxes if b.get("varname", "").startswith("Macro ")]
    assert len(curves) == 8 and len(macros) == 8 and len(numboxes) == 16, (
        len(curves), len(macros), len(numboxes),
    )
    assert not any(
        h["box"].get("maxclass") == "live.dial" for h in rp["boxes"]
    ), "macro dials must not remain"
    for box in numboxes:
        set_color(box, "activebgcolor", CLEAR, old=[0.0, 0.0, 0.0, 0.0])
        set_color(box, "activetricolor", CYAN, old=MUTED_GREY)
        set_color(box, "activetricolor2", CYAN, old=CYAN_OLD)
        set_color(box, "activeslidercolor", CYAN, old=CYAN_OLD)
        set_color(box, "tricolor2", MUTED_GREY, old=MUTED_GREY)
        set_color(box, "bordercolor", WHITE_20, old=[0.270588, 0.290196, 0.309804, 1.0])
        set_color(box, "focusbordercolor", WHITE_20, old=[0.27451, 0.294118, 0.309804, 1.0])
        set_color(box, "textcolor", WHITE_60, old=[1.0, 1.0, 1.0, 0.5])

    recolour_comments(rp)
    blacken_nested_patchers(rp)
    assert patcher_stats(rp) == stats_before


NUMBOX_THEME_EXPRESSIONS = {
    "activeslidercolor": "themecolor.live_control_fg",
    "activetricolor": "themecolor.live_control_fg",
    "activetricolor2": "themecolor.live_control_fg",
    "bordercolor": "themecolor.live_control_fg",
    "focusbordercolor": "themecolor.live_control_fg",
    "textcolor": "themecolor.live_control_fg",
    "tricolor2": "themecolor.live_control_fg",
}
MACRO_SLIDER_THEME_EXPRESSIONS = {
    "activebgcolor": "themecolor.live_control_text_bg",
    "activeslidercolor": "themecolor.live_value_bar",
    "activetricolor": "themecolor.live_control_fg",
    "activetricolor2": "themecolor.live_control_fg",
    "bordercolor": "themecolor.live_control_fg",
    "focusbordercolor": "themecolor.live_control_fg",
    "textcolor": "themecolor.live_control_fg",
    "tricolor2": "themecolor.live_control_fg",
}


def apply_theme_dynamic_root(rp):
    """Bind numboxes directly to native Live dynamic theme colours.

    This replaces the old loadbang/message-box colour delivery: each colour
    attribute carries a saved expression, so Inspector edits still work and
    theme changes update the controls without patcher messages.
    """
    numbox_boxes = [
        h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    assert len(numbox_boxes) == 16, len(numbox_boxes)
    assert not any(
        h["box"].get("maxclass") == "live.dial" for h in rp["boxes"]
    )
    macro_ids = {MACRO_BY_SLOT[slot] for slot in range(1, 9)}
    macro_boxes = [box for box in numbox_boxes if box.get("id") in macro_ids]
    curve_boxes = [box for box in numbox_boxes if box.get("id") not in macro_ids]
    assert len(macro_boxes) == 8 and len(curve_boxes) == 8, (
        len(macro_boxes), len(curve_boxes),
    )
    for box in macro_boxes:
        assert box.get("appearance") == 2, (box.get("id"), box.get("appearance"))
        box["activebgcolor"] = list(LCD_BG_FALLBACK)
        for attr, expression in MACRO_SLIDER_THEME_EXPRESSIONS.items():
            set_color_expression(box, attr, expression)
    for box in curve_boxes:
        box["activebgcolor"] = list(CLEAR)
        box.get("saved_attribute_attributes", {}).pop("activebgcolor", None)
        for attr, expression in NUMBOX_THEME_EXPRESSIONS.items():
            set_color_expression(box, attr, expression)

    # Root background attributes are copied from the user's saved layout in
    # apply_user_layout(); the legacy live.colors/route/vexpr/bgcolor chain
    # has been removed.


def main() -> int:
    old_bytes = BASE.read_bytes()
    print(f"base: {BASE} ({len(old_bytes)} bytes, sha256={sha256(old_bytes)})")

    hub_js = HUB_JS_PATH.read_bytes()
    slot_js = SLOT_JS_PATH.read_bytes()
    fmt_js = FMT_JS_PATH.read_bytes()
    unmap_svg = UNMAP_SVG_PATH.read_bytes()

    assert b"setInterval" not in slot_js, "track recovery must not poll"
    assert b"startRetry(4, 250)" in slot_js
    assert b"retryTask.repeat(retryMaxAttempts)" in slot_js

    header, entries = parse_amxd(old_bytes)
    fixed_mdat = entries[0]["mdat"]
    old_names = [e["name"] for e in entries]
    assert old_names == [
        BASE_ENTRY,
        MB_ENTRY,
        "stringFormat.js",
        "ArrowOn.svg",
        "ArrowOff.svg",
    ], old_names
    old_root_obj = json.loads(entries[0]["payload"].rstrip(b"\0").decode("utf-8"))
    root = copy.deepcopy(old_root_obj)

    # =====================================================================
    # ROOT: remove Bypass numbers/toggles, titles, collapse machinery
    # =====================================================================
    rp = root["patcher"]
    root_alloc = IdAlloc(all_ids(old_root_obj))
    ids_allocated = []

    root_ids = {h["box"]["id"] for h in rp["boxes"]}
    assert DELETED_ROOT_IDS <= root_ids, sorted(DELETED_ROOT_IDS - root_ids)
    for bid in BYPASS_TEXTS:
        assert top_box(rp, bid)["maxclass"] == "live.text", bid
    for bid in BYPASS_TOGGLES:
        assert top_box(rp, bid)["maxclass"] == "live.toggle", bid
    for bid in TITLES:
        assert top_box(rp, bid)["maxclass"] == "comment", bid
    assert top_box(rp, "obj-51")["maxclass"] == "live.text"

    old_parameters = copy.deepcopy(rp["parameters"])
    rp["boxes"] = [h for h in rp["boxes"] if h["box"]["id"] not in DELETED_ROOT_IDS]
    rp["lines"] = [
        l for l in rp["lines"]
        if l["patchline"]["source"][0] not in DELETED_ROOT_IDS
        and l["patchline"]["destination"][0] not in DELETED_ROOT_IDS
    ]
    remaining_root = {h["box"]["id"] for h in rp["boxes"]}
    for l in rp["lines"]:
        pl = l["patchline"]
        assert pl["source"][0] in remaining_root, pl
        assert pl["destination"][0] in remaining_root, pl
    expected_parameters = {
        k: v for k, v in old_parameters.items()
        if k.split("::")[0] not in DELETED_ROOT_IDS
    }
    assert len(expected_parameters) == 48, len(expected_parameters)
    rp["parameters"] = copy.deepcopy(expected_parameters)

    assert rp.get("devicewidth") == 248.0, rp.get("devicewidth")
    assert rp.get("openrect") == [0.0, 0.0, 248.0, 169.0], rp.get("openrect")
    assert rp.get("bgcolor") == [0.282745, 0.287843, 0.298039, 1.0]
    rp.pop("bgcolor", None)
    rp["devicewidth"] = 472.0
    rp["openrect"] = [0.0, 0.0, 472.0, 169.0]

    # dependency cache: remove unused cover arrows, add hub/slot/svg
    dep_cache = rp["dependency_cache"]
    dep_cache[:] = [d for d in dep_cache if d["name"] not in ("ArrowOn.svg", "ArrowOff.svg")]
    assert [d["name"] for d in dep_cache] == [MB_ENTRY, "stringFormat.js"], dep_cache
    dep_cache.insert(2, {"name": HUB_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})
    dep_cache.insert(3, {"name": SLOT_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})
    dep_cache.append({"name": "multimap-unmap.svg", "bootpath": "", "type": "svg ", "implicit": 1})
    media = rp.setdefault("project", {}).setdefault("contents", {}).setdefault("media", {})
    media.pop("ArrowOn.svg", None)
    media.pop("ArrowOff.svg", None)
    media["multimap-unmap.svg"] = {"kind": "vectorimagefile", "local": 1}

    # new root objects: persistent hub + event-driven track observers
    pr_id = root_alloc.take(); ids_allocated.append(pr_id)
    expected_parameters[pr_id] = ["mapmods_maps", "mapmods_maps", 0]
    rp["parameters"][pr_id] = ["mapmods_maps", "mapmods_maps", 0]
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

    rp["boxes"].extend([
        pattr_box, hub_box, r_hub_box, pre_box, s_reply_box, d250_box,
        lp_tracks_box, d_path_box, obs_tracks_box,
        obs_return_box, t_tracks_box, s_tracks_box,
    ])
    root_boxes_by_id = {h["box"]["id"]: h["box"] for h in rp["boxes"]}
    assert root_boxes_by_id["obj-40"]["text"] == "live.thisdevice"
    rp["lines"].extend([
        line(r_hub_id, 0, hub_id, 0),
        line(pre_id, 0, hub_id, 0),
        line(pr_id, 0, pre_id, 0),
        line(hub_id, 0, pr_id, 0),
        line(hub_id, 1, s_reply_id, 0),
        line("obj-40", 0, d250_id, 0),
        # After live.thisdevice + 250 ms, enable the hub (replaying cached
        # state) and bang pattr through a native Max cord so the registry is
        # requested even if pattr did not emit during patcher load. Either
        # order is safe: the hub caches while disabled and dedupes replay.
        line(d250_id, 0, hub_id, 0),
        line(d250_id, 0, pr_id, 0),
        line(lp_tracks_id, 1, d_path_id, 0),
        line(d_path_id, 0, obs_tracks_id, 1),
        line(d_path_id, 0, obs_return_id, 1),
        line(obs_tracks_id, 0, t_tracks_id, 0),
        line(obs_return_id, 0, t_tracks_id, 0),
        line(t_tracks_id, 0, s_tracks_id, 0),
    ])

    # After cleanup, each MapButton has 2 inlets (signal, slot index). Drop
    # the old Curve colour-message bus and the Range~ -> Macro value feedback:
    # that read-back returns the target's stale saved base value on load and
    # overwrites the Macro's restored source value. The Macro now only receives
    # the range-ready pulse on outlet 1 to re-emit its saved value.
    bp_ids = {bid for bid, _ in MAP_INSTANCES}
    kept_lines = []
    dropped_bp_sources = 0
    for ln in rp["lines"]:
        pl = ln["patchline"]
        if pl["source"][0] in bp_ids:
            old = pl["source"][1]
            assert old in (3, 4), (pl["source"], pl)
            dropped_bp_sources += 1
            continue
        if pl["destination"][0] in bp_ids:
            assert pl["destination"][1] == 0, (pl["destination"], pl)
        kept_lines.append(ln)
    rp["lines"] = kept_lines
    assert dropped_bp_sources == 2 * len(MAP_INSTANCES), dropped_bp_sources

    for bid, n in MAP_INSTANCES:
        bx = top_box(rp, bid)
        assert bx.get("maxclass") == "bpatcher", bid
        assert bx.get("varname", "").startswith("M4L.MapButtonMultiSingle"), (bid, bx.get("varname"))
        assert bx.get("numinlets") == 4, (bid, bx.get("numinlets"))
        assert bx.get("numoutlets") == 5, (bid, bx.get("numoutlets"))
        bx["numinlets"] = 2
        bx["numoutlets"] = 1
        bx["outlettype"] = [""]
        bx["varname"] = f"mapmods_map_{n}"
        lm_id = root_alloc.take(); ids_allocated.append(lm_id)
        lm = newobj(lm_id, f"loadmess setindex {n}", [940.0, 520.0 + n * 26.0, 120.0, 20.0])
        rp["boxes"].append(lm)
        rp["lines"].append(line(lm_id, 0, bid, 1))
        # Range~ range-ready pulse bangs the slot's root macro control so its
        # restored value is re-emitted through p curve after range data loads.
        rp["lines"].append(line(bid, 0, MACRO_BY_SLOT[n], 0))

    # root expected wiring
    root_cords = cord_set(rp["lines"])
    for required in [
        ((r_hub_id, 0), (hub_id, 0)),
        ((pre_id, 0), (hub_id, 0)),
        ((pr_id, 0), (pre_id, 0)),
        ((hub_id, 0), (pr_id, 0)),
        ((hub_id, 1), (s_reply_id, 0)),
        (("obj-40", 0), (d250_id, 0)),
        ((d250_id, 0), (hub_id, 0)),
        ((d250_id, 0), (pr_id, 0)),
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

    # p looks subpatchers are removed; controls stay active by default.
    assert not any(h["box"].get("text") == "p looks" for h in rp["boxes"])

    # noknob: replace the eight macro dials with live.numbox controls, then
    # recolour + dynamic theme and apply the user's saved layout.
    convert_macro_dials_to_numboxes(rp)
    recolour_root(rp)
    apply_theme_dynamic_root(rp)
    apply_user_layout(rp)
    group_panel_ids = replicate_control_sets(rp, root_alloc, ids_allocated)
    # Clean scripting names for controls moved by the layout subpatcher;
    # user-visible parameter long/short names stay "Macro N".
    for slot, bid in MACRO_BY_SLOT.items():
        macro_box = top_box(rp, bid)
        assert macro_box.get("maxclass") == "live.numbox", (slot, bid)
        assert macro_box.get("varname") == f"Macro {slot}", (slot, bid, macro_box.get("varname"))
        macro_box["varname"] = f"mapmods_macro_{slot}"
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
        set(MACRO_BY_SLOT.values())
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
        72.0, -3.272727370262146,
        89.81818664073944, 15.090909540653229,
    ]
    map_toggle_rect = [
        0.0, -1.454545497894287,
        70.0, 13.27272766828537,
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
        patching_rects=collapse_ui_root_layout(682.0),
        layout_mode="map8",
    )
    expected_parameters[collapse_ids["details_toggle"]] = [
        "Map Details", "Map Details", 0,
    ]
    expected_parameters[collapse_ids["map_toggle"]] = [
        "Map Panel", "Map Panel", 0,
    ]

    # Legacy pre-v1.0 registry parameter; keeps old m8mod_maps state readable
    # and is written in parallel when the hub saves converted state.
    legacy_pattr_id = root_alloc.take(); ids_allocated.append(legacy_pattr_id)
    legacy_pre_id = root_alloc.take(); ids_allocated.append(legacy_pre_id)
    legacy_pattr = legacy_pattr_box(
        legacy_pattr_id, "m8mod_maps", "M8MOD1:",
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
    expected_parameters[legacy_pattr_id] = ["m8mod_maps", "m8mod_maps", 0]
    rp["parameters"][legacy_pattr_id] = ["m8mod_maps", "m8mod_maps", 0]

    # =====================================================================
    # MAPBUTTON: shared canonical patcher
    # =====================================================================
    mb = load_shared_mapbutton_patcher(MAPBUTTON_FALLBACK)
    mp = mb["patcher"]

    # Keep the root panel last so it sits behind the map buttons in Live.
    panel_holder = next(h for h in rp["boxes"] if h["box"]["id"] == "obj-7")
    rp["boxes"] = [h for h in rp["boxes"] if h["box"]["id"] != "obj-7"] + [panel_holder]

    # =====================================================================
    # SERIALIZE + REBUILD
    # =====================================================================
    root_text = json.dumps(root, ensure_ascii=False, indent="\t") + "\n"
    root_payload = root_text.encode("utf-8") + b"\0"
    mb_text = json.dumps(mb, ensure_ascii=False, indent="\t") + "\n"
    mb_payload = mb_text.encode("utf-8")

    new_entries = []
    for e in entries:
        if e["name"] == BASE_ENTRY:
            ne = dict(e); ne["payload"] = root_payload; new_entries.append(ne)
        elif e["name"] == MB_ENTRY:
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
        BASE_ENTRY,
        MB_ENTRY,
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

    re_root_text = re_entries[0]["payload"].decode("utf-8", "ignore")
    re_mb_text = re_entries[1]["payload"].decode("utf-8", "ignore")
    for txt in (re_root_text, re_mb_text):
        for bad in (
            '"text" : "r mapmods_hub"', '"text" : "s mapmods_hub"',
            '"text" : "r mapmods_tracks"', '"text" : "s mapmods_tracks"',
            '"text" : "r mapmods_hub_reply"', '"text" : "s mapmods_hub_reply"',
        ):
            assert bad not in txt, bad
    assert S_HUB in re_root_text and S_REPLY in re_root_text and S_TRACKS in re_root_text
    assert S_HUB in re_mb_text and S_REPLY in re_mb_text and S_TRACKS in re_mb_text
    assert '"text": "set 1"' not in re_mb_text

    rrp = re_root["patcher"]
    rmp = re_mb["patcher"]
    verify_shared_mapbutton_patcher(rmp, MAPBUTTON_FALLBACK)
    rrp_boxes = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}
    assert rrp_boxes[lp_tracks_id]["text"] == "live.path live_set"
    assert rrp_boxes[d_path_id]["text"] == "deferlow"
    assert rrp_boxes[obs_tracks_id]["text"] == "live.observer tracks"
    assert rrp_boxes[obs_return_id]["text"] == "live.observer return_tracks"
    assert rrp_boxes[t_tracks_id]["text"] == "t b"
    assert rrp_boxes[s_tracks_id]["text"] == f"s {S_TRACKS}"
    assert not any(
        box.get("text") == "live.path live_set view selected_track"
        for _, box in iter_boxes(rrp)
    )

    top_ids = [h["box"]["id"] for h in rrp["boxes"]]
    assert len(top_ids) == len(set(top_ids))
    re_pm = find_p_mapping(rmp)[1]["patcher"]
    pm_ids = [h["box"]["id"] for h in re_pm["boxes"]]
    assert len(pm_ids) == len(set(pm_ids))
    assert all(re.match(r"obj-\d+$", i) for i in ids_allocated)
    assert len(ids_allocated) == len(set(ids_allocated))

    assert not any(box.get("text") == "p looks" for box in rrp_boxes.values())
    re_root_cords = cord_set(rrp["lines"])
    for bid, slot in MAP_INSTANCES:
        bx = rrp_boxes[bid]
        assert bx["numinlets"] == 2 and bx["numoutlets"] == 1, bid
        assert bx.get("outlettype") == [""], bid
        assert sorted(l["patchline"]["source"][1] for l in rrp["lines"] if l["patchline"]["source"][0] == bid) == [0]
        assert sorted(l["patchline"]["destination"][1] for l in rrp["lines"] if l["patchline"]["destination"][0] == bid) == [0, 1]
        assert ((bid, 0), (MACRO_BY_SLOT[slot], 0)) in re_root_cords, (bid, slot)
        assert sum(
            1 for l in rrp["lines"]
            if l["patchline"]["source"] == [bid, 0]
            and l["patchline"]["destination"] == [MACRO_BY_SLOT[slot], 0]
        ) == 1, (bid, slot)

    pr_box = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}[pr_id]
    assert pr_box["saved_object_attributes"]["parameter_enable"] == 1
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_type"] == 3
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_invisible"] == 1
    assert pr_box["restore"] == ["MAPMODS1:%7B%7D"]
    dep_names = [d["name"] for d in rrp["dependency_cache"]]
    assert dep_names == [MB_ENTRY, "stringFormat.js", HUB_NAME, SLOT_NAME, "multimap-unmap.svg"], dep_names
    assert "ArrowOn.svg" not in rrp["project"]["contents"]["media"]
    assert "ArrowOff.svg" not in rrp["project"]["contents"]["media"]
    assert "multimap-unmap.svg" in rrp["project"]["contents"]["media"]

    # ---------------------------------------------------------------------
    # Layout / palette checks
    # ---------------------------------------------------------------------
    assert "bgcolor" not in rrp
    layout = json.loads(MAX_LAYOUT_PATH.read_text(encoding="utf-8"))
    for key, value in layout["root_attrs"].items():
        if isinstance(value, list):
            assert rrp.get(key) == value, (key, rrp.get(key), value)
        elif isinstance(value, (int, float)):
            assert abs(rrp.get(key) - value) <= 1e-9, (key, rrp.get(key), value)
        else:
            assert rrp.get(key) == value, (key, rrp.get(key), value)
    for key in layout.get("remove_root_attrs", []):
        assert key not in rrp, key
    for bid, rect in layout["presentation_rects"].items():
        assert top_box(rrp, bid)["presentation_rect"] == rect, (bid, top_box(rrp, bid)["presentation_rect"], rect)
    for bid, rect in layout.get("patching_rects", {}).items():
        assert top_box(rrp, bid)["patching_rect"] == rect, (bid, top_box(rrp, bid)["patching_rect"], rect)

    # Saved patch-cord routing/order from the latest user save survived.
    re_root_lines = {}
    for l in rrp["lines"]:
        pl = l["patchline"]
        key = (
            f"{pl['source'][0]}:{pl['source'][1]}->"
            f"{pl['destination'][0]}:{pl['destination'][1]}"
        )
        re_root_lines[key] = pl
    routing = layout.get("line_routing", {})
    for key, attrs in routing.items():
        pl = re_root_lines[key]
        if "midpoints" in attrs:
            assert pl.get("midpoints") == attrs["midpoints"], (key, "midpoints")
        else:
            assert "midpoints" not in pl, (key, "stale midpoints")
        if "order" in attrs:
            assert pl.get("order") == attrs["order"], (key, "order")
        else:
            assert "order" not in pl, (key, "stale order")
    for key, pl in re_root_lines.items():
        if key not in routing:
            assert "midpoints" not in pl and "order" not in pl, (key, "stale routing")

    # Edit-mode group layout follows the user's saved 4x2 grid.
    template_panel = top_box(rrp, "obj-3")
    assert template_panel["maxclass"] == "panel"
    assert "presentation" not in template_panel and "presentation_rect" not in template_panel
    assert template_panel["patching_rect"] == layout["patching_rects"]["obj-3"]
    member_indices = {h["box"]["id"]: i for i, h in enumerate(rrp["boxes"])}
    all_member_ids = [
        GROUP_MEMBER_MAPS[kind][slot]
        for slot in range(1, 9) for kind in GROUP_MEMBER_ORDER
    ]
    max_member_index = max(member_indices[bid] for bid in all_member_ids)

    def inside(panel, rect):
        x, y, w, h = panel
        rx, ry, rw, rh = rect
        eps = 1e-6
        return (rx >= x - eps and ry >= y - eps
                and rx + rw <= x + w + eps and ry + rh <= y + h + eps)

    panel_rects = []
    for slot in range(1, 9):
        pid = group_panel_ids[slot]
        pbox = top_box(rrp, pid)
        expected_panel = (
            layout["patching_rects"]["obj-3"] if slot == 1
            else layout["group_panel_rects"][str(slot)]
        )
        panel_rects.append(expected_panel)
        assert pbox["maxclass"] == "panel"
        assert "presentation" not in pbox and "presentation_rect" not in pbox
        assert color_expressions(pbox) == color_expressions(template_panel)
        assert pbox["patching_rect"] == expected_panel, (slot, pbox["patching_rect"], expected_panel)
        if slot >= 2:
            clone = copy.deepcopy(template_panel)
            clone["id"] = pid
            clone["patching_rect"] = expected_panel
            assert pbox == clone, slot
        assert member_indices[pid] > max_member_index, (slot, pid)
        for kind in GROUP_MEMBER_ORDER:
            mid = GROUP_MEMBER_MAPS[kind][slot]
            mrect = top_box(rrp, mid)["patching_rect"]
            assert mrect == layout["patching_rects"][mid], (slot, kind, mid)
            assert inside(expected_panel, mrect), (slot, kind, mid, mrect, expected_panel)
    # Panels must not overlap one another in the saved grid.
    for i in range(len(panel_rects)):
        ax, ay, aw, ah = panel_rects[i]
        for j in range(i + 1, len(panel_rects)):
            bx, by, bw, bh = panel_rects[j]
            overlap = not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)
            assert not overlap, (i + 1, j + 1)

    # noknob presentation layout: each Macro numbox sits outside the panel,
    # left of its Map button row (positions preserved from the saved layout).
    panel_left = top_box(rrp, "obj-7")["presentation_rect"][0]
    for map_id, slot in MAP_INSTANCES:
        macro_id = MACRO_BY_SLOT[slot]
        macro = top_box(rrp, macro_id)
        assert macro["maxclass"] == "live.numbox" and macro.get("varname") == f"mapmods_macro_{slot}"
        assert macro.get("appearance") == 2, (slot, macro.get("appearance"))
        assert "text" not in macro, macro.get("text")
        valueof = macro.get("saved_attribute_attributes", {}).get("valueof", {})
        assert valueof.get("parameter_longname") == f"Macro {slot}"
        assert valueof.get("parameter_shortname") == f"Macro {slot}"
        assert valueof.get("parameter_unitstyle") == 5
        assert macro_id in layout["presentation_rects"], macro_id
        rect = macro["presentation_rect"]
        map_rect = top_box(rrp, map_id)["presentation_rect"]
        assert rect[0] + rect[2] <= panel_left, (slot, rect, panel_left)
        assert rect[0] + rect[2] < map_rect[0], (slot, rect, map_rect)
        assert abs((rect[1] + rect[3] / 2.0) - (map_rect[1] + map_rect[3] / 2.0)) <= 1.0, (slot, rect, map_rect)
        assert rect[0] >= 0.0 and rect[1] >= 0.0
    assert rrp["parameters"] == expected_parameters
    assert len(rrp["parameters"]) == 52
    for k in list(old_parameters):
        if k.split("::")[0] in DELETED_ROOT_IDS:
            assert k not in rrp["parameters"], k
    re_root_ids = {h["box"]["id"] for h in rrp["boxes"]}
    leftover_deleted = set(DELETED_ROOT_IDS & re_root_ids)
    if "obj-3" in leftover_deleted:
        # The user replaced the stock dead obj-3 message with a new panel.
        assert top_box(rrp, "obj-3")["maxclass"] == "panel"
        leftover_deleted.remove("obj-3")
    assert not leftover_deleted, sorted(leftover_deleted)
    for l in rrp["lines"]:
        pl = l["patchline"]
        assert pl["source"][0] not in DELETED_ROOT_IDS, pl
        assert pl["destination"][0] not in DELETED_ROOT_IDS, pl
        assert pl["source"][0] in re_root_ids, pl
        assert pl["destination"][0] in re_root_ids, pl
    panel = top_box(rrp, "obj-7")
    assert_color(panel["bgcolor"], LCD_BG_FALLBACK)
    assert_color(panel["bordercolor"], CLEAR)
    assert panel["saved_attribute_attributes"]["bgfillcolor"]["expression"] == "themecolor.live_lcd_bg"
    assert panel["rounded"] == 18 and panel["background"] == 1
    assert panel["presentation_rect"] == layout["presentation_rects"]["obj-7"]
    assert rrp["boxes"][-1]["box"]["id"] == "obj-7"

    # Root background state follows the user's latest save; legacy background
    # chain remains removed.
    assert "bgcolor" not in rrp
    assert "locked_bgcolor" not in rrp
    assert "editing_bgcolor" not in rrp
    assert rrp["saved_attribute_attributes"] == layout["root_attrs"]["saved_attribute_attributes"]
    for bid in BACKGROUND_BOXES:
        assert bid not in rrp_boxes, bid
    assert not any(
        (z.get("text") or "") in {
            "bgcolor", "live.colors", "route surface_bg", "surface_bg",
            "vexpr ($f1 * 0.35 + $f2 *0.65)", "colorize background", "R",
        }
        for z in rrp_boxes.values()
    )
    live_this = [
        h["box"] for h in rrp["boxes"]
        if h["box"].get("text") == "live.thisdevice"
    ]
    assert sorted(b["id"] for b in live_this) == sorted(["obj-40", collapse_ids["live_this"]]), [b["id"] for b in live_this]
    root_cords_final = cord_set(rrp["lines"])
    assert "obj-41" not in rrp_boxes
    assert (("obj-40", 0), (d250_id, 0)) in root_cords_final
    assert ((d250_id, 0), (hub_id, 0)) in root_cords_final
    assert ((d250_id, 0), (pr_id, 0)) in root_cords_final
    assert ((d250_id, 0), (legacy_pattr_id, 0)) in root_cords_final
    assert ((legacy_pattr_id, 0), (legacy_pre_id, 0)) in root_cords_final
    assert ((legacy_pre_id, 0), (hub_id, 0)) in root_cords_final
    assert ((hub_id, 0), (legacy_pattr_id, 0)) in root_cords_final
    assert "@thru 1 @autorestore 0" in pr_box["text"]
    legacy_pr_box = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}[legacy_pattr_id]
    assert legacy_pr_box["text"] == "pattr m8mod_maps @invisible 1 @thru 1 @autorestore 0"
    assert legacy_pr_box["varname"] == "m8mod_maps"
    assert legacy_pr_box["restore"] == ["M8MOD1:%7B%7D"]
    assert legacy_pr_box["saved_object_attributes"]["parameter_enable"] == 1

    # all nested patch canvases black, comments readable
    nested_root = [b["patcher"] for _, b in iter_boxes(rrp) if "patcher" in b]
    assert nested_root
    for sub in nested_root:
        assert_color(sub.get("bgcolor"), BLACK)
    nested_mb = [b["patcher"] for _, b in iter_boxes(rmp) if "patcher" in b]
    assert len(nested_mb) == 7, len(nested_mb)
    for sub in nested_mb:
        assert_color(sub.get("bgcolor"), BLACK)
    for label, patcher in (("root", rrp), ("mapbutton", rmp)):
        for tr, box in iter_boxes(patcher):
            if box.get("maxclass") == "comment":
                assert_color(box.get("textcolor"), WHITE_60)

    numboxes = [h["box"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.numbox"]
    assert len(numboxes) == 16
    assert len([b for b in numboxes if b.get("varname", "").startswith("Curve")]) == 8
    assert len([b for b in numboxes if b.get("varname", "").startswith("mapmods_macro_")]) == 8
    assert not any(h["box"].get("maxclass") == "live.dial" for h in rrp["boxes"])
    for box in numboxes:
        assert_color(box["bordercolor"], WHITE_20)
        assert_color(box["focusbordercolor"], WHITE_20)
        assert_color(box["textcolor"], WHITE_60)
        assert_color(box["activetricolor"], CYAN)
        assert_color(box["activetricolor2"], CYAN)
        assert_color(box["activeslidercolor"], CYAN)
        assert_color(box["tricolor2"], MUTED_GREY)
        if box.get("varname", "").startswith("mapmods_macro_"):
            assert box.get("appearance") == 2, box.get("id")
            assert_color(box["activebgcolor"], LCD_BG_FALLBACK)
        else:
            assert box.get("appearance") == 1, box.get("id")
            assert_color(box["activebgcolor"], CLEAR)

    # dynamic theme checks
    allowed_root_dyn = {DYN_YELLOW, DYN_BLUE, DYN_DARK, DYN_TEXT, DYN_INACTIVE}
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

    # Native dynamic-theme attribute expressions (no loadbang colour boxes).
    numbox_ids = [h["box"]["id"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.numbox"]
    assert len(numbox_ids) == 16
    assert colour_attrs_targeting(rrp, numbox_ids) == {}
    for bid in numbox_ids:
        box = top_box(rrp, bid)
        expected_expr = (
            MACRO_SLIDER_THEME_EXPRESSIONS
            if box.get("varname", "").startswith("mapmods_macro_")
            else NUMBOX_THEME_EXPRESSIONS
        )
        assert color_expressions(box) == expected_expr, bid
    assert colour_attrs_targeting(rrp, ["obj-7"]) == {}
    assert color_expressions(panel) == {"bgfillcolor": "themecolor.live_lcd_bg"}
    assert colour_attrs_targeting(rrp, ["obj-7"]) == {}

    # No colour loadbang / startup colour-message blocks remain.
    for label, patcher in (("root", rrp), ("mapbutton", rmp)):
        assert not any(
            box.get("maxclass") == "newobj" and box.get("text") == "loadbang"
            for _, box in iter_boxes(patcher)
        ), label
    for msg in all_message_texts(rrp):
        assert not re.findall(r'"[^"]*"', msg), ("root colour message", msg)
    for mr in ("p color", "p changeButtonStates", "p Mapping"):
        patcher = find_box_by_text(rmp, mr)["patcher"]
        seen = set()
        for h in patcher["boxes"]:
            box = h["box"]
            if box.get("maxclass") != "message":
                continue
            txt = box.get("text", "")
            quoted = re.findall(r'"[^"]*"', txt)
            if not quoted:
                continue
            if mr in ("p changeButtonStates", "p Mapping"):
                raise AssertionError(("unexpected colour message", mr, box.get("id"), txt))
            assert len(quoted) == 1 and quoted[0] in (DYN_YELLOW, DYN_DARK, DYN_TEXT, DYN_TEXT_BG), (mr, box.get("id"), txt)
            seen.add(quoted[0])
        if mr == "p color":
            assert DYN_YELLOW in seen and DYN_DARK in seen, (mr, seen)
        else:
            assert seen == set(), (mr, seen)



    # no polling added for track recovery
    assert count_poll_objects(rrp) == [], count_poll_objects(rrp)
    assert count_poll_objects(rmp) == [("obj-16", "qmetro 200")], count_poll_objects(rmp)

    # no legacy palette values remain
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
        [0.094118, 0.117647, 0.160784, 0.0],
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
                    assert tuple(value) not in banned_tuples, (label, tr, box.get("id"), key, value)
                if box.get("maxclass") == "message":
                    txt = box.get("text", "")
                    for frag in (
                        "0.27 0.29 0.31", "0.28 0.84 1.", "0.09 0.12 0.14",
                        "0.4 0.4 0.4 0.6", "0.14902", "1. 1. 1. 0.2",
                        "0. 0. 0. 0.15",
                    ):
                        assert frag not in txt, (label, tr, txt, frag)

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(new_bytes)
    print(f"built: {TARGET} ({len(new_bytes)} bytes, sha256={sha256(new_bytes)})")
    print(f"boxes: root={len(rrp['boxes'])}, mapbutton={len(rmp['boxes'])}, pMapping={len(re_pm['boxes'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
