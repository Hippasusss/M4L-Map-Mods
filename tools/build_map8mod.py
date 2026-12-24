#!/usr/bin/env python3
"""Rebuild Map8Mod.amxd from the factory Map8 device.

Ports the MultiMapMod architecture to Map8:
  * persistent, path-aware mapping registry in [pattr m8mod_maps] plus
    device-local ---m8mod_* hub/slot messaging and per-slot resolver JS
  * event-driven track-reorder recovery: root live.path/live.observer watches
    tracks/return_tracks (no polling), and SlotStore directly
    reasserts non-zero target ids into the zero-dropping live.remote~ filter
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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
TARGET = ROOT / "dist" / "Map8Mod.amxd"
BASE = ROOT / "base" / "Map8.amxd"
HUB_JS_PATH = SRC / "Map8Mod.MappingHub.js"
SLOT_JS_PATH = SRC / "Map8Mod.SlotStore.js"
FMT_JS_PATH = SRC / "stringFormat.js"
UNMAP_SVG_PATH = ROOT / "base" / "multimap-unmap.svg"
MAX_LAYOUT_PATH = ROOT / "base" / "UserLayout.json"
MB_LAYOUT_PATH = ROOT / "base" / "MapButtonLayout.json"
MB_LAYOUT_ALIASES = {f"obj-{i}": f"obj-{i - 150}" for i in range(284, 301)}

BASE_ENTRY = "Map8_macronames.amxd"
MB_ENTRY = "M4L.MapButtonMultiSingle.maxpat"
HUB_NAME = "Map8Mod.MappingHub.js"
SLOT_NAME = "Map8Mod.SlotStore.js"
S_HUB = "---m8mod_hub"
S_REPLY = "---m8mod_hub_reply"
S_TRACKS = "---m8mod_tracks"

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
DYN_INACTIVE = '"LCD Text / Icon (Inactive)"'


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def parse_amxd(data: bytes):
    assert data[:4] == b"ampf"
    version, tag = struct.unpack("<I4s", data[4:12])
    assert version == 4 and tag == b"aaaa"
    assert data[12:16] == b"meta"
    meta_size = struct.unpack("<I", data[16:20])[0]
    ptch_off = 20 + meta_size
    assert data[ptch_off : ptch_off + 4] == b"ptch"
    ptch_size = struct.unpack("<I", data[ptch_off + 4 : ptch_off + 8])[0]
    payload_start = ptch_off + 8
    assert payload_start + ptch_size == len(data)
    ptch_payload = data[payload_start : payload_start + ptch_size]
    magic, const, flags, content_size = struct.unpack(">4sIII", ptch_payload[:16])
    assert magic == b"mx@c" and const == 16 and flags == 0
    content = ptch_payload[:content_size]
    dlst = ptch_payload[content_size:]
    assert dlst[:4] == b"dlst" and struct.unpack(">I", dlst[4:8])[0] == len(dlst)
    pos = 8
    entries = []
    while pos < len(dlst):
        assert dlst[pos : pos + 4] == b"dire"
        dire_size = struct.unpack(">I", dlst[pos + 4 : pos + 8])[0]
        body = dlst[pos + 8 : pos + dire_size]
        assert pos + dire_size <= len(dlst)
        sub = 0
        fields = {}
        while sub < len(body):
            stag = body[sub : sub + 4]
            ssize = struct.unpack(">I", body[sub + 4 : sub + 8])[0]
            fields[stag] = body[sub + 8 : sub + ssize]
            sub += ssize
        assert sub == len(body)
        e = {
            "name": fields[b"fnam"].rstrip(b"\0").decode("utf-8"),
            "type": fields[b"type"].decode("ascii"),
            "sz32": struct.unpack(">I", fields[b"sz32"])[0],
            "of32": struct.unpack(">I", fields[b"of32"])[0],
            "vers": struct.unpack(">I", fields[b"vers"])[0],
            "flag": struct.unpack(">I", fields[b"flag"])[0],
            "mdat": struct.unpack(">I", fields[b"mdat"])[0],
        }
        e["payload"] = content[e["of32"] : e["of32"] + e["sz32"]]
        assert len(e["payload"]) == e["sz32"]
        entries.append(e)
        pos += dire_size
    assert pos == len(dlst)
    assert entries[0]["of32"] == 16
    expected = 16
    for e in entries:
        assert e["of32"] == expected, (e["name"], e["of32"], expected)
        expected += e["sz32"]
    assert expected == len(content)
    return data[:ptch_off], entries


def pad4(payload: bytes) -> bytes:
    return payload + b"\0" * ((-len(payload)) % 4)


def chunk(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack(">I", 8 + len(payload)) + payload


def u32_chunk(tag: bytes, value: int) -> bytes:
    return chunk(tag, struct.pack(">I", value))


def build_amxd(header_to_ptch: bytes, entries) -> bytes:
    content_parts = []
    dire_chunks = []
    offset = 16
    for e in entries:
        payload = e["payload"]
        dire_payload = b"".join(
            [
                chunk(b"type", e["type"].encode("ascii")),
                chunk(b"fnam", pad4(e["name"].encode("utf-8") + b"\0")),
                u32_chunk(b"sz32", len(payload)),
                u32_chunk(b"of32", offset),
                u32_chunk(b"vers", e["vers"]),
                u32_chunk(b"flag", e["flag"]),
                u32_chunk(b"mdat", e["mdat"]),
            ]
        )
        dire_chunks.append(chunk(b"dire", dire_payload))
        content_parts.append(payload)
        offset += len(payload)
    content_size = 16 + sum(len(p) for p in content_parts)
    content = struct.pack(">4sII", b"mx@c", 16, 0) + struct.pack(">I", content_size) + b"".join(content_parts)
    dlst = chunk(b"dlst", b"".join(dire_chunks))
    ptch_payload = content + dlst
    return header_to_ptch + b"ptch" + struct.pack("<I", len(ptch_payload)) + ptch_payload


def all_ids(obj):
    ids = []

    def walk(patcher):
        for holder in patcher.get("boxes", []):
            box = holder["box"]
            ids.append(box["id"])
            if "patcher" in box:
                walk(box["patcher"])

    walk(obj["patcher"])
    return ids


class IdAlloc:
    def __init__(self, existing):
        nums = [int(m.group(1)) for m in (re.match(r"obj-(\d+)$", x) for x in existing) if m]
        self.n = max(nums + [0]) + 1

    def take(self):
        v = f"obj-{self.n}"
        self.n += 1
        return v


def newobj(bid, text, rect, numinlets=1, numoutlets=1, outlettype=None):
    return {
        "box": {
            "fontname": "Arial Bold",
            "fontsize": 10.0,
            "id": bid,
            "maxclass": "newobj",
            "numinlets": numinlets,
            "numoutlets": numoutlets,
            "outlettype": outlettype if outlettype is not None else [""],
            "patching_rect": rect,
            "style": "",
            "text": text,
        }
    }


def newmsg(bid, text, rect, numinlets=2):
    return {
        "box": {
            "fontname": "Arial Bold",
            "fontsize": 10.0,
            "id": bid,
            "maxclass": "message",
            "numinlets": numinlets,
            "numoutlets": 1,
            "outlettype": [""],
            "patching_rect": rect,
            "style": "",
            "text": text,
        }
    }


def inlet_box(bid, rect):
    return {
        "box": {
            "id": bid,
            "maxclass": "inlet",
            "numinlets": 0,
            "numoutlets": 1,
            "outlettype": [""],
            "patching_rect": rect,
        }
    }


def line(src, src_out, dst, dst_in, disabled=0):
    return {
        "patchline": {
            "source": [src, src_out],
            "destination": [dst, dst_in],
            "disabled": disabled,
            "hidden": 0,
        }
    }


def cord_set(lines):
    return {
        (tuple(l["patchline"]["source"]), tuple(l["patchline"]["destination"]))
        for l in lines
    }


def remove_patcher_boxes(patcher, ids):
    """Remove boxes by id and every patch cord touching them."""
    ids = set(ids)
    present = {h["box"]["id"] for h in patcher.get("boxes", [])}
    assert ids <= present, sorted(ids - present)
    patcher["boxes"] = [h for h in patcher.get("boxes", []) if h["box"]["id"] not in ids]
    patcher["lines"] = [
        l for l in patcher.get("lines", [])
        if l["patchline"]["source"][0] not in ids
        and l["patchline"]["destination"][0] not in ids
    ]
    remaining = {h["box"]["id"] for h in patcher.get("boxes", [])}
    for l in patcher.get("lines", []):
        pl = l["patchline"]
        assert pl["source"][0] in remaining, pl
        assert pl["destination"][0] in remaining, pl


def find_p_mapping(mb_patcher):
    matches = []

    def walk(patcher, trail):
        for holder in patcher.get("boxes", []):
            box = holder["box"]
            if box.get("text") == "p Mapping" and "patcher" in box:
                matches.append((trail + "/" + box["id"], box))
            if "patcher" in box:
                walk(box["patcher"], trail + "/" + box["id"])

    walk(mb_patcher, "")
    assert len(matches) == 1, len(matches)
    return matches[0]


def assert_color(actual, expected, tol=1e-5):
    assert isinstance(actual, list) and len(actual) == 4, (actual, expected)
    assert all(isinstance(v, (int, float)) for v in actual), (actual, expected)
    assert all(abs(a - b) <= tol for a, b in zip(actual, expected)), (actual, expected)


def set_color(box, key, value, old=None):
    if old is not None:
        assert_color(box.get(key), old)
    box[key] = list(value)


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


def set_msg(box, old, new=None):
    assert box.get("maxclass") == "message", box
    assert box.get("text") == old, (box.get("id"), box.get("text"), old)
    if new is not None:
        box["text"] = new


def top_box(patcher, bid):
    matches = [h["box"] for h in patcher.get("boxes", []) if h["box"].get("id") == bid]
    assert len(matches) == 1, (bid, len(matches))
    return matches[0]


def find_box_by_text(patcher, text):
    matches = []

    def walk(p):
        for h in p.get("boxes", []):
            box = h["box"]
            if box.get("text") == text:
                matches.append(box)
            if "patcher" in box:
                walk(box["patcher"])

    walk(patcher)
    assert len(matches) == 1, (text, len(matches))
    return matches[0]


def patcher_stats(patcher):
    boxes = 0
    lines = 0

    def walk(p):
        nonlocal boxes, lines
        boxes += len(p.get("boxes", []))
        lines += len(p.get("lines", []))
        for holder in p.get("boxes", []):
            box = holder["box"]
            if "patcher" in box:
                walk(box["patcher"])

    walk(patcher)
    return boxes, lines


def iter_boxes(patcher, trail=""):
    for holder in patcher.get("boxes", []):
        box = holder["box"]
        tr = trail + "/" + box.get("id", "?")
        yield tr, box
        if "patcher" in box:
            yield from iter_boxes(box["patcher"], tr)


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
        box["appearance"] = 1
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


def recolour_mapbutton(mp):
    stats_before = patcher_stats(mp)

    assert_color(mp.get("bgcolor"), [0.094118, 0.117647, 0.137255, 1.0])
    mp["bgcolor"] = list(BLACK)
    mp["editing_bgcolor"] = list(BLACK)

    x_btn = top_box(mp, "obj-15")
    assert x_btn["maxclass"] == "live.text" and x_btn.get("text") == "X"
    assert x_btn.get("appearance") == 2, x_btn.get("appearance")
    assert x_btn.get("texton") == "x", x_btn.get("texton")
    assert x_btn.get("fontsize") == 6.0, x_btn.get("fontsize")
    assert x_btn.get("mode") == 0, x_btn.get("mode")
    assert x_btn.get("hidden") == 1, x_btn.get("hidden")
    assert x_btn.get("usepicture") == 1, x_btn.get("usepicture")
    assert x_btn.get("pictures") == ["multimap-unmap.svg", "multimap-unmap.svg"], x_btn.get("pictures")
    assert x_btn.get("remapsvgcolors") == 1, x_btn.get("remapsvgcolors")
    assert x_btn.get("usesvgviewbox") == 1, x_btn.get("usesvgviewbox")
    assert x_btn.get("presentation_rect") == [84.0, 1.0, 15.0, 15.0], x_btn.get("presentation_rect")
    for bg_key in (
        "bgcolor", "bgoncolor", "activebgcolor", "activebgoncolor",
        "lcdbgcolor", "inactivelcdcolor",
    ):
        assert_color(x_btn[bg_key], CLEAR)
    for fg_key in (
        "lcdcolor", "textcolor", "activetextcolor", "activetextoncolor",
        "bordercolor", "focusbordercolor",
    ):
        assert_color(x_btn[fg_key], YELLOW)

    map_btn = top_box(mp, "obj-19")
    assert map_btn["maxclass"] == "live.text" and map_btn.get("text") == "Map"
    set_color(map_btn, "activebgcolor", CLEAR, old=[0.28, 0.84, 1.0, 0.0])
    set_color(map_btn, "activebgoncolor", YELLOW, old=[0.28, 0.84, 1.0, 1.0])
    set_color(map_btn, "activetextcolor", YELLOW, old=[1.0, 1.0, 1.0, 0.5])
    set_color(map_btn, "bgcolor", CLEAR, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "bgoncolor", CLEAR, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "bordercolor", YELLOW, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "focusbordercolor", YELLOW, old=[1.0, 1.0, 1.0, 0.2])
    set_color(map_btn, "textcolor", YELLOW, old=[1.0, 1.0, 1.0, 0.5])
    map_btn["activetextoncolor"] = list(DARK_TEXT)

    for bid in ("obj-20", "obj-26"):
        box = top_box(mp, bid)
        assert box["maxclass"] == "live.numbox"
        set_color(box, "activebgcolor", CLEAR, old=[0.0, 0.0, 0.0, 0.0])
        set_color(box, "activetricolor", YELLOW, old=CYAN_OLD)
        set_color(box, "activetricolor2", YELLOW, old=CYAN_OLD)
        set_color(box, "bordercolor", CLEAR, old=[0.27451, 0.294118, 0.309804, 1.0])
        set_color(box, "focusbordercolor", CLEAR, old=[1.0, 1.0, 1.0, 0.2])
        set_color(box, "textcolor", YELLOW, old=[1.0, 1.0, 1.0, 0.5])
        set_color(box, "tricolor2", YELLOW, old=MUTED_GREY)

    def recolour_lines(patcher):
        for line_holder in patcher.get("lines", []):
            pl = line_holder["patchline"]
            if "color" not in pl:
                continue
            assert pl["color"] == [0.784314, 0.145098, 0.023529, 0.9], (
                "unexpected cord colour", pl["color"]
            )
            pl["color"] = list(YELLOW_CORD)
        for h in patcher.get("boxes", []):
            if "patcher" in h["box"]:
                recolour_lines(h["box"]["patcher"])

    recolour_lines(mp)

    colour_p = find_box_by_text(mp, "p color")["patcher"]
    set_msg(top_box(colour_p, "obj-9"), "activebgoncolor 0.28 0.84 1. 0.5", f"activebgoncolor {MSG_YELLOW_05}")
    set_msg(top_box(colour_p, "obj-2"), "activebgoncolor 0.28 0.84 1. 1.", f"activebgoncolor {MSG_YELLOW_1}")

    mapping = find_box_by_text(mp, "p Mapping")["patcher"]
    set_msg(top_box(mapping, "obj-60"), "activebgcolor 0.28 0.84 1. 0.", f"activebgcolor {MSG_YELLOW_0}")
    set_msg(top_box(mapping, "obj-59"), "activebgcolor 0.28 0.84 1. 1.", f"activebgcolor {MSG_YELLOW_1}")
    set_msg(top_box(mapping, "obj-43"), "activetextcolor 0.09 0.12 0.14 1.", f"activetextcolor {MSG_BLACK}")
    set_msg(top_box(mapping, "obj-42"), "activetextcolor 1. 1. 1. 0.5", f"activetextcolor {MSG_YELLOW_1}")

    rangep = find_box_by_text(mp, "patcher Range~")["patcher"]
    grad = top_box(rangep, "obj-27")
    assert grad.get("maxclass") == "message" and grad.get("text") == "0.22041", grad.get("text")
    set_color(grad, "bgcolor", YELLOW, old=[0.784314, 0.145098, 0.023529, 1.0])
    set_color(grad, "bgcolor2", BLACK, old=[0.290196, 0.309804, 0.301961, 1.0])
    set_color(grad, "bgfillcolor_color", BLACK, old=[0.290196, 0.309804, 0.301961, 1.0])
    set_color(grad, "bgfillcolor_color1", YELLOW, old=[0.784314, 0.145098, 0.023529, 1.0])
    set_color(grad, "bgfillcolor_color2", BLACK, old=[0.290196, 0.309804, 0.301961, 1.0])

    blacken_nested_patchers(mp)
    recolour_comments(mp)
    assert patcher_stats(mp) == stats_before


NUMBOX_THEME_EXPRESSIONS = {
    "activebgcolor": "themecolor.live_lcd_bg",
    "activeslidercolor": "themecolor.live_lcd_control_fg_alt",
    "activetricolor": "themecolor.live_lcd_control_fg_alt",
    "activetricolor2": "themecolor.live_lcd_control_fg_alt",
    "bordercolor": "themecolor.live_control_fg",
    "focusbordercolor": "themecolor.live_lcd_control_fg_alt",
    "tricolor2": "themecolor.live_control_fg",
}
CURVE_TEXT_THEME_EXPRESSION = "themecolor.live_lcd_control_fg"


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
    for box in numbox_boxes:
        for attr, expression in NUMBOX_THEME_EXPRESSIONS.items():
            set_color_expression(box, attr, expression)
        if box.get("varname", "").startswith("Curve"):
            set_color_expression(box, "textcolor", CURVE_TEXT_THEME_EXPRESSION)
        else:
            # Preserve the user's latest choice: Macro numboxes use Live's
            # default control text colour rather than an explicit override.
            box.pop("textcolor", None)
            box.get("saved_attribute_attributes", {}).pop("textcolor", None)

    # Root background attributes are copied from the user's saved layout in
    # apply_user_layout(); the legacy live.colors/route/vexpr/bgcolor chain
    # has been removed.


def apply_theme_dynamic_mapbutton(mp):
    """Bind MapButton controls directly to native dynamic theme expressions.

    State-dependent mapped/unmapped colours below are still sent by the state
    machine itself (not at load time) using Live's dynamic colour names.
    """
    def apply_exprs(bid, mapping):
        box = top_box(mp, bid)
        for attr, expression in mapping.items():
            set_color_expression(box, attr, expression)

    apply_exprs("obj-19", {
        "bgcolor": "themecolor.live_lcd_bg",
        "bgoncolor": "themecolor.live_lcd_bg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextoncolor": "themecolor.live_lcd_bg",
        "activebgoncolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    })
    apply_exprs("obj-15", {
        "lcdcolor": "themecolor.live_lcd_control_fg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextcolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    })
    for bid in ("obj-20", "obj-26"):
        apply_exprs(bid, {
            "bgcolor": "themecolor.live_lcd_bg",
            "activebgcolor": "themecolor.live_lcd_bg",
            "textcolor": "themecolor.live_lcd_control_fg",
            "activetricolor": "themecolor.live_lcd_control_fg",
            "activetricolor2": "themecolor.live_lcd_control_fg",
            "tricolor2": "themecolor.live_lcd_control_fg",
        })

    def dyn(patcher_name, box_id, text):
        patcher = find_box_by_text(mp, patcher_name)["patcher"]
        top_box(patcher, box_id)["text"] = text

    dyn("p color", "obj-9", f'activebgoncolor {DYN_DARK}')
    dyn("p color", "obj-2", f'activebgoncolor {DYN_YELLOW}')
    dyn("p Mapping", "obj-60", f'activebgcolor {DYN_DARK}')
    dyn("p Mapping", "obj-59", f'activebgcolor {DYN_YELLOW}')
    dyn("p Mapping", "obj-43", f'activetextcolor {DYN_DARK}')
    dyn("p Mapping", "obj-42", f'activetextcolor {DYN_YELLOW}')


def cleanup_legacy_mapbutton(mp):
    """Remove legacy bypass/UI plumbing left unreachable after Bypass removal."""
    # MapButton root: unused inlets (offset, bypass, Range bypass), p inactive,
    # unused outlets (including the old p looks output obj-2), and the
    # now-dead thispatcher.
    remove_patcher_boxes(mp, {
        "obj-3", "obj-5", "obj-8", "obj-23", "obj-31", "obj-6", "obj-10",
        "obj-2",
    })

    mapping = find_box_by_text(mp, "p Mapping")["patcher"]
    # p Mapping: dead legacy bypass branch, startup target-id gate helpers,
    # unused active outlet and stale comment.
    remove_patcher_boxes(mapping, {
        "obj-52", "obj-41", "obj-56", "obj-13", "obj-54", "obj-55", "obj-64",
        "obj-66", "obj-49", "obj-50", "obj-51", "obj-53", "obj-68",
        "obj-69", "obj-27",
    })
    # obj-30 banged the stored-id zl reg directly on every observer id change,
    # bypassing the mapped-state gate. After a clear stored "id 0" leaked back
    # into getParamInfo on the next map and reset the Map button to dark. The
    # gate path via obj-40 updates the reg before emitting it.
    mapping["lines"] = [
        ln for ln in mapping["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-30", 0]
            and ln["patchline"]["destination"] == ["obj-16", 0]
        )
    ]
    assert not any(
        ln["patchline"]["source"] == ["obj-30", 0]
        and ln["patchline"]["destination"] == ["obj-16", 0]
        for ln in mapping["lines"]
    )
    # obj-69 (t b b) only fed msg 0. via its first outlet after the legacy
    # obj-13 target was removed; wire the bang straight through.
    mapping["lines"].append(line("obj-62", 0, "obj-65", 0))

    states = find_box_by_text(mp, "p changeButtonStates")["patcher"]
    # p changeButtonStates: dead bypass inlet branch, dead X-colour outlet
    # chain, unused ignoreclick branch and unused t i.
    remove_patcher_boxes(states, {
        "obj-11", "obj-12", "obj-14", "obj-3", "obj-21", "obj-24",
        "obj-6", "obj-10", "obj-4", "obj-18",
    })
    top_box(states, "obj-2")["text"] = (
        "Compare incoming text to Map: toggle Unmap visibility and Map button highlight"
    )

    # Range~: remove the old Bypass / target-ID gate chain. The min/max
    # read path (obj-129 -> obj-130/133) and target value read path
    # (obj-62 -> obj-35/33 -> obj-36 -> obj-70/71) remain intact.
    rangep = find_box_by_text(mp, "patcher Range~")["patcher"]
    remove_patcher_boxes(rangep, {
        "obj-26", "obj-29", "obj-30", "obj-34", "obj-74", "obj-75",
        "obj-76", "obj-77", "obj-73", "obj-32",
    })
    range_ids = {h["box"]["id"] for h in rangep["boxes"]}
    for keep in (
        "obj-22", "obj-8", "obj-6", "obj-51", "obj-31", "obj-129",
        "obj-130", "obj-133", "obj-62", "obj-35", "obj-33", "obj-36",
        "obj-70", "obj-71", "obj-37",
    ):
        assert keep in range_ids, keep
    range_inlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"]) for h in rangep["boxes"]
        if h["box"].get("maxclass") == "inlet"
    )
    assert [x[1] for x in range_inlets] == ["obj-22", "obj-8", "obj-6", "obj-51"], range_inlets

    # p changeButtonStates lost its 3rd outlet (old index 2), so remap the
    # MapButton root outlets that use old indices 3 and 4.
    cbs_id = next(
        h["box"]["id"] for h in mp["boxes"]
        if h["box"].get("text") == "p changeButtonStates"
    )
    for ln in mp["lines"]:
        pl = ln["patchline"]
        if pl["source"][0] == cbs_id:
            if pl["source"][1] == 3:
                pl["source"][1] = 2
            elif pl["source"][1] == 4:
                pl["source"][1] = 3
            else:
                assert pl["source"][1] in (0, 1), pl

    # The added slot-index inlet shifts from 5th to 4th after obj-52 removal.
    mapping_id = next(
        h["box"]["id"] for h in mp["boxes"]
        if h["box"].get("text") == "p Mapping"
    )
    for ln in mp["lines"]:
        pl = ln["patchline"]
        if pl["destination"][0] == mapping_id and pl["destination"][1] == 4:
            pl["destination"][1] = 3

    # Remove dead colour-message plumbing from the MapButton:
    # - p mapped only emitted colour strings into a button that ignores the
    #   payload; feed the Map button's item outlet straight to the refresh
    #   button instead.
    # - p changeButtonStates only sent static textcolor and duplicate Map
    #   state colours; controls now use native expressions and p Mapping
    #   owns the real mapped/unmapped state colours.
    # - p Mapping sent the same bordercolor in both branches, already covered
    #   by the Map button's native bordercolor expression.
    remove_patcher_boxes(mp, {"obj-7"})
    mp["lines"].append(line("obj-19", 1, "obj-12", 0))
    remove_patcher_boxes(states, {
        "obj-7", "obj-9", "obj-15", "obj-20", "obj-22", "obj-23", "obj-5",
    })
    remove_patcher_boxes(mapping, {"obj-46", "obj-48"})

    # p changeButtonStates is now a 2-outlet patcher (hidden/ignoreclick/
    # active -> X, mapped-state trigger -> sel 1 -> p color). Reindex its
    # outgoing cords and drop the colour-bus cords to the root outlet and
    # Max/Min numboxes.
    kept_lines = []
    cbs_out_counts = {0: 0, 1: 0, 2: 0, 3: 0}
    for ln in mp["lines"]:
        pl = ln["patchline"]
        if pl["source"][0] == cbs_id:
            idx = pl["source"][1]
            dest = pl["destination"]
            cbs_out_counts[idx] = cbs_out_counts.get(idx, 0) + 1
            if idx == 0:
                assert dest[0] in ("obj-18", "obj-20", "obj-26"), pl
                continue
            if idx == 2:
                assert dest[0] == "obj-19", pl
                continue
            if idx == 1:
                assert dest[0] == "obj-15", pl
                pl["source"][1] = 0
            elif idx == 3:
                assert dest[0] == "obj-11", pl
                pl["source"][1] = 1
            else:
                raise AssertionError(pl)
        kept_lines.append(ln)
    mp["lines"] = kept_lines
    assert cbs_out_counts == {0: 3, 1: 1, 2: 1, 3: 1}, cbs_out_counts
    remove_patcher_boxes(mp, {"obj-18"})

    # Keep subpatcher port metadata accurate after outlet removal.
    for name, nin, nout in (("p Mapping", 4, 4), ("p changeButtonStates", 1, 2)):
        box = next(h["box"] for h in mp["boxes"] if h["box"].get("text") == name)
        box["numinlets"] = nin
        box["numoutlets"] = nout
        if isinstance(box.get("outlettype"), list):
            box["outlettype"] = box["outlettype"][:nout]

    # Sanity: no legacy bypass/offset inlet or dead outlet remains.
    mp_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"]
         if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in mp_inlets] == ["obj-1", "obj-134"], mp_inlets
    mp_outlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"]
         if h["box"].get("maxclass") == "outlet"]
    )
    assert [x[1] for x in mp_outlets] == ["obj-21"], mp_outlets
    pm_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mapping["boxes"]
         if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in pm_inlets] == ["obj-12", "obj-20", "obj-10", "obj-135"], pm_inlets
    pm_outlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mapping["boxes"]
         if h["box"].get("maxclass") == "outlet"]
    )
    assert [x[1] for x in pm_outlets] == ["obj-1", "obj-4", "obj-9", "obj-39"], pm_outlets
    cbs_outlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in states["boxes"]
         if h["box"].get("maxclass") == "outlet"]
    )
    assert [x[1] for x in cbs_outlets] == ["obj-37", "obj-19"], cbs_outlets
    mp_cords = cord_set(mp["lines"])
    assert (("obj-19", 1), ("obj-12", 0)) in mp_cords
    assert not any(
        c[0][0] == "obj-7" or c[1][0] == "obj-7" or c[0][0] == "obj-18"
        or c[1][0] == "obj-18"
        for c in mp_cords
    )
    assert not any(
        h["box"].get("text") == "p inactive" for h in mp["boxes"]
    )
    assert not any(
        h["box"].get("text") == "p mapped" for h in mp["boxes"]
    )


def apply_mapbutton_layout(mp, aliases=None):
    """Apply the shared MapButton subpatcher layout from MapButtonLayout.json."""
    layout = json.loads(MB_LAYOUT_PATH.read_text(encoding="utf-8"))
    aliases = aliases or {}
    def local(bid):
        return aliases.get(bid, bid)

    removed = [local(bid) for bid in layout.get("removed_root_boxes", [])]
    if removed:
        remove_patcher_boxes(mp, set(removed))

    for path, rects in layout.get("patching_rects", {}).items():
        if path == "":
            patcher = mp
        else:
            patcher = find_box_by_text(mp, path)["patcher"]
        for canonical_bid, rect in rects.items():
            box = top_box(patcher, local(canonical_bid))
            assert "patching_rect" in box, (path, canonical_bid)
            box["patching_rect"] = list(rect)

    for canonical_bid, rect in layout.get("map8_extra_patching_rects", {}).items():
        bid = local(canonical_bid)
        if any(h["box"].get("id") == bid for h in mp["boxes"]):
            top_box(mp, bid)["patching_rect"] = list(rect)

    routing = layout.get("line_routing", {}).get("", {})
    for ln in mp.get("lines", []):
        pl = ln["patchline"]
        pl.pop("midpoints", None)
        pl.pop("order", None)
    if routing:
        lines_by_key = {}
        for ln in mp.get("lines", []):
            pl = ln["patchline"]
            key = (
                f"{pl['source'][0]}:{pl['source'][1]}->"
                f"{pl['destination'][0]}:{pl['destination'][1]}"
            )
            assert key not in lines_by_key, key
            lines_by_key[key] = pl

        def local_key(key):
            src, dst = key.split("->")
            src0, src1 = src.split(":")
            dst0, dst1 = dst.split(":")
            return f"{local(src0)}:{src1}->{local(dst0)}:{dst1}"

        mapped = {local_key(key): attrs for key, attrs in routing.items()}
        missing = sorted(set(mapped) - set(lines_by_key))
        assert not missing, missing
        for key, attrs in mapped.items():
            pl = lines_by_key[key]
            if "midpoints" in attrs:
                pl["midpoints"] = copy.deepcopy(attrs["midpoints"])
            if "order" in attrs:
                pl["order"] = attrs["order"]


def verify_mapbutton_layout(mp, aliases=None):
    layout = json.loads(MB_LAYOUT_PATH.read_text(encoding="utf-8"))
    aliases = aliases or {}
    def local(bid):
        return aliases.get(bid, bid)

    for canonical_bid in layout.get("removed_root_boxes", []):
        bid = local(canonical_bid)
        assert not any(h["box"].get("id") == bid for h in mp["boxes"]), bid
    for path, rects in layout.get("patching_rects", {}).items():
        patcher = mp if path == "" else find_box_by_text(mp, path)["patcher"]
        for canonical_bid, rect in rects.items():
            bid = local(canonical_bid)
            assert top_box(patcher, bid)["patching_rect"] == rect, (path, bid)
    for canonical_bid, rect in layout.get("map8_extra_patching_rects", {}).items():
        bid = local(canonical_bid)
        if any(h["box"].get("id") == bid for h in mp["boxes"]):
            assert top_box(mp, bid)["patching_rect"] == rect, bid

    routing = layout.get("line_routing", {}).get("", {})
    def local_key(key):
        src, dst = key.split("->")
        src0, src1 = src.split(":")
        dst0, dst1 = dst.split(":")
        return f"{local(src0)}:{src1}->{local(dst0)}:{dst1}"
    expected = {local_key(key): attrs for key, attrs in routing.items()}
    lines_by_key = {}
    for ln in mp.get("lines", []):
        pl = ln["patchline"]
        key = (
            f"{pl['source'][0]}:{pl['source'][1]}->"
            f"{pl['destination'][0]}:{pl['destination'][1]}"
        )
        lines_by_key[key] = pl
    for key, attrs in expected.items():
        pl = lines_by_key[key]
        if "midpoints" in attrs:
            assert pl.get("midpoints") == attrs["midpoints"], (key, "midpoints")
        else:
            assert "midpoints" not in pl, (key, "stale midpoints")
        if "order" in attrs:
            assert pl.get("order") == attrs["order"], (key, "order")
        else:
            assert "order" not in pl, (key, "stale order")
    for key, pl in lines_by_key.items():
        if key not in expected:
            assert "midpoints" not in pl and "order" not in pl, (key, "stale routing")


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
    old_mb_obj = json.loads(entries[1]["payload"].decode("utf-8"))
    root = copy.deepcopy(old_root_obj)
    mb = copy.deepcopy(old_mb_obj)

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
            "restore": ["M8MOD1:%7B%7D"],
            "saved_attribute_attributes": {
                "valueof": {
                    "parameter_mmin": 0.0,
                    "parameter_type": 3,
                    "parameter_initial_enable": 0,
                    "parameter_shortname": "m8mod_maps",
                    "parameter_invisible": 1,
                    "parameter_modmax": 127.0,
                    "parameter_annotation_name": "",
                    "parameter_longname": "m8mod_maps",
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
            "text": "pattr m8mod_maps @invisible 1 @thru 0 @autorestore 0",
            "varname": "m8mod_maps",
        }
    }
    hub_box = newobj(hub_id, f"js {HUB_NAME}", [540.0, 236.0, 210.0, 20.0], 1, 2, ["", ""])
    r_hub_box = newobj(r_hub_id, f"r {S_HUB}", [330.0, 192.0, 140.0, 20.0])
    pre_box = newobj(pre_id, "prepend m8mod_state", [540.0, 192.0, 150.0, 20.0])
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
        line(d250_id, 0, pr_id, 0),
        line(lp_tracks_id, 1, d_path_id, 0),
        line(d_path_id, 0, obs_tracks_id, 1),
        line(d_path_id, 0, obs_return_id, 1),
        line(obs_tracks_id, 0, t_tracks_id, 0),
        line(obs_return_id, 0, t_tracks_id, 0),
        line(t_tracks_id, 0, s_tracks_id, 0),
    ])

    # After cleanup, each MapButton has 2 inlets (signal, slot index) and
    # 1 outlet (the Range~ -> Macro value); the old Curve colour-message bus
    # and p looks output are gone.
    bp_ids = {bid for bid, _ in MAP_INSTANCES}
    kept_lines = []
    kept_bp_sources = 0
    for ln in rp["lines"]:
        pl = ln["patchline"]
        if pl["source"][0] in bp_ids:
            old = pl["source"][1]
            if old == 3:
                # Obsolete colour-message bus to the Curve numbox.
                continue
            assert old == 4, (pl["source"], pl)
            pl["source"][1] = 0
            kept_bp_sources += 1
        if pl["destination"][0] in bp_ids:
            assert pl["destination"][1] == 0, (pl["destination"], pl)
        kept_lines.append(ln)
    rp["lines"] = kept_lines
    assert kept_bp_sources == len(MAP_INSTANCES), kept_bp_sources

    for bid, n in MAP_INSTANCES:
        bx = top_box(rp, bid)
        assert bx.get("maxclass") == "bpatcher", bid
        assert bx.get("varname", "").startswith("M4L.MapButtonMultiSingle"), (bid, bx.get("varname"))
        assert bx.get("numinlets") == 4, (bid, bx.get("numinlets"))
        assert bx.get("numoutlets") == 5, (bid, bx.get("numoutlets"))
        bx["numinlets"] = 2
        bx["numoutlets"] = 1
        bx["outlettype"] = [""]
        lm_id = root_alloc.take(); ids_allocated.append(lm_id)
        lm = newobj(lm_id, f"loadmess setindex {n}", [940.0, 520.0 + n * 26.0, 120.0, 20.0])
        rp["boxes"].append(lm)
        rp["lines"].append(line(lm_id, 0, bid, 1))

    # root expected wiring
    root_cords = cord_set(rp["lines"])
    for required in [
        ((r_hub_id, 0), (hub_id, 0)),
        ((pre_id, 0), (hub_id, 0)),
        ((pr_id, 0), (pre_id, 0)),
        ((hub_id, 0), (pr_id, 0)),
        ((hub_id, 1), (s_reply_id, 0)),
        (("obj-40", 0), (d250_id, 0)),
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

    # =====================================================================
    # MAPBUTTON: SlotStore, remote persistence/recovery, X unmap, labels
    # =====================================================================
    bp_alloc = IdAlloc(all_ids(old_mb_obj))
    mp = mb["patcher"]
    assert mp.get("bgcolor") == [0.094118, 0.117647, 0.137255, 1.0]
    assert mp.get("editing_bgcolor") == [0.094118, 0.117647, 0.137255, 1.0]

    map_font_btn = top_box(mp, "obj-19")
    assert map_font_btn["maxclass"] == "live.text" and map_font_btn.get("text") == "Map"
    assert map_font_btn.get("fontname") == "Arial Bold", map_font_btn.get("fontname")
    for font_key in ("fontname", "fontface", "fontsize"):
        map_font_btn.pop(font_key, None)

    mapping_trail, mapping_box = find_p_mapping(mp)
    pm = mapping_box["patcher"]
    pm_boxes_by_id = {h["box"]["id"]: h["box"] for h in pm["boxes"]}
    assert pm_boxes_by_id["obj-57"]["text"] == "patcher Map"
    assert pm_boxes_by_id["obj-18"]["text"] == "live.observer id"
    assert pm_boxes_by_id["obj-14"]["text"] == "id 0"
    assert pm_boxes_by_id["obj-84"]["text"] == "p getParamInfo"
    assert pm_boxes_by_id["obj-15"]["text"] == "zl compare text Map"
    assert pm_boxes_by_id["obj-8"]["text"] == "js stringFormat.js"
    assert pm_boxes_by_id["obj-8"]["numinlets"] == 1
    pm_boxes_by_id["obj-8"]["numinlets"] = 2
    assert pm_boxes_by_id["obj-9"]["maxclass"] == "outlet"
    remote_box = pm_boxes_by_id["obj-121"]
    assert remote_box["text"] == "live.remote~"

    # new 5th inlet on MapButton root -> new 5th inlet in p Mapping -> JS slot index
    mb_inlet_id = bp_alloc.take(); ids_allocated.append(mb_inlet_id)
    mb_inlet = inlet_box(mb_inlet_id, [900.0, 16.246643, 18.0, 18.0])
    mp["boxes"].append(mb_inlet)
    mp["lines"].append(line(mb_inlet_id, 0, mapping_box["id"], 4))

    pm_inlet_id = bp_alloc.take(); ids_allocated.append(pm_inlet_id)
    js_id = bp_alloc.take(); ids_allocated.append(js_id)
    r_reply_id = bp_alloc.take(); ids_allocated.append(r_reply_id)
    s_hub_id = bp_alloc.take(); ids_allocated.append(s_hub_id)
    tb_unmap_id = bp_alloc.take(); ids_allocated.append(tb_unmap_id)
    r_tracks_id = bp_alloc.take(); ids_allocated.append(r_tracks_id)
    remote_route_id = bp_alloc.take(); ids_allocated.append(remote_route_id)
    remote_sel_id = bp_alloc.take(); ids_allocated.append(remote_sel_id)
    remote_prepend_id = bp_alloc.take(); ids_allocated.append(remote_prepend_id)

    pm_inlet = inlet_box(pm_inlet_id, [1130.0, 23.0, 18.0, 18.0])
    js_box = newobj(js_id, f"js {SLOT_NAME}", [920.0, 176.0, 280.0, 20.0], 8, 7, ["", "", "", "", "", "", ""])
    r_reply_box = newobj(r_reply_id, f"r {S_REPLY}", [920.0, 108.0, 150.0, 20.0])
    s_hub_box = newobj(s_hub_id, f"s {S_HUB}", [920.0, 142.0, 130.0, 20.0])
    tb_unmap_box = newobj(tb_unmap_id, "t b", [920.0, 74.0, 32.0, 20.0], 1, 1, ["bang"])
    r_tracks_box = newobj(r_tracks_id, f"r {S_TRACKS}", [1090.0, 108.0, 160.0, 20.0])
    remote_route_box = newobj(remote_route_id, "route id", [110.0, 640.0, 66.0, 20.0], 1, 2, ["", ""])
    remote_sel_box = newobj(remote_sel_id, "sel 0", [190.0, 640.0, 36.0, 20.0], 1, 2, ["", ""])
    remote_prepend_box = newobj(remote_prepend_id, "prepend id", [250.0, 632.0, 78.0, 20.0])
    pm["boxes"].extend([
        pm_inlet, js_box, r_reply_box, s_hub_box, tb_unmap_box, r_tracks_box,
        remote_route_box, remote_sel_box, remote_prepend_box,
    ])

    remote_box.setdefault("saved_object_attributes", {})["_persistence"] = 1
    moved_sources = []
    kept_lines = []
    for ln in pm["lines"]:
        pl = ln["patchline"]
        if pl["destination"] == ["obj-121", 1]:
            moved_sources.append(tuple(pl["source"]))
        else:
            kept_lines.append(ln)
    assert sorted(moved_sources) == sorted([("obj-55", 0), ("obj-64", 0)]), moved_sources
    pm["lines"] = kept_lines
    for src in moved_sources:
        pm["lines"].append(line(src[0], src[1], remote_route_id, 0))
    pm["lines"].extend([
        line(remote_route_id, 0, remote_sel_id, 0),
        line(remote_sel_id, 1, remote_prepend_id, 0),
        line(remote_prepend_id, 0, "obj-121", 1),
        line("obj-14", 0, "obj-121", 1),
        line("obj-14", 0, "obj-18", 1),
    ])

    pm["lines"].extend([
        line("obj-84", 1, js_id, 0),
        line("obj-18", 0, js_id, 1),
        line("obj-57", 0, js_id, 2),
        line("obj-14", 0, tb_unmap_id, 0),
        line(tb_unmap_id, 0, js_id, 3),
        line(r_reply_id, 0, js_id, 4),
        line(pm_inlet_id, 0, js_id, 5),
        line(r_tracks_id, 0, js_id, 6),
        # Map button arm state (int 1/0) and mutual-exclusion disarm.
        line("obj-20", 0, js_id, 7),
        line(js_id, 1, s_hub_id, 0),
        line(js_id, 0, "obj-18", 1),
        line(js_id, 5, remote_route_id, 0),
        line(js_id, 2, "obj-15", 0),
        line(js_id, 4, "obj-9", 0),
        line(js_id, 3, "obj-8", 1),
        # Disarm this slot's Map live.text; obj-4 is p Mapping outlet 1.
        line(js_id, 6, "obj-4", 0),
    ])

    pm_cords = cord_set(pm["lines"])
    for required in [
        ((pm_inlet_id, 0), (js_id, 5)),
        ((r_tracks_id, 0), (js_id, 6)),
        (("obj-20", 0), (js_id, 7)),
        ((js_id, 6), ("obj-4", 0)),
        ((r_reply_id, 0), (js_id, 4)),
        (("obj-57", 0), (js_id, 2)),
        (("obj-18", 0), (js_id, 1)),
        (("obj-14", 0), (tb_unmap_id, 0)),
        ((tb_unmap_id, 0), (js_id, 3)),
        (("obj-84", 1), (js_id, 0)),
        ((js_id, 1), (s_hub_id, 0)),
        ((js_id, 0), ("obj-18", 1)),
        ((js_id, 5), (remote_route_id, 0)),
        ((js_id, 2), ("obj-15", 0)),
        ((js_id, 4), ("obj-9", 0)),
        ((js_id, 3), ("obj-8", 1)),
        ((remote_route_id, 0), (remote_sel_id, 0)),
        ((remote_sel_id, 1), (remote_prepend_id, 0)),
        ((remote_prepend_id, 0), ("obj-121", 1)),
        (("obj-55", 0), (remote_route_id, 0)),
        (("obj-64", 0), (remote_route_id, 0)),
        (("obj-14", 0), ("obj-121", 1)),
        (("obj-14", 0), ("obj-18", 1)),
        (("obj-84", 1), ("obj-15", 0)),
        (("obj-84", 1), ("obj-8", 0)),
        (("obj-8", 0), ("obj-9", 0)),
    ]:
        assert required in pm_cords, required

    remote_id_sources = sorted(c[0] for c in pm_cords if c[1] == ("obj-121", 1))
    assert remote_id_sources == sorted([(remote_prepend_id, 0), ("obj-14", 0)]), remote_id_sources
    assert all(c[0] != (remote_sel_id, 0) for c in pm_cords), "internal id 0 must be dropped"
    assert all(c[0] != (remote_route_id, 1) for c in pm_cords)
    assert all(c[1] != ("obj-121", 1) or c[0] in ((remote_prepend_id, 0), ("obj-14", 0)) for c in pm_cords)
    assert "delay 2200" not in json.dumps(pm)
    assert sorted(c[0] for c in pm_cords if c[1] == ("obj-14", 0)) == [("obj-7", 1)]

    # X: hidden one-click native Envelope Follower-style unmap control
    x_button = top_box(mp, "obj-15")
    assert x_button["maxclass"] == "live.text" and x_button.get("text") == "X"
    assert x_button.get("mode") in (None, 1), x_button.get("mode")
    x_button["mode"] = 0
    assert "hidden" not in x_button
    x_button["hidden"] = 1
    assert x_button.get("presentation_rect") == [84.0, 1.0, 15.0, 15.0]
    assert "fontsize" not in x_button
    x_button["texton"] = "x"
    x_button["appearance"] = 2
    x_button["fontsize"] = 6.0
    x_button["usepicture"] = 1
    x_button["pictures"] = ["multimap-unmap.svg", "multimap-unmap.svg"]
    x_button["remapsvgcolors"] = 1
    x_button["usesvgviewbox"] = 1
    for bg_key in (
        "bgcolor", "bgoncolor", "activebgcolor", "activebgoncolor",
        "lcdbgcolor", "inactivelcdcolor",
    ):
        x_button[bg_key] = list(CLEAR)
    for fg_key in (
        "lcdcolor", "textcolor", "activetextcolor", "activetextoncolor",
        "bordercolor", "focusbordercolor",
    ):
        x_button[fg_key] = list(YELLOW)

    mp_cords_before = cord_set(mp["lines"])
    assert (("obj-9", 2), ("obj-15", 0)) in mp_cords_before
    assert (("obj-31", 0), ("obj-15", 0)) in mp_cords_before
    mp["lines"] = [
        ln for ln in mp["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-9", 2]
            and ln["patchline"]["destination"] == ["obj-15", 0]
        )
    ]
    mp["lines"] = [
        ln for ln in mp["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-31", 0]
            and ln["patchline"]["destination"] == ["obj-15", 0]
        )
    ]

    x_zero_id = bp_alloc.take(); ids_allocated.append(x_zero_id)
    x_zero_box = newmsg(x_zero_id, "0", [300.0, 102.0, 20.0, 20.0])
    mp["boxes"].append(x_zero_box)
    mapping_id = mapping_box["id"]
    assert (("obj-15", 0), (mapping_id, 2)) in mp_cords_before
    mp["lines"] = [
        ln for ln in mp["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-15", 0]
            and ln["patchline"]["destination"] == [mapping_id, 2]
        )
    ]
    mp["lines"].extend([
        line("obj-15", 0, x_zero_id, 0),
        line(x_zero_id, 0, mapping_id, 2),
    ])
    mp_cords_after = cord_set(mp["lines"])
    assert (("obj-15", 0), (x_zero_id, 0)) in mp_cords_after
    assert ((x_zero_id, 0), (mapping_id, 2)) in mp_cords_after
    assert (("obj-15", 0), (mapping_id, 2)) not in mp_cords_after

    # p changeButtonStates: X hidden/ignoreclick when unmapped, shown when mapped
    cbs_candidates = [
        h["box"] for h in mp["boxes"]
        if h["box"].get("text") == "p changeButtonStates" and "patcher" in h["box"]
    ]
    assert len(cbs_candidates) == 1, len(cbs_candidates)
    cbs = cbs_candidates[0]["patcher"]
    cbs_old = cord_set(cbs["lines"])
    assert (("obj-18", 0), ("obj-37", 0)) in cbs_old
    cbs["lines"] = [
        ln for ln in cbs["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-18", 0]
            and ln["patchline"]["destination"] == ["obj-37", 0]
        )
    ]
    cbs_cords = cord_set(cbs["lines"])
    assert (("obj-18", 0), ("obj-37", 0)) not in cbs_cords

    def find_cbs_msg(txt):
        matches = [
            h["box"] for h in cbs["boxes"]
            if h["box"].get("maxclass") == "message" and h["box"].get("text") == txt
        ]
        assert len(matches) == 1, (txt, len(matches))
        return matches[0]

    active1_box = find_cbs_msg("active 1")
    active0_box = find_cbs_msg("active 0")

    def add_x_visibility(active_box, hidden_text, ignore_text, y):
        trig_id = bp_alloc.take(); ids_allocated.append(trig_id)
        hid_id = bp_alloc.take(); ids_allocated.append(hid_id)
        ign_id = bp_alloc.take(); ids_allocated.append(ign_id)
        trig_box = newobj(trig_id, "t b", [36.0, y, 30.0, 20.0])
        hid_box = newmsg(hid_id, hidden_text, [76.0, y, 72.0, 20.0])
        ign_box = newmsg(ign_id, ignore_text, [76.0, y + 22.0, 96.0, 20.0])
        cbs["boxes"].extend([trig_box, hid_box, ign_box])
        cbs["lines"].extend([
            line(active_box["id"], 0, trig_id, 0),
            line(trig_id, 0, hid_id, 0),
            line(hid_box["box"]["id"], 0, "obj-37", 0),
            line(trig_id, 0, ign_id, 0),
            line(ign_box["box"]["id"], 0, "obj-37", 0),
        ])
        return hid_box, ign_box

    hidden0_box, ignore0_box = add_x_visibility(active1_box, "hidden 0", "ignoreclick 0", 322.0)
    hidden1_box, ignore1_box = add_x_visibility(active0_box, "hidden 1", "ignoreclick 1", 388.0)
    cbs_cords = cord_set(cbs["lines"])
    for tbox in (hidden0_box, ignore0_box, hidden1_box, ignore1_box):
        assert ((tbox["box"]["id"], 0), ("obj-37", 0)) in cbs_cords
    assert ((active1_box["id"], 0), (hidden0_box["box"]["id"], 0)) not in cbs_cords

    assert js_box["box"]["numinlets"] == 8
    assert js_box["box"]["numoutlets"] == 7
    js_inlets = sorted(c[1][1] for c in pm_cords if c[1][0] == js_id)
    assert js_inlets == [0, 1, 2, 3, 4, 5, 6, 7], js_inlets
    js_outlets = sorted(c[0][1] for c in pm_cords if c[0][0] == js_id)
    assert js_outlets == [0, 1, 2, 3, 4, 5, 6], js_outlets
    assert ((js_id, 5), ("obj-40", 0)) not in pm_cords

    cleanup_legacy_mapbutton(mp)
    apply_mapbutton_layout(mp, MB_LAYOUT_ALIASES)
    pm_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in pm["boxes"] if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in pm_inlets] == ["obj-12", "obj-20", "obj-10", pm_inlet_id], pm_inlets
    mp_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"] if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in mp_inlets] == ["obj-1", mb_inlet_id], mp_inlets

    # =====================================================================
    # STYLE + THEME
    # =====================================================================
    recolour_mapbutton(mp)
    apply_theme_dynamic_mapbutton(mp)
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
            '"text" : "r m8mod_hub"', '"text" : "s m8mod_hub"',
            '"text" : "r m8mod_tracks"', '"text" : "s m8mod_tracks"',
            '"text" : "r m8mod_hub_reply"', '"text" : "s m8mod_hub_reply"',
        ):
            assert bad not in txt, bad
    assert S_HUB in re_root_text and S_REPLY in re_root_text and S_TRACKS in re_root_text
    assert S_HUB in re_mb_text and S_REPLY in re_mb_text and S_TRACKS in re_mb_text
    assert '"text": "set 1"' not in re_mb_text

    rrp = re_root["patcher"]
    rmp = re_mb["patcher"]
    verify_mapbutton_layout(rmp, MB_LAYOUT_ALIASES)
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

    # Legacy-cleanup checks after round-trip serialization.
    rmp_boxes = {h["box"]["id"]: h["box"] for h in rmp["boxes"]}
    for dead in ("obj-3", "obj-5", "obj-7", "obj-8", "obj-23", "obj-31", "obj-6", "obj-10", "obj-2", "obj-18"):
        assert dead not in rmp_boxes, ("mapbutton dead box", dead)
    for dead in (
        "obj-52", "obj-41", "obj-56", "obj-13", "obj-54", "obj-55", "obj-64",
        "obj-66", "obj-46", "obj-48", "obj-49", "obj-50", "obj-51", "obj-53",
        "obj-68", "obj-69", "obj-27",
    ):
        assert all(h["box"]["id"] != dead for h in re_pm["boxes"]), ("p Mapping dead box", dead)
    re_cbs = find_box_by_text(rmp, "p changeButtonStates")["patcher"]
    for dead in (
        "obj-11", "obj-12", "obj-14", "obj-3", "obj-21", "obj-24", "obj-6",
        "obj-10", "obj-4", "obj-18", "obj-5", "obj-7", "obj-9", "obj-15",
        "obj-20", "obj-22", "obj-23",
    ):
        assert all(h["box"]["id"] != dead for h in re_cbs["boxes"]), ("changeButtonStates dead box", dead)
    re_cbs_outlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"])
        for h in re_cbs["boxes"] if h["box"].get("maxclass") == "outlet"
    )
    assert [x[1] for x in re_cbs_outlets] == ["obj-37", "obj-19"], re_cbs_outlets
    re_range = find_box_by_text(rmp, "patcher Range~")["patcher"]
    for dead in ("obj-26", "obj-29", "obj-30", "obj-34", "obj-74", "obj-75", "obj-76", "obj-77", "obj-73", "obj-32"):
        assert all(h["box"]["id"] != dead for h in re_range["boxes"]), ("Range~ dead box", dead)
    assert [h["box"]["id"] for h in sorted(
        (h for h in re_range["boxes"] if h["box"].get("maxclass") == "inlet"),
        key=lambda h: h["box"]["patching_rect"][0],
    )] == ["obj-22", "obj-8", "obj-6", "obj-51"]
    assert not any(h["box"].get("text") == "p inactive" for h in rmp["boxes"])
    assert not any(h["box"].get("text") == "p mapped" for h in rmp["boxes"])
    re_mb_cords = cord_set(rmp["lines"])
    assert (("obj-19", 1), ("obj-12", 0)) in re_mb_cords
    assert (("obj-9", 0), ("obj-15", 0)) in re_mb_cords
    assert (("obj-9", 1), ("obj-11", 0)) in re_mb_cords
    assert not any(c[0][0] == "obj-18" or c[1][0] == "obj-18" for c in re_mb_cords)
    assert not any(c[0][0] == "obj-7" or c[1][0] == "obj-7" for c in re_mb_cords)
    re_pm_boxes = {h["box"]["id"]: h["box"] for h in re_pm["boxes"]}
    assert {z["id"] for z in re_pm_boxes.values() if z.get("maxclass") == "outlet"} == {
        "obj-1", "obj-4", "obj-9", "obj-39",
    }
    final_pm_cords = cord_set(re_pm["lines"])
    assert (("obj-62", 0), ("obj-65", 0)) in final_pm_cords
    assert sorted(c[0] for c in final_pm_cords if c[1] == ("obj-121", 1)) == sorted(
        [(remote_prepend_id, 0), ("obj-14", 0)]
    )
    assert [c[0] for c in final_pm_cords if c[1] == (remote_route_id, 0)] == [(js_id, 5)]
    assert not any(box.get("text") == "p looks" for box in rrp_boxes.values())
    for bid, _ in MAP_INSTANCES:
        bx = rrp_boxes[bid]
        assert bx["numinlets"] == 2 and bx["numoutlets"] == 1, bid
        assert bx.get("outlettype") == [""], bid
        assert sorted(l["patchline"]["source"][1] for l in rrp["lines"] if l["patchline"]["source"][0] == bid) == [0]
        assert sorted(l["patchline"]["destination"][1] for l in rrp["lines"] if l["patchline"]["destination"][0] == bid) == [0, 1]

    pr_box = {h["box"]["id"]: h["box"] for h in rrp["boxes"]}[pr_id]
    assert pr_box["saved_object_attributes"]["parameter_enable"] == 1
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_type"] == 3
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_invisible"] == 1
    assert pr_box["restore"] == ["M8MOD1:%7B%7D"]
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
        assert macro["maxclass"] == "live.numbox" and macro.get("varname") == f"Macro {slot}"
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
    assert len(rrp["parameters"]) == 48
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
    assert [b["id"] for b in live_this] == ["obj-40"], [b["id"] for b in live_this]
    root_cords_final = cord_set(rrp["lines"])
    assert "obj-41" not in rrp_boxes
    assert (("obj-40", 0), (d250_id, 0)) in root_cords_final
    assert ((d250_id, 0), (pr_id, 0)) in root_cords_final

    # all nested patch canvases black, comments readable
    nested_root = [b["patcher"] for _, b in iter_boxes(rrp) if "patcher" in b]
    assert nested_root
    for sub in nested_root:
        assert_color(sub.get("bgcolor"), BLACK)
    nested_mb = [b["patcher"] for _, b in iter_boxes(rmp) if "patcher" in b]
    assert len(nested_mb) == 9, len(nested_mb)
    for sub in nested_mb:
        assert_color(sub.get("bgcolor"), BLACK)
    for label, patcher in (("root", rrp), ("mapbutton", rmp)):
        for tr, box in iter_boxes(patcher):
            if box.get("maxclass") == "comment":
                assert_color(box.get("textcolor"), WHITE_60)

    numboxes = [h["box"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.numbox"]
    assert len(numboxes) == 16
    assert len([b for b in numboxes if b.get("varname", "").startswith("Curve")]) == 8
    assert len([b for b in numboxes if b.get("varname", "").startswith("Macro ")]) == 8
    assert not any(h["box"].get("maxclass") == "live.dial" for h in rrp["boxes"])
    for box in numboxes:
        assert_color(box["bordercolor"], WHITE_20)
        assert_color(box["focusbordercolor"], WHITE_20)
        if box.get("varname", "").startswith("Curve"):
            assert_color(box["textcolor"], WHITE_60)
        else:
            assert "textcolor" not in box, box.get("id")
        assert_color(box["activetricolor"], CYAN)
        assert_color(box["activetricolor2"], CYAN)
        assert_color(box["activeslidercolor"], CYAN)
        assert_color(box["tricolor2"], MUTED_GREY)
        assert_color(box["activebgcolor"], CLEAR)

    # MapButton X / Map / Min-Max / Range~ checks
    re_x = top_box(rmp, "obj-15")
    assert re_x["maxclass"] == "live.text" and re_x.get("text") == "X"
    assert re_x.get("texton") == "x" and re_x.get("appearance") == 2
    assert re_x.get("fontsize") == 6.0 and re_x.get("mode") == 0 and re_x.get("hidden") == 1
    assert re_x.get("usepicture") == 1
    assert re_x.get("pictures") == ["multimap-unmap.svg", "multimap-unmap.svg"]
    assert re_x.get("remapsvgcolors") == 1 and re_x.get("usesvgviewbox") == 1
    assert re_x.get("presentation_rect") == [84.0, 1.0, 15.0, 15.0]
    for bg_key in (
        "bgcolor", "bgoncolor", "activebgcolor", "activebgoncolor",
        "lcdbgcolor", "inactivelcdcolor",
    ):
        assert_color(re_x[bg_key], CLEAR)
    for fg_key in (
        "lcdcolor", "textcolor", "activetextcolor", "activetextoncolor",
        "bordercolor", "focusbordercolor",
    ):
        assert_color(re_x[fg_key], YELLOW)
    assert (("obj-9", 2), ("obj-15", 0)) not in cord_set(rmp["lines"])
    assert (("obj-31", 0), ("obj-15", 0)) not in cord_set(rmp["lines"])
    assert (("obj-9", 0), ("obj-15", 0)) in cord_set(rmp["lines"])

    re_map = top_box(rmp, "obj-19")
    for font_key in ("fontname", "fontface", "fontsize"):
        assert font_key not in re_map, (font_key, re_map.get(font_key))
    for key, value in (
        ("activebgcolor", CLEAR), ("activebgoncolor", YELLOW),
        ("bgcolor", CLEAR), ("bgoncolor", CLEAR),
        ("bordercolor", YELLOW), ("focusbordercolor", YELLOW),
        ("textcolor", YELLOW), ("activetextcolor", YELLOW),
        ("activetextoncolor", DARK_TEXT),
    ):
        assert_color(re_map[key], value)
    for bid in ("obj-20", "obj-26"):
        box = top_box(rmp, bid)
        assert_color(box["activebgcolor"], CLEAR)
        assert_color(box["activetricolor"], YELLOW)
        assert_color(box["activetricolor2"], YELLOW)
        assert_color(box["bordercolor"], CLEAR)
        assert_color(box["focusbordercolor"], CLEAR)
        assert_color(box["textcolor"], YELLOW)
        assert_color(box["tricolor2"], YELLOW)
    rangep = find_box_by_text(rmp, "patcher Range~")["patcher"]
    re_range_grad = top_box(rangep, "obj-27")
    assert_color(re_range_grad["bgcolor"], YELLOW)
    assert_color(re_range_grad["bgcolor2"], BLACK)
    assert_color(re_range_grad["bgfillcolor_color"], BLACK)
    assert_color(re_range_grad["bgfillcolor_color1"], YELLOW)
    assert_color(re_range_grad["bgfillcolor_color2"], BLACK)

    def collect_cords(patcher):
        out = []
        for h in patcher.get("lines", []):
            if "color" in h["patchline"]:
                out.append(h["patchline"]["color"])
        for h in patcher.get("boxes", []):
            if "patcher" in h["box"]:
                out.extend(collect_cords(h["box"]["patcher"]))
        return out

    re_cords = collect_cords(rmp)
    assert len(re_cords) == 1, re_cords
    assert all(abs(a - b) <= 1e-5 for a, b in zip(re_cords[0], YELLOW_CORD))

    # dynamic theme checks
    allowed_root_dyn = {DYN_YELLOW, DYN_BLUE, DYN_DARK, DYN_TEXT, DYN_INACTIVE}
    allowed_mb_dyn = {DYN_YELLOW, DYN_DARK}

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
    for banned in (DYN_BLUE, DYN_TEXT, DYN_INACTIVE):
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
        if box.get("varname", "").startswith("Curve"):
            expected_expr = dict(NUMBOX_THEME_EXPRESSIONS)
            expected_expr["textcolor"] = CURVE_TEXT_THEME_EXPRESSION
            assert color_expressions(box) == expected_expr, bid
        else:
            assert color_expressions(box) == NUMBOX_THEME_EXPRESSIONS, bid
            assert "textcolor" not in box
            assert "textcolor" not in box.get("saved_attribute_attributes", {})
    assert colour_attrs_targeting(rrp, ["obj-7"]) == {}
    assert color_expressions(panel) == {"bgfillcolor": "themecolor.live_lcd_bg"}
    assert colour_attrs_targeting(rrp, ["obj-7"]) == {}

    map_expr_expected = {
        "bgcolor": "themecolor.live_lcd_bg",
        "bgoncolor": "themecolor.live_lcd_bg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextoncolor": "themecolor.live_lcd_bg",
        "activebgoncolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    }
    assert colour_attrs_targeting(rmp, ["obj-19"]) == {}
    assert color_expressions(top_box(rmp, "obj-19")) == map_expr_expected
    assert "activebgcolor" not in color_expressions(top_box(rmp, "obj-19"))
    assert "activetextcolor" not in color_expressions(top_box(rmp, "obj-19"))

    pm_state = find_box_by_text(rmp, "p Mapping")["patcher"]
    assert top_box(pm_state, "obj-60")["text"] == f"activebgcolor {DYN_DARK}"
    assert top_box(pm_state, "obj-59")["text"] == f"activebgcolor {DYN_YELLOW}"
    assert top_box(pm_state, "obj-42")["text"] == f"activetextcolor {DYN_YELLOW}"
    assert top_box(pm_state, "obj-43")["text"] == f"activetextcolor {DYN_DARK}"
    pm_state_cords = cord_set(pm_state["lines"])
    assert (("obj-15", 0), ("obj-21", 0)) in pm_state_cords
    assert (("obj-21", 0), ("obj-23", 0)) in pm_state_cords
    assert (("obj-21", 1), ("obj-24", 0)) in pm_state_cords
    for bid in ("obj-60", "obj-59", "obj-42", "obj-43"):
        assert ((bid, 0), ("obj-39", 0)) in pm_state_cords, bid
    assert (("obj-23", 0), ("obj-60", 0)) in pm_state_cords
    assert (("obj-23", 0), ("obj-42", 0)) in pm_state_cords
    assert (("obj-24", 0), ("obj-59", 0)) in pm_state_cords
    assert (("obj-24", 0), ("obj-43", 0)) in pm_state_cords
    mb_cords = cord_set(rmp["lines"])
    assert (("obj-29", 3), ("obj-19", 0)) in mb_cords
    pm_state_msgs = all_message_texts(pm_state)
    assert pm_state_msgs.count(f"activebgcolor {DYN_YELLOW}") == 1
    assert pm_state_msgs.count(f"activebgcolor {DYN_DARK}") == 1
    x_expr_expected = {
        "lcdcolor": "themecolor.live_lcd_control_fg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetextcolor": "themecolor.live_lcd_control_fg",
        "bordercolor": "themecolor.live_lcd_control_fg",
        "focusbordercolor": "themecolor.live_lcd_control_fg",
    }
    assert colour_attrs_targeting(rmp, ["obj-15"]) == {}
    assert color_expressions(top_box(rmp, "obj-15")) == x_expr_expected
    minmax_expr_expected = {
        "bgcolor": "themecolor.live_lcd_bg",
        "activebgcolor": "themecolor.live_lcd_bg",
        "textcolor": "themecolor.live_lcd_control_fg",
        "activetricolor": "themecolor.live_lcd_control_fg",
        "activetricolor2": "themecolor.live_lcd_control_fg",
        "tricolor2": "themecolor.live_lcd_control_fg",
    }
    for bid in ("obj-20", "obj-26"):
        assert colour_attrs_targeting(rmp, [bid]) == {}
        assert color_expressions(top_box(rmp, bid)) == minmax_expr_expected, bid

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
            if mr == "p changeButtonStates":
                raise AssertionError(("unexpected colour message", mr, box.get("id"), txt))
            assert len(quoted) == 1 and quoted[0] in (DYN_YELLOW, DYN_DARK), (mr, box.get("id"), txt)
            seen.add(quoted[0])
        if mr == "p changeButtonStates":
            assert seen == set(), (mr, seen)
        else:
            assert DYN_YELLOW in seen and DYN_DARK in seen, (mr, seen)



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
