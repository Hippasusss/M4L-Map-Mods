"""Shared MapButton patcher loader and verification for both devices."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from build_common import (
    assert_color,
    cord_set,
    find_box_by_text,
    find_p_mapping,
    iter_boxes,
    top_box,
    apply_mapbutton_layout,
    verify_mapbutton_layout,
)

ROOT = Path(__file__).resolve().parent.parent
SHARED_MAPBUTTON_PATH = ROOT / "shared" / "base" / "MapMods.MapButton.maxpat"

FALLBACK_TEXT = "0."
CONTROL_FALLBACK_IDS = (
    ("obj-22",),
    ("p Mapping", "obj-63"),
    ("p Mapping", "obj-65"),
    ("patcher Range~", "obj-27"),
)

BLACK = [0.094118, 0.094118, 0.094118, 1.0]
YELLOW = [0.956863, 0.694118, 0.4, 1.0]
CLEAR = [0.0, 0.0, 0.0, 0.0]
DARK_TEXT = [0.0, 0.0, 0.0, 1.0]
WHITE_60 = [1.0, 1.0, 1.0, 0.6]

DYN_YELLOW = '"LCD Text / Icon"'
DYN_BLUE = '"LCD Text / Icon Variant"'
DYN_DARK = '"LCD Background"'
DYN_TEXT = '"Text / Icon"'
DYN_TEXT_BG = '"Text Background"'
DYN_INACTIVE = '"LCD Text / Icon (Inactive)"'


def color_expressions(box):
    out = {}
    for key, value in box.get("saved_attribute_attributes", {}).items():
        if key == "valueof":
            continue
        if isinstance(value, dict) and isinstance(value.get("expression"), str) and value["expression"]:
            out[key] = value["expression"]
    return out


def _fallback_box(mp, path):
    if path == "obj-22":
        return top_box(mp, path)
    if path == "p Mapping":
        return find_p_mapping(mp)[1]["patcher"]
    if path == "patcher Range~":
        return find_box_by_text(mp, path)["patcher"]
    raise AssertionError(path)


def _set_fallback_value(mp, fallback_value):
    for path_id in CONTROL_FALLBACK_IDS:
        if len(path_id) == 1:
            box = top_box(mp, path_id[0])
        elif path_id[0] == "p Mapping":
            box = top_box(find_p_mapping(mp)[1]["patcher"], path_id[1])
        elif path_id[0] == "patcher Range~":
            rangep = find_box_by_text(mp, path_id[0])["patcher"]
            box = top_box(rangep, path_id[1])
        else:
            raise AssertionError(path_id)
        assert box.get("maxclass") == "message", (path_id, box.get("maxclass"))
        box["text"] = str(fallback_value)


def load_shared_mapbutton_patcher(fallback_value):
    """Load the canonical MapButton patcher, set its load fallback, apply layout."""
    raw = json.loads(SHARED_MAPBUTTON_PATH.read_text(encoding="utf-8"))
    assert set(raw) == {"patcher"}, raw.keys()
    mb = copy.deepcopy(raw)
    mp = mb["patcher"]
    _set_fallback_value(mp, fallback_value)
    apply_mapbutton_layout(mp, {})
    verify_shared_mapbutton_patcher(mp, fallback_value)
    return mb


def verify_shared_mapbutton_patcher(mp, fallback_value):
    verify_mapbutton_layout(mp, {})

    assert_color(mp.get("bgcolor"), BLACK)
    assert_color(mp.get("editing_bgcolor"), BLACK)

    expected_root_ids = {
        "obj-1", "obj-4", "obj-9", "obj-11", "obj-12", "obj-13",
        "obj-15", "obj-19", "obj-20", "obj-22", "obj-26", "obj-28",
        "obj-29", "obj-284", "obj-294", "obj-304",
    }
    assert {h["box"]["id"] for h in mp["boxes"]} == expected_root_ids

    root_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"]
         if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in root_inlets] == ["obj-1", "obj-284"], root_inlets
    root_outlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"]
         if h["box"].get("maxclass") == "outlet"]
    )
    assert [x[1] for x in root_outlets] == ["obj-304"], root_outlets
    assert top_box(mp, "obj-304")["patching_rect"] == [53.5, 167.0, 25.0, 25.0]

    # Fallback messages for the initial mapped value are device-specific and
    # injected from the builder constants.
    assert top_box(mp, "obj-22")["text"] == str(fallback_value)
    mapping_box = find_p_mapping(mp)[1]
    assert mapping_box["numinlets"] == 4
    assert mapping_box["numoutlets"] == 4
    assert mapping_box.get("outlettype") == ["", "", "", ""]
    pm = mapping_box["patcher"]
    assert top_box(pm, "obj-63")["text"] == str(fallback_value)
    assert top_box(pm, "obj-65")["text"] == str(fallback_value)
    rangep = find_box_by_text(mp, "patcher Range~")["patcher"]
    assert top_box(rangep, "obj-27")["text"] == str(fallback_value)

    # p Mapping: minimal SlotStore graph.
    expected_pm_ids = {
        "obj-1", "obj-2", "obj-4", "obj-9", "obj-10", "obj-12", "obj-18",
        "obj-20", "obj-39", "obj-57", "obj-58", "obj-61", "obj-62", "obj-63",
        "obj-65", "obj-121", "obj-285", "obj-286", "obj-287", "obj-288",
        "obj-290",
    }
    assert {h["box"]["id"] for h in pm["boxes"]} == expected_pm_ids
    assert len(pm["boxes"]) == 21 and len(pm["lines"]) == 26
    pm_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in pm["boxes"]
         if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in pm_inlets] == ["obj-12", "obj-10", "obj-20", "obj-285"], pm_inlets
    pm_outlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in pm["boxes"]
         if h["box"].get("maxclass") == "outlet"]
    )
    assert [x[1] for x in pm_outlets] == ["obj-1", "obj-9", "obj-4", "obj-39"], pm_outlets
    assert pm.get("rect") == [34.0, 95.0, 1444.0, 853.0]

    js_box = top_box(pm, "obj-286")
    assert js_box["text"] == "js SlotStore.js"
    assert js_box["numinlets"] == 8 and js_box["numoutlets"] == 8
    assert top_box(pm, "obj-121").get("saved_object_attributes", {}).get("_persistence") == 1
    assert "delay 2200" not in json.dumps(pm)

    pm_cords = cord_set(pm["lines"])
    for cord in (
        (("obj-2", 0), ("obj-61", 0)),
        (("obj-2", 0), ("obj-62", 0)),
        (("obj-61", 0), ("obj-58", 0)),
        (("obj-61", 1), ("obj-63", 0)),
        (("obj-62", 0), ("obj-65", 0)),
        (("obj-12", 0), ("obj-58", 1)),
        (("obj-12", 0), ("obj-63", 1)),
        (("obj-12", 0), ("obj-65", 1)),
        (("obj-63", 0), ("obj-58", 1)),
        (("obj-58", 0), ("obj-121", 0)),
        (("obj-65", 0), ("obj-121", 0)),
        (("obj-286", 0), ("obj-18", 1)),
        (("obj-286", 0), ("obj-1", 0)),
        (("obj-18", 0), ("obj-286", 1)),
        (("obj-57", 0), ("obj-286", 2)),
        (("obj-20", 0), ("obj-57", 0)),
        (("obj-20", 0), ("obj-286", 7)),
        (("obj-10", 0), ("obj-286", 3)),
        (("obj-285", 0), ("obj-286", 5)),
        (("obj-287", 0), ("obj-286", 4)),
        (("obj-290", 0), ("obj-286", 6)),
        (("obj-286", 1), ("obj-288", 0)),
        (("obj-286", 5), ("obj-121", 1)),
        (("obj-286", 7), ("obj-39", 0)),
        (("obj-286", 4), ("obj-9", 0)),
        (("obj-286", 6), ("obj-4", 0)),
    ):
        assert cord in pm_cords, cord
    for bad in ("obj-6", "obj-8", "obj-14", "obj-15", "obj-16", "obj-21", "obj-22",
                "obj-23", "obj-24", "obj-25", "obj-26", "obj-28", "obj-29",
                "obj-33", "obj-34", "obj-35", "obj-36", "obj-37", "obj-40",
                "obj-41", "obj-42", "obj-43", "obj-44", "obj-45", "obj-46",
                "obj-47", "obj-48", "obj-49", "obj-50", "obj-51", "obj-52",
                "obj-53", "obj-54", "obj-55", "obj-56", "obj-59", "obj-60",
                "obj-64", "obj-66", "obj-68", "obj-69", "obj-71", "obj-84",
                "obj-108", "obj-139", "obj-141", "obj-142", "obj-143"):
        assert bad not in {h["box"]["id"] for h in pm["boxes"]}, ("p Mapping dead box", bad)

    # Root MapButton wiring.
    mb_cords = cord_set(mp["lines"])
    for cord in (
        (("obj-1", 0), ("obj-22", 1)),
        (("obj-1", 0), ("obj-28", 0)),
        (("obj-4", 0), ("obj-19", 0)),
        (("obj-9", 0), ("obj-15", 0)),
        (("obj-9", 1), ("obj-11", 0)),
        (("obj-11", 0), ("obj-13", 0)),
        (("obj-11", 1), ("obj-13", 1)),
        (("obj-12", 0), ("obj-20", 0)),
        (("obj-12", 0), ("obj-22", 0)),
        (("obj-12", 0), ("obj-26", 0)),
        (("obj-13", 0), ("obj-19", 0)),
        (("obj-15", 0), ("obj-294", 0)),
        (("obj-19", 0), ("obj-11", 0)),
        (("obj-19", 0), ("obj-29", 2)),
        (("obj-19", 1), ("obj-12", 0)),
        (("obj-20", 0), ("obj-28", 2)),
        (("obj-22", 0), ("obj-28", 0)),
        (("obj-26", 0), ("obj-28", 1)),
        (("obj-28", 0), ("obj-29", 0)),
        (("obj-28", 1), ("obj-304", 0)),
        (("obj-29", 0), ("obj-28", 3)),
        (("obj-29", 1), ("obj-4", 0)),
        (("obj-29", 1), ("obj-9", 0)),
        (("obj-29", 2), ("obj-19", 0)),
        (("obj-29", 3), ("obj-19", 0)),
        (("obj-284", 0), ("obj-29", 3)),
        (("obj-294", 0), ("obj-29", 1)),
    ):
        assert cord in mb_cords, cord

    # p changeButtonStates
    cbs = find_box_by_text(mp, "p changeButtonStates")["patcher"]
    for dead in (
        "obj-11", "obj-12", "obj-14", "obj-3", "obj-21", "obj-24", "obj-6",
        "obj-10", "obj-4", "obj-18", "obj-5", "obj-7", "obj-9", "obj-15",
        "obj-20", "obj-22", "obj-23",
    ):
        assert all(h["box"]["id"] != dead for h in cbs["boxes"]), ("changeButtonStates dead box", dead)
    cbs_outlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"])
        for h in cbs["boxes"] if h["box"].get("maxclass") == "outlet"
    )
    assert [x[1] for x in cbs_outlets] == ["obj-37", "obj-19"], cbs_outlets
    cbs_cords = cord_set(cbs["lines"])
    for cord in (
        (("obj-35", 0), ("obj-1", 0)),
        (("obj-1", 0), ("obj-8", 0)),
        (("obj-1", 0), ("obj-13", 0)),
        (("obj-8", 1), ("obj-19", 0)),
        (("obj-46", 0), ("obj-295", 0)),
        (("obj-295", 0), ("obj-296", 0)),
        (("obj-295", 0), ("obj-297", 0)),
        (("obj-296", 0), ("obj-37", 0)),
        (("obj-297", 0), ("obj-37", 0)),
        (("obj-31", 0), ("obj-298", 0)),
        (("obj-298", 0), ("obj-299", 0)),
        (("obj-298", 0), ("obj-300", 0)),
        (("obj-299", 0), ("obj-37", 0)),
        (("obj-300", 0), ("obj-37", 0)),
    ):
        assert cord in cbs_cords, cord
    for bad_cord in (
        (("obj-18", 0), ("obj-37", 0)),
        (("obj-46", 0), ("obj-37", 0)),
        (("obj-31", 0), ("obj-37", 0)),
        (("obj-9", 2), ("obj-15", 0)),
        (("obj-31", 0), ("obj-15", 0)),
    ):
        assert bad_cord not in mb_cords, bad_cord

    # Range~ scaling/ready path.
    for dead in (
        "obj-26", "obj-29", "obj-30", "obj-34", "obj-74", "obj-75",
        "obj-76", "obj-77", "obj-73", "obj-32", "obj-62", "obj-35",
        "obj-33", "obj-36", "obj-70", "obj-71", "obj-72", "obj-37",
        "obj-1", "obj-5", "obj-15", "obj-16", "obj-24", "obj-40",
        "obj-41", "obj-42", "obj-18", "obj-25", "obj-28", "obj-54",
    ):
        assert all(h["box"]["id"] != dead for h in rangep["boxes"]), ("Range~ dead box", dead)
    range_inlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"])
        for h in rangep["boxes"] if h["box"].get("maxclass") == "inlet"
    )
    assert [x[1] for x in range_inlets] == ["obj-22", "obj-8", "obj-6", "obj-51"], range_inlets
    range_outlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"])
        for h in rangep["boxes"] if h["box"].get("maxclass") == "outlet"
    )
    assert [x[1] for x in range_outlets] == ["obj-19", "obj-301"], range_outlets
    range_cords = cord_set(rangep["lines"])
    for cord in (
        (("obj-133", 0), ("obj-302", 0)),
        (("obj-302", 1), ("obj-60", 0)),
        (("obj-302", 0), ("obj-301", 0)),
        (("obj-133", 1), ("obj-303", 0)),
        (("obj-303", 1), ("obj-59", 0)),
        (("obj-303", 0), ("obj-301", 0)),
        (("obj-69", 0), ("obj-19", 0)),
    ):
        assert cord in range_cords, cord
    assert not any(
        str(h["box"].get("text", "")).startswith("delay") for h in rangep["boxes"]
    )

    # Styling and dynamic theme bindings.
    x_btn = top_box(mp, "obj-15")
    assert x_btn["maxclass"] == "live.text" and x_btn.get("text") == "X"
    assert x_btn.get("appearance") == 2 and x_btn.get("texton") == "x"
    assert x_btn.get("fontsize") == 6.0 and x_btn.get("mode") == 0
    assert x_btn.get("hidden") == 1 and x_btn.get("usepicture") == 1
    assert x_btn.get("pictures") == ["multimap-unmap.svg", "multimap-unmap.svg"]
    assert x_btn.get("remapsvgcolors") == 1 and x_btn.get("usesvgviewbox") == 1
    assert x_btn.get("presentation_rect") == [84.0, 1.0, 15.0, 15.0]
    for key in (
        "bgcolor", "bgoncolor", "activebgcolor", "activebgoncolor",
        "lcdbgcolor", "inactivelcdcolor",
    ):
        assert_color(x_btn[key], CLEAR)
    for key in (
        "lcdcolor", "textcolor", "activetextcolor", "activetextoncolor",
        "bordercolor", "focusbordercolor",
    ):
        assert_color(x_btn[key], YELLOW)

    map_btn = top_box(mp, "obj-19")
    assert map_btn["maxclass"] == "live.text" and map_btn.get("text") == "Map"
    for key in ("fontname", "fontface", "fontsize"):
        assert key not in map_btn, (key, map_btn.get(key))
    for key, value in (
        ("activebgcolor", CLEAR), ("activebgoncolor", YELLOW),
        ("bgcolor", CLEAR), ("bgoncolor", CLEAR),
        ("bordercolor", YELLOW), ("focusbordercolor", YELLOW),
        ("textcolor", YELLOW), ("activetextcolor", YELLOW),
        ("activetextoncolor", DARK_TEXT),
    ):
        assert_color(map_btn[key], value)

    for bid in ("obj-20", "obj-26"):
        box = top_box(mp, bid)
        assert_color(box["activebgcolor"], CLEAR)
        assert_color(box["activetricolor"], YELLOW)
        assert_color(box["activetricolor2"], YELLOW)
        assert_color(box["bordercolor"], CLEAR)
        assert_color(box["focusbordercolor"], CLEAR)
        assert_color(box["textcolor"], YELLOW)
        assert_color(box["tricolor2"], YELLOW)

    grad = top_box(rangep, "obj-27")
    assert_color(grad["bgcolor"], YELLOW)
    assert_color(grad["bgcolor2"], BLACK)
    assert_color(grad["bgfillcolor_color"], BLACK)
    assert_color(grad["bgfillcolor_color1"], YELLOW)
    assert_color(grad["bgfillcolor_color2"], BLACK)

    def collect_cords(patcher):
        out = []
        for h in patcher.get("lines", []):
            if "color" in h["patchline"]:
                out.append(h["patchline"]["color"])
        for h in patcher.get("boxes", []):
            if "patcher" in h["box"]:
                out.extend(collect_cords(h["box"]["patcher"]))
        return out

    assert collect_cords(mp) == [], collect_cords(mp)

    allowed_mb_dyn = {DYN_YELLOW, DYN_DARK, DYN_TEXT, DYN_TEXT_BG}

    def all_message_texts(patcher):
        out = []
        for h in patcher["boxes"]:
            box = h["box"]
            if box.get("maxclass") == "message":
                out.append(box.get("text", ""))
            if "patcher" in box:
                out.extend(all_message_texts(box["patcher"]))
        return out

    for msg in all_message_texts(mp):
        assert ";" not in msg, ("semicolon colour message", msg)
        for quoted in re.findall(r'"[^"]*"', msg):
            assert quoted in allowed_mb_dyn, (quoted, msg)
    for banned in (DYN_BLUE, DYN_INACTIVE):
        assert banned not in json.dumps(mp), banned

    map_expr_expected = {
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextcolor": "themecolor.live_lcd_control_fg",
        "activetextoncolor": "themecolor.live_lcd_bg",
        "activebgoncolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    }
    assert color_expressions(map_btn) == map_expr_expected
    x_expr_expected = {
        "lcdcolor": "themecolor.live_lcd_control_fg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextcolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    }
    assert color_expressions(x_btn) == x_expr_expected
    minmax_expr_expected = {
        "bgcolor": "themecolor.live_lcd_bg",
        "activebgcolor": "themecolor.live_lcd_bg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetricolor": "themecolor.live_lcd_control_fg",
        "activetricolor2": "themecolor.live_lcd_control_fg",
        "tricolor2": "themecolor.live_lcd_control_fg",
    }
    for bid in ("obj-20", "obj-26"):
        assert color_expressions(top_box(mp, bid)) == minmax_expr_expected, bid

    colour_p = find_box_by_text(mp, "p color")["patcher"]
    set_msgs = sorted(
        h["box"].get("text", "") for h in colour_p["boxes"]
        if h["box"].get("maxclass") == "message"
    )
    assert any(m.endswith(DYN_YELLOW) for m in set_msgs), set_msgs
    assert any(m.endswith(DYN_DARK) for m in set_msgs), set_msgs
    pm_color_msgs = sorted(
        h["box"].get("text", "") for h in pm["boxes"]
        if h["box"].get("maxclass") == "message"
    )
    assert pm_color_msgs == [str(fallback_value), str(fallback_value)], pm_color_msgs

    assert not any(
        box.get("maxclass") == "newobj" and box.get("text") == "loadbang"
        for _, box in iter_boxes(mp)
    )
    nested = [b["patcher"] for _, b in iter_boxes(mp) if "patcher" in b]
    assert len(nested) == 7, len(nested)
    for sub in nested:
        assert_color(sub.get("bgcolor"), BLACK)
    for _, box in iter_boxes(mp):
        if box.get("maxclass") == "comment":
            assert_color(box.get("textcolor"), WHITE_60)
