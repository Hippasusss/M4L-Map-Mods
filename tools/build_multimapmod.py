#!/usr/bin/env python3
"""Rebuild MultiMapMod.amxd with persistent, path-aware mapping storage.

Changes vs the current working device:
  * new root hidden Blob parameter [pattr mmmod_maps] (saved in the Live Set)
  * new root JS hub MultiMapMod.MappingHub.js and device-local ---mmmod_* messaging
  * new per-slot JS resolver MultiMapMod.SlotStore.js inside the duplicated
    MapButton's p Mapping
  * every MapButton receives its slot index (1..8) through a new 4th inlet
  * legacy live.observer storage is kept for migration/backwards compatibility
  * previous refresh mechanism uses device-local ---mmmod_refresh names
  * colour scheme aligned with Ableton's native dark grey + orange/cyan palette
    sampled from the factory Envelope Follower / LFO devices (styling only; no
    boxes, cords, labels or JS behaviour are added, removed or rewired)
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
TARGET = ROOT / "dist" / "MultiMapMod.amxd"
BASE = ROOT / "base" / "MultiMapMod.before-redesign.amxd"
HUB_JS_PATH = SRC / "MultiMapMod.MappingHub.js"
SLOT_JS_PATH = SRC / "MultiMapMod.SlotStore.js"
FMT_JS_PATH = SRC / "stringFormat.js"

HUB_NAME = "MultiMapMod.MappingHub.js"
SLOT_NAME = "MultiMapMod.SlotStore.js"
S_HUB = "---mmmod_hub"
S_REPLY = "---mmmod_hub_reply"
S_REFRESH = "---mmmod_refresh"
MAX_EPOCH_OFFSET = 2082844800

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

# =============================================================================
# Native Ableton palette (sampled from factory Envelope Follower / LFO)
# =============================================================================
ROOT_BG = [0.282745, 0.287843, 0.298039, 1.0]  # Envelope Follower root
PANEL_DARK = [0.094118, 0.117647, 0.137255, 1.0]  # LFO panel
PANEL_TINT = [0.137255, 0.145098, 0.160784, 0.4]  # EF/LFO panel overlay
PANEL_BORDER_CLEAR = [0.0, 0.019608, 0.078431, 0.0]  # LFO panel border
CYAN = [0.278431, 0.839216, 1.0, 1.0]  # native parameter accent
CYAN_LIVE = [0.28, 0.84, 1.0, 1.0]  # EF/LFO live.text accent
ORANGE = [1.0, 0.603922, 0.0, 1.0]  # LFO active-toggle orange accent
WHITE_60 = [1.0, 1.0, 1.0, 0.6]  # native live.* text
WHITE_50 = [1.0, 1.0, 1.0, 0.5]  # native header/secondary text
WHITE_40 = [1.0, 1.0, 1.0, 0.4]  # native live.text "on" overlay
WHITE_30 = [1.0, 1.0, 1.0, 0.301961]  # EF/LFO Map button off overlay
WHITE_20 = [1.0, 1.0, 1.0, 0.2]  # native borders/focus border
BLACK_15 = [0.0, 0.0, 0.0, 0.14902]  # EF/LFO X button off overlay
BLACK_15_ACTIVE = [0.0, 0.0, 0.0, 0.15]  # EF/LFO X active-bg overlay
GREY_X_ON = [0.4, 0.4, 0.4, 0.6]  # EF/LFO X button on overlay
DARK_TEXT = [0.094118, 0.117647, 0.137255, 1.0]  # text on cyan/orange active
MUTED_GREY = [0.556863, 0.556863, 0.556863, 1.0]  # native numbox tricolor2
NEEDLE_GREY = [0.321569, 0.321569, 0.321569, 0.6]  # LFO dial needle
ORANGE_CORD = [1.0, 0.603922, 0.0, 0.9]
CYAN_CORD = [0.278431, 0.839216, 1.0, 0.9]
CYAN_GRADIENT = [0.278431, 0.839216, 1.0, 0.4]

# Native colour-message payloads (live.text / live.numbox messages).
MSG_CYAN_1 = "0.28 0.84 1. 1."
MSG_CYAN_05 = "0.28 0.84 1. 0.5"
MSG_CYAN_0 = "0.28 0.84 1. 0."
MSG_WHITE_06 = "1. 1. 1. 0.6"
MSG_WHITE_04 = "1. 1. 1. 0.4"
MSG_WHITE_02 = "1. 1. 1. 0.2"
MSG_WHITE_03 = "1. 1. 1. 0.301961"
MSG_BLACK_015 = "0. 0. 0. 0.14902"
MSG_GREY_X_ON = "0.4 0.4 0.4 0.6"
MSG_DARK_TEXT = "0.094118 0.117647 0.137255 1."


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


# =============================================================================
# Native palette helpers
# =============================================================================
def assert_color(actual, expected, tol=1e-5):
    assert isinstance(actual, list) and len(actual) == 4, (actual, expected)
    assert all(isinstance(v, (int, float)) for v in actual), (actual, expected)
    assert all(abs(a - b) <= tol for a, b in zip(actual, expected)), (actual, expected)


def set_color(box, key, value, old=None):
    if old is not None:
        assert_color(box.get(key), old)
    box[key] = list(value)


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


def recolour_root(rp):
    """Apply native EF/LFO colours to the root MultiMapMod patcher."""
    stats_before = patcher_stats(rp)

    assert_color(rp.get("bgcolor"), ROOT_BG)
    rp["bgcolor"] = list(ROOT_BG)

    # Panels: dark parameter/value wells + translucent parameter-row tint.
    panel = top_box(rp, "obj-7")
    assert panel["maxclass"] == "panel"
    set_color(panel, "bgcolor", PANEL_DARK, old=PANEL_DARK)
    set_color(panel, "bordercolor", PANEL_BORDER_CLEAR, old=PANEL_BORDER_CLEAR)

    panel = top_box(rp, "obj-6")
    assert panel["maxclass"] == "panel"
    set_color(panel, "bgcolor", PANEL_TINT, old=PANEL_TINT)
    set_color(panel, "bordercolor", PANEL_BORDER_CLEAR, old=PANEL_BORDER_CLEAR)

    # Cover/tab subpatcher panels use the same native dark wells.
    cover = top_box(rp, "obj-80")
    assert cover["maxclass"] == "bpatcher" and "patcher" in cover
    cover_p = cover["patcher"]
    p = top_box(cover_p, "obj-1")
    set_color(p, "bgcolor", PANEL_DARK, old=PANEL_DARK)
    set_color(p, "bordercolor", PANEL_BORDER_CLEAR, old=PANEL_BORDER_CLEAR)
    p = top_box(cover_p, "obj-53")
    set_color(p, "bgcolor", PANEL_DARK, old=PANEL_DARK)
    set_color(p, "bordercolor", PANEL_BORDER_CLEAR, old=PANEL_BORDER_CLEAR)
    p = top_box(cover_p, "obj-63")
    set_color(p, "bgcolor", ROOT_BG, old=ROOT_BG)
    set_color(p, "bordercolor", PANEL_BORDER_CLEAR, old=PANEL_BORDER_CLEAR)

    # Bypass row labels: secondary white text, orange active/on accent.
    bypass = [
        h["box"]
        for h in rp["boxes"]
        if h["box"].get("maxclass") == "live.text"
        and h["box"].get("varname", "").startswith("Bypass ")
    ]
    assert len(bypass) == 8, len(bypass)
    for box in bypass:
        # Base uses both 0.5 and 0.501961 for Bypass text alpha; normalise to 0.5.
        assert any(
            all(abs(a - b) <= 1e-5 for a, b in zip(box["textcolor"], expected))
            for expected in (WHITE_50, [1.0, 1.0, 1.0, 0.501961])
        ), box["textcolor"]
        set_color(box, "textcolor", WHITE_50)
        set_color(box, "activetextcolor", WHITE_50, old=WHITE_50)
        set_color(box, "activetextoncolor", ORANGE, old=CYAN)

    # Row state toggles: translucent white off, native orange on accent.
    toggles = [h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.toggle"]
    assert len(toggles) == 8, len(toggles)
    for box in toggles:
        set_color(box, "bgcolor", WHITE_30, old=WHITE_30)
        set_color(box, "bgoncolor", WHITE_30, old=WHITE_30)
        set_color(box, "activebgoncolor", ORANGE, old=CYAN)

    # Curve numboxes: white 0.2 borders, white 0.6 text, cyan active track.
    curve_numboxes = [
        h["box"] for h in rp["boxes"] if h["box"].get("maxclass") == "live.numbox"
    ]
    assert len(curve_numboxes) == 8, len(curve_numboxes)
    for box in curve_numboxes:
        assert box.get("varname", "").startswith("Curve"), box.get("varname")
        set_color(box, "activebgcolor", [0.0, 0.0, 0.0, 0.0])
        set_color(box, "activetricolor", CYAN, old=MUTED_GREY)
        set_color(box, "activetricolor2", CYAN, old=CYAN)
        set_color(box, "activeslidercolor", CYAN, old=CYAN)
        set_color(box, "tricolor2", MUTED_GREY, old=MUTED_GREY)
        set_color(
            box, "bordercolor", WHITE_20, old=[0.270588, 0.290196, 0.309804, 1.0]
        )
        set_color(
            box, "focusbordercolor", WHITE_20, old=[0.27451, 0.294118, 0.309804, 1.0]
        )
        set_color(box, "textcolor", WHITE_60, old=WHITE_50)

    # Input dial: native LFO needle grey, cyan active arc, white 0.6 label.
    dial = top_box(rp, "obj-4")
    assert dial["maxclass"] == "live.dial" and dial.get("varname") == "Input"
    set_color(dial, "activedialcolor", CYAN, old=CYAN)
    set_color(dial, "activeneedlecolor", WHITE_40, old=WHITE_40)
    set_color(dial, "needlecolor", NEEDLE_GREY, old=[0.4, 0.4, 0.4, 0.6])
    set_color(dial, "bordercolor", WHITE_20, old=WHITE_20)
    set_color(dial, "focusbordercolor", WHITE_20, old=WHITE_20)
    set_color(dial, "textcolor", WHITE_60, old=WHITE_60)
    set_color(dial, "tricolor", CYAN, old=CYAN)
    set_color(dial, "tribordercolor", CYAN, old=CYAN)

    # Column headers: native secondary white text.
    for h in rp["boxes"]:
        box = h["box"]
        if box.get("maxclass") == "comment" and box.get("text") in (
            "Curve",
            "Max",
            "Min",
            "Parameter",
        ):
            set_color(box, "textcolor", WHITE_50)

    # Tab Open/Closed button: remove legacy slate-blue alpha values, keep native
    # grey off-text + cyan active text.
    tab = top_box(rp, "obj-56")
    assert tab.get("maxclass") == "live.text" and tab.get("varname") == "Tab Open[1]"
    set_color(
        tab,
        "bgcolor",
        [0.094118, 0.117647, 0.137255, 0.0],
        old=[0.572549, 0.615686, 0.658824, 0.0],
    )
    set_color(
        tab,
        "bgoncolor",
        [1.0, 1.0, 1.0, 0.0],
        old=[0.815686, 0.847059, 0.886275, 0.0],
    )
    set_color(tab, "textcolor", MUTED_GREY, old=MUTED_GREY)
    set_color(tab, "activetextcolor", CYAN, old=CYAN)
    set_color(tab, "activetextoncolor", DARK_TEXT, old=DARK_TEXT)

    # Patching-view gradient on message box obj-181: native cyan -> dark well.
    grad = top_box(rp, "obj-181")
    assert grad.get("maxclass") == "message" and grad.get("text") == "322"
    set_color(grad, "bgcolor", CYAN_GRADIENT, old=[1.0, 1.0, 1.0, 0.4])
    set_color(grad, "bgcolor2", PANEL_DARK, old=[0.290196, 0.309804, 0.301961, 1.0])
    set_color(
        grad,
        "bgfillcolor_color",
        PANEL_DARK,
        old=[0.290196, 0.309804, 0.301961, 1.0],
    )
    set_color(grad, "bgfillcolor_color1", CYAN_GRADIENT, old=[1.0, 1.0, 1.0, 0.4])
    set_color(
        grad,
        "bgfillcolor_color2",
        PANEL_DARK,
        old=[0.290196, 0.309804, 0.301961, 1.0],
    )

    assert patcher_stats(rp) == stats_before


def recolour_mapbutton(mp):
    """Apply native EF/LFO colours to the duplicated MapButton patcher."""
    stats_before = patcher_stats(mp)

    # MapButton editor canvas: dark native well (matches Map8's M4L MapButton).
    assert_color(mp.get("bgcolor"), [0.572549, 0.615686, 0.658824, 1.0])
    mp["bgcolor"] = list(PANEL_DARK)

    # X (unmap) button: native translucent black off-state, cyan active/accent.
    x_btn = top_box(mp, "obj-15")
    assert x_btn["maxclass"] == "live.text" and x_btn.get("text") == "X"
    set_color(x_btn, "activebgcolor", BLACK_15_ACTIVE, old=[0.0, 0.0, 0.0, 0.0])
    set_color(x_btn, "activebgoncolor", CYAN, old=CYAN)
    set_color(
        x_btn, "activetextcolor", WHITE_60, old=[1.0, 1.0, 1.0, 0.501961]
    )
    set_color(x_btn, "activetextoncolor", DARK_TEXT, old=DARK_TEXT)
    set_color(x_btn, "bgcolor", BLACK_15, old=[0.0, 0.0, 0.0, 0.0])
    set_color(x_btn, "bgoncolor", GREY_X_ON, old=[0.27, 0.29, 0.31, 1.0])
    set_color(x_btn, "bordercolor", WHITE_20, old=[0.27, 0.29, 0.31, 1.0])
    set_color(
        x_btn,
        "focusbordercolor",
        WHITE_20,
        old=[0.27451, 0.294118, 0.309804, 1.0],
    )
    set_color(x_btn, "textcolor", WHITE_60, old=WHITE_50)

    # Map button: translucent white off-state, cyan active, dark active text.
    map_btn = top_box(mp, "obj-19")
    assert map_btn["maxclass"] == "live.text" and map_btn.get("text") == "Map"
    set_color(map_btn, "activebgcolor", CYAN_LIVE, old=[0.28, 0.84, 1.0, 0.0])
    set_color(map_btn, "activebgoncolor", CYAN_LIVE, old=CYAN_LIVE)
    set_color(map_btn, "activetextcolor", WHITE_60, old=WHITE_50)
    set_color(map_btn, "bgcolor", WHITE_30, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "bgoncolor", WHITE_40, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "bordercolor", WHITE_20, old=[0.27, 0.29, 0.31, 1.0])
    set_color(map_btn, "focusbordercolor", WHITE_20, old=WHITE_20)
    set_color(map_btn, "textcolor", WHITE_60, old=WHITE_50)

    # Min/Max live.numboxes: native white borders/text, cyan active tricolor.
    for bid in ("obj-20", "obj-26"):
        box = top_box(mp, bid)
        assert box["maxclass"] == "live.numbox"
        set_color(box, "activebgcolor", [0.0, 0.0, 0.0, 0.0])
        set_color(box, "activetricolor", CYAN, old=CYAN)
        set_color(box, "activetricolor2", CYAN, old=CYAN)
        set_color(
            box, "bordercolor", WHITE_20, old=[0.27451, 0.294118, 0.309804, 1.0]
        )
        set_color(box, "focusbordercolor", WHITE_20, old=WHITE_20)
        set_color(box, "textcolor", WHITE_60, old=WHITE_50)
        set_color(box, "tricolor2", MUTED_GREY, old=MUTED_GREY)

    # Patching-view comments: readable secondary white on the dark canvas.
    for h in mp["boxes"]:
        box = h["box"]
        if box.get("maxclass") == "comment":
            set_color(
                box,
                "textcolor",
                WHITE_50,
                old=[0.65098, 0.666667, 0.662745, 1.0],
            )

    # Native patch-cord accents in p Mapping.
    def recolour_lines(patcher):
        for line_holder in patcher.get("lines", []):
            pl = line_holder["patchline"]
            if "color" not in pl:
                continue
            if pl["color"] == [0.784314, 0.145098, 0.023529, 0.9]:
                pl["color"] = list(ORANGE_CORD)
            elif pl["color"] == [0.32549, 0.345098, 0.372549, 0.9]:
                pl["color"] = list(CYAN_CORD)
            else:
                raise AssertionError(("unexpected cord colour", pl["color"]))
        for h in patcher.get("boxes", []):
            if "patcher" in h["box"]:
                recolour_lines(h["box"]["patcher"])

    recolour_lines(mp)

    # p mapped: active Map text follows native white 0.6 / cyan accent.
    mapped = find_box_by_text(mp, "p mapped")["patcher"]
    set_msg(
        top_box(mapped, "obj-4"),
        f"activetextcolor {MSG_CYAN_1}",
    )
    set_msg(
        top_box(mapped, "obj-3"),
        "activetextcolor 1. 1. 1. 0.5",
        f"activetextcolor {MSG_WHITE_06}",
    )

    # p inactive: outlet obj-30 (x=50) -> X button; outlet obj-2 (x=154) -> Map.
    inactive = find_box_by_text(mp, "p inactive")["patcher"]
    set_msg(
        top_box(inactive, "obj-4"),
        "bgoncolor 0.27 0.29 0.31 1.",
        f"bgoncolor {MSG_GREY_X_ON}",
    )
    set_msg(
        top_box(inactive, "obj-5"),
        "bgcolor 0.27 0.29 0.31 1.",
        f"bgcolor {MSG_BLACK_015}",
    )
    set_msg(
        top_box(inactive, "obj-6"),
        "textcolor 1. 1. 1. 0.5",
        f"textcolor {MSG_WHITE_06}",
    )
    set_msg(
        top_box(inactive, "obj-23"),
        "bgoncolor 0.27 0.29 0.31 1.",
        f"bgoncolor {MSG_WHITE_04}",
    )
    set_msg(
        top_box(inactive, "obj-24"),
        "bgcolor 0.27 0.29 0.31 1.",
        f"bgcolor {MSG_WHITE_03}",
    )
    set_msg(
        top_box(inactive, "obj-25"),
        "bordercolor 0.27 0.29 0.31 1.",
        f"bordercolor {MSG_WHITE_02}",
    )

    # p color: keep native cyan active-bgon intensity pulses.
    colour_p = find_box_by_text(mp, "p color")["patcher"]
    set_msg(
        top_box(colour_p, "obj-9"),
        f"activebgoncolor {MSG_CYAN_05}",
    )
    set_msg(
        top_box(colour_p, "obj-2"),
        f"activebgoncolor {MSG_CYAN_1}",
    )

    # p changeButtonStates: textcolor for numboxes/outlet, X off-state, Map active.
    states = find_box_by_text(mp, "p changeButtonStates")["patcher"]
    for bid in ("obj-22", "obj-14", "obj-23"):
        set_msg(
            top_box(states, bid),
            "textcolor 1. 1. 1. 0.5",
            f"textcolor {MSG_WHITE_06}",
        )
    set_msg(top_box(states, "obj-7"), f"textcolor {MSG_CYAN_1}")
    set_msg(
        top_box(states, "obj-24"),
        "bgcolor 0. 0. 0. 0.",
        f"bgcolor {MSG_BLACK_015}",
    )
    set_msg(
        top_box(states, "obj-21"),
        "bgoncolor 0.27 0.29 0.31 1.",
        f"bgoncolor {MSG_GREY_X_ON}",
    )
    set_msg(
        top_box(states, "obj-20"),
        "activetextcolor 1. 1. 1. 0.5",
        f"activetextcolor {MSG_WHITE_06}",
    )
    set_msg(top_box(states, "obj-15"), f"activebgoncolor {MSG_CYAN_1}")

    # p Mapping: mapped/unmapped Map button colours (cyan/orange native accents).
    mapping = find_box_by_text(mp, "p Mapping")["patcher"]
    set_msg(
        top_box(mapping, "obj-60"),
        f"activebgcolor {MSG_CYAN_0}",
    )
    set_msg(
        top_box(mapping, "obj-59"),
        f"activebgcolor {MSG_CYAN_1}",
    )
    set_msg(
        top_box(mapping, "obj-48"),
        f"bordercolor {MSG_CYAN_1}",
    )
    set_msg(
        top_box(mapping, "obj-46"),
        "bordercolor 0.27 0.29 0.31 1.",
        f"bordercolor {MSG_WHITE_02}",
    )
    set_msg(
        top_box(mapping, "obj-43"),
        "activetextcolor 0.09 0.12 0.14 1.",
        f"activetextcolor {MSG_DARK_TEXT}",
    )
    set_msg(
        top_box(mapping, "obj-42"),
        "activetextcolor 1. 1. 1. 0.5",
        f"activetextcolor {MSG_WHITE_06}",
    )

    # Range~ patching-view gradient message: native orange -> dark well.
    rangep = find_box_by_text(mp, "patcher Range~")["patcher"]
    grad = top_box(rangep, "obj-27")
    assert grad.get("maxclass") == "message" and grad.get("text") == "0.614173"
    set_color(grad, "bgcolor", ORANGE, old=[0.784314, 0.145098, 0.023529, 1.0])
    set_color(grad, "bgcolor2", PANEL_DARK, old=[0.290196, 0.309804, 0.301961, 1.0])
    set_color(
        grad,
        "bgfillcolor_color",
        PANEL_DARK,
        old=[0.290196, 0.309804, 0.301961, 1.0],
    )
    set_color(
        grad,
        "bgfillcolor_color1",
        ORANGE,
        old=[0.784314, 0.145098, 0.023529, 1.0],
    )
    set_color(
        grad,
        "bgfillcolor_color2",
        PANEL_DARK,
        old=[0.290196, 0.309804, 0.301961, 1.0],
    )

    assert patcher_stats(mp) == stats_before


def main() -> int:
    old_bytes = BASE.read_bytes()
    old_hash = sha256(old_bytes)
    print(f"base: {BASE} ({len(old_bytes)} bytes, sha256={old_hash})")

    hub_js = HUB_JS_PATH.read_bytes()
    slot_js = SLOT_JS_PATH.read_bytes()
    fmt_js = FMT_JS_PATH.read_bytes()
    now_max = int(time.time()) + MAX_EPOCH_OFFSET

    header, entries = parse_amxd(old_bytes)
    old_names = [e["name"] for e in entries]
    assert old_names == [
        "MultiMapMod.amxd",
        "MultiMapMod.MapButton.maxpat",
        "stringFormat.js",
        "ArrowOn.svg",
        "ArrowOff.svg",
    ], old_names
    old_root_obj = json.loads(entries[0]["payload"].rstrip(b"\0").decode("utf-8"))
    old_mb_obj = json.loads(entries[1]["payload"].decode("utf-8"))
    root = copy.deepcopy(old_root_obj)
    mb = copy.deepcopy(old_mb_obj)

    # =====================================================================
    # ROOT
    # =====================================================================
    rp = root["patcher"]
    root_alloc = IdAlloc(all_ids(old_root_obj))
    ids_allocated = []

    # device-local refresh receive (existing box from previous fix)
    refresh_box = next(h["box"] for h in rp["boxes"] if h["box"]["id"] == "obj-280")
    assert refresh_box["text"] == "r mmmod_refresh", refresh_box["text"]
    refresh_box["text"] = f"r {S_REFRESH}"
    ids_allocated.append("obj-280(reuse)")

    # dependency cache: describe the two new JS files
    dep_cache = rp["dependency_cache"]
    assert [d["name"] for d in dep_cache][:2] == ["MultiMapMod.MapButton.maxpat", "stringFormat.js"]
    assert all(d["name"] not in (HUB_NAME, SLOT_NAME) for d in dep_cache)
    dep_cache.insert(2, {"name": HUB_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})
    dep_cache.insert(3, {"name": SLOT_NAME, "bootpath": "", "type": "TEXT", "implicit": 1})

    # new root objects
    pr_id = root_alloc.take(); ids_allocated.append(pr_id)
    hub_id = root_alloc.take(); ids_allocated.append(hub_id)
    r_hub_id = root_alloc.take(); ids_allocated.append(r_hub_id)
    pre_id = root_alloc.take(); ids_allocated.append(pre_id)
    s_reply_id = root_alloc.take(); ids_allocated.append(s_reply_id)
    d250_id = root_alloc.take(); ids_allocated.append(d250_id)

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
            "restore": ["MMMOD1:%7B%7D"],
            "saved_attribute_attributes": {
                "valueof": {
                    "parameter_mmin": 0.0,
                    "parameter_type": 3,
                    "parameter_initial_enable": 0,
                    "parameter_shortname": "mmmod_maps",
                    "parameter_invisible": 1,
                    "parameter_modmax": 127.0,
                    "parameter_annotation_name": "",
                    "parameter_longname": "mmmod_maps",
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
            "text": "pattr mmmod_maps @invisible 1 @thru 0 @autorestore 0",
            "varname": "mmmod_maps",
        }
    }
    hub_box = newobj(hub_id, f"js {HUB_NAME}", [540.0, 236.0, 210.0, 20.0], 1, 2, ["", ""])
    r_hub_box = newobj(r_hub_id, f"r {S_HUB}", [330.0, 192.0, 140.0, 20.0])
    pre_box = newobj(pre_id, "prepend mmmod_state", [540.0, 192.0, 150.0, 20.0])
    s_reply_box = newobj(s_reply_id, f"s {S_REPLY}", [540.0, 280.0, 160.0, 20.0])
    d250_box = newobj(d250_id, "delay 250", [94.0, 312.0, 64.0, 20.0])

    rp["boxes"].extend([pattr_box, hub_box, r_hub_box, pre_box, s_reply_box, d250_box])
    rp["lines"].extend(
        [
            line(r_hub_id, 0, hub_id, 0),
            line(pre_id, 0, hub_id, 0),
            line(pr_id, 0, pre_id, 0),
            line(hub_id, 0, pr_id, 0),
            line(hub_id, 1, s_reply_id, 0),
            line("obj-27", 0, d250_id, 0),
            line(d250_id, 0, pr_id, 0),
            line("obj-26", 0, pr_id, 0),
        ]
    )

    # bpatcher instances: add 4th inlet and loadmess setindex N -> inlet 3
    root_boxes_by_id = {h["box"]["id"]: h["box"] for h in rp["boxes"]}
    for bid, n in MAP_INSTANCES:
        bx = root_boxes_by_id[bid]
        assert bx.get("maxclass") == "bpatcher", bid
        assert bx.get("varname", "").startswith("M4L.MapButtonMultiSingle"), (bid, bx.get("varname"))
        assert bx.get("numinlets") == 3, (bid, bx.get("numinlets"))
        bx["numinlets"] = 4
        lm_id = root_alloc.take(); ids_allocated.append(lm_id)
        lm = newobj(lm_id, f"loadmess setindex {n}", [940.0, 520.0 + n * 26.0, 120.0, 20.0])
        rp["boxes"].append(lm)
        rp["lines"].append(line(lm_id, 0, bid, 3))

    # sanity on root expected wires
    root_cords = cord_set(rp["lines"])
    for required in [
        ((r_hub_id, 0), (hub_id, 0)),
        ((pre_id, 0), (hub_id, 0)),
        ((pr_id, 0), (pre_id, 0)),
        ((hub_id, 0), (pr_id, 0)),
        ((hub_id, 1), (s_reply_id, 0)),
        (("obj-27", 0), (d250_id, 0)),
        ((d250_id, 0), (pr_id, 0)),
        (("obj-26", 0), (pr_id, 0)),
    ]:
        assert required in root_cords, required
    for bid, n in MAP_INSTANCES:
        assert any(
            c[1] == (bid, 3) and root_boxes_by_id.get(c[0][0]) is None
            for c in root_cords
        ), bid

    # =====================================================================
    # MAPBUTTON DUPLICATE
    # =====================================================================
    bp_alloc = IdAlloc(all_ids(old_mb_obj))
    mp = mb["patcher"]
    mapping_trail, mapping_box = find_p_mapping(mp)
    pm = mapping_box["patcher"]

    # MapButton root: new 4th inlet (far right) -> p Mapping's new 5th inlet
    mb_inlet_id = bp_alloc.take(); ids_allocated.append(mb_inlet_id)
    mb_inlet = inlet_box(mb_inlet_id, [900.0, 16.246643, 18.0, 18.0])
    mp["boxes"].append(mb_inlet)
    mp["lines"].append(line(mb_inlet_id, 0, mapping_box["id"], 4))

    pm_inlet_id = bp_alloc.take(); ids_allocated.append(pm_inlet_id)
    js_id = bp_alloc.take(); ids_allocated.append(js_id)
    r_reply_id = bp_alloc.take(); ids_allocated.append(r_reply_id)
    s_hub_id = bp_alloc.take(); ids_allocated.append(s_hub_id)
    tb_unmap_id = bp_alloc.take(); ids_allocated.append(tb_unmap_id)

    pm_inlet = inlet_box(pm_inlet_id, [1130.0, 23.0, 18.0, 18.0])
    js_box = newobj(js_id, f"js {SLOT_NAME}", [920.0, 176.0, 280.0, 20.0], 6, 5, ["", "", "", "", ""])
    r_reply_box = newobj(r_reply_id, f"r {S_REPLY}", [920.0, 108.0, 150.0, 20.0])
    s_hub_box = newobj(s_hub_id, f"s {S_HUB}", [920.0, 142.0, 130.0, 20.0])
    tb_unmap_box = newobj(tb_unmap_id, "t b", [920.0, 74.0, 32.0, 20.0], 1, 1, ["bang"])

    # device-local refresh sender (existing box from previous fix)
    send_box = next(h["box"] for h in pm["boxes"] if h["box"]["id"] == "obj-283")
    assert send_box["text"] == "s mmmod_refresh", send_box["text"]
    send_box["text"] = f"s {S_REFRESH}"

    pm["boxes"].extend(
        [pm_inlet, js_box, r_reply_box, s_hub_box, tb_unmap_box]
    )

    pm_boxes_by_id = {h["box"]["id"]: h["box"] for h in pm["boxes"]}
    assert pm_boxes_by_id["obj-57"]["text"] == "patcher Map"
    assert pm_boxes_by_id["obj-18"]["text"] == "live.observer id"
    assert pm_boxes_by_id["obj-14"]["text"] == "id 0"
    assert pm_boxes_by_id["obj-84"]["text"] == "p getParamInfo"
    assert pm_boxes_by_id["obj-15"]["text"] == "zl compare text Map"
    assert pm_boxes_by_id["obj-8"]["text"] == "js stringFormat.js"
    assert pm_boxes_by_id["obj-8"]["numinlets"] == 1
    pm_boxes_by_id["obj-8"]["numinlets"] = 2  # right inlet: custom label
    assert pm_boxes_by_id["obj-9"]["maxclass"] == "outlet"

    # Leave the raw getParamInfo text path untouched. The JS re-asserts its
    # custom label over the next half second (and on each poll) through
    # obj-15 (mapped state) and obj-9 (text outlet), so it wins the race with
    # the asynchronous raw-name response without any gate timing dependency.
    pm["lines"].extend(
        [
            # One cord per JS inlet, left to right:
            #   0 raw getParamInfo text, 1 observer id, 2 patcher Map id,
            #   3 unmap bang, 4 hub state, 5 slot index.
            line("obj-84", 1, js_id, 0),
            line("obj-18", 0, js_id, 1),
            line("obj-57", 0, js_id, 2),
            line("obj-14", 0, tb_unmap_id, 0),
            line(tb_unmap_id, 0, js_id, 3),
            line(r_reply_id, 0, js_id, 4),
            line(pm_inlet_id, 0, js_id, 5),
            line(js_id, 1, s_hub_id, 0),
            line(js_id, 0, "obj-18", 1),
            line(js_id, 2, "obj-15", 0),
            line(js_id, 4, "obj-9", 0),
            line(js_id, 3, "obj-8", 1),
        ]
    )

    pm_cords = cord_set(pm["lines"])
    for required in [
        ((pm_inlet_id, 0), (js_id, 5)),
        ((r_reply_id, 0), (js_id, 4)),
        (("obj-57", 0), (js_id, 2)),
        (("obj-18", 0), (js_id, 1)),
        (("obj-14", 0), (tb_unmap_id, 0)),
        ((tb_unmap_id, 0), (js_id, 3)),
        (("obj-84", 1), (js_id, 0)),
        ((js_id, 1), (s_hub_id, 0)),
        ((js_id, 0), ("obj-18", 1)),
        ((js_id, 2), ("obj-15", 0)),
        ((js_id, 4), ("obj-9", 0)),
        ((js_id, 3), ("obj-8", 1)),
        # raw display path untouched
        (("obj-84", 1), ("obj-15", 0)),
        (("obj-84", 1), ("obj-8", 0)),
        (("obj-8", 0), ("obj-9", 0)),
        # prior fixes remain
        (("obj-14", 0), ("obj-18", 1)),
        (("obj-34", 0), ("obj-280", 0)),
        (("obj-280", 0), ("obj-281", 0)),
        (("obj-280", 1), ("obj-282", 0)),
        (("obj-281", 0), ("obj-283", 0)),
        (("obj-282", 0), ("obj-283", 0)),
    ]:
        assert required in pm_cords, required

    # check inlet ordering is as intended
    pm_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in pm["boxes"] if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in pm_inlets] == ["obj-12", "obj-20", "obj-10", "obj-52", pm_inlet_id], pm_inlets
    mp_inlets = sorted(
        [(h["box"]["patching_rect"][0], h["box"]["id"]) for h in mp["boxes"] if h["box"].get("maxclass") == "inlet"]
    )
    assert [x[1] for x in mp_inlets] == ["obj-1", "obj-3", "obj-8", mb_inlet_id], mp_inlets

    # =====================================================================
    # NATIVE ABLETON RECOLOUR (styling attributes only; no structure changes)
    # =====================================================================
    recolour_root(rp)
    recolour_mapbutton(mp)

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
            new_entries.append({"name": HUB_NAME, "type": "TEXT", "payload": hub_js, "vers": 0, "flag": 0, "mdat": now_max})
            new_entries.append({"name": SLOT_NAME, "type": "TEXT", "payload": slot_js, "vers": 0, "flag": 0, "mdat": now_max})
        else:
            new_entries.append(dict(e))
    assert [e["name"] for e in new_entries] == [
        "MultiMapMod.amxd",
        "MultiMapMod.MapButton.maxpat",
        "stringFormat.js",
        HUB_NAME,
        SLOT_NAME,
        "ArrowOn.svg",
        "ArrowOff.svg",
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
    assert by_name["ArrowOn.svg"]["payload"] == entries[3]["payload"]
    assert by_name["ArrowOff.svg"]["payload"] == entries[4]["payload"]
    for name in (HUB_NAME, SLOT_NAME):
        assert by_name[name]["type"] == "TEXT"

    # no accidental un-scoped send/receive names introduced
    re_root_text = re_entries[0]["payload"].decode("utf-8", "ignore")
    re_mb_text = re_entries[1]["payload"].decode("utf-8", "ignore")
    for txt in (re_root_text, re_mb_text):
        assert '"text" : "r mmmod_refresh"' not in txt
        assert '"text" : "s mmmod_refresh"' not in txt
        assert '"text" : "r mmmod_hub"' not in txt
        assert '"text" : "s mmmod_hub"' not in txt
    assert f'"{S_HUB}"' in re_root_text or S_HUB in re_root_text
    assert S_HUB in re_mb_text and S_REPLY in re_mb_text and S_REFRESH in re_mb_text

    # check top-level object ids unique in root and p Mapping/MapButton root
    top_ids = [h["box"]["id"] for h in re_root["patcher"]["boxes"]]
    assert len(top_ids) == len(set(top_ids))
    re_pm = find_p_mapping(re_mb["patcher"])[1]["patcher"]
    pm_ids = [h["box"]["id"] for h in re_pm["boxes"]]
    assert len(pm_ids) == len(set(pm_ids))
    assert all(re.match(r"obj-\d+$", i) or i == "obj-280(reuse)" for i in ids_allocated)

    # pattr box attributes survived serialization
    pr_box = {h["box"]["id"]: h["box"] for h in re_root["patcher"]["boxes"]}[pr_id]
    assert pr_box["saved_object_attributes"]["parameter_enable"] == 1
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_type"] == 3
    assert pr_box["saved_attribute_attributes"]["valueof"]["parameter_invisible"] == 1
    assert pr_box["restore"] == ["MMMOD1:%7B%7D"]
    dep_names = [d["name"] for d in re_root["patcher"]["dependency_cache"]]
    assert dep_names[:4] == ["MultiMapMod.MapButton.maxpat", "stringFormat.js", HUB_NAME, SLOT_NAME], dep_names

    # ---------------------------------------------------------------------
    # Native palette checks (post-serialization)
    # ---------------------------------------------------------------------
    rrp = re_root["patcher"]
    rmp = re_mb["patcher"]
    assert_color(rrp["bgcolor"], ROOT_BG)
    assert_color(rmp["bgcolor"], PANEL_DARK)
    assert_color(top_box(rrp, "obj-7")["bgcolor"], PANEL_DARK)
    assert_color(top_box(rrp, "obj-6")["bgcolor"], PANEL_TINT)
    assert_color(top_box(rrp, "obj-4")["needlecolor"], NEEDLE_GREY)
    assert_color(top_box(rrp, "obj-4")["activedialcolor"], CYAN)

    re_bypass = [
        h["box"]
        for h in rrp["boxes"]
        if h["box"].get("maxclass") == "live.text"
        and h["box"].get("varname", "").startswith("Bypass ")
    ]
    assert len(re_bypass) == 8
    for box in re_bypass:
        assert_color(box["activetextoncolor"], ORANGE)
        assert_color(box["textcolor"], WHITE_50)

    re_toggles = [
        h["box"] for h in rrp["boxes"] if h["box"].get("maxclass") == "live.toggle"
    ]
    assert len(re_toggles) == 8
    for box in re_toggles:
        assert_color(box["activebgoncolor"], ORANGE)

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

    re_x = top_box(rmp, "obj-15")
    for key, value in (
        ("activebgcolor", BLACK_15_ACTIVE),
        ("bgcolor", BLACK_15),
        ("bgoncolor", GREY_X_ON),
        ("bordercolor", WHITE_20),
        ("textcolor", WHITE_60),
        ("activetextcolor", WHITE_60),
    ):
        assert_color(re_x[key], value)
    re_map = top_box(rmp, "obj-19")
    for key, value in (
        ("activebgcolor", CYAN_LIVE),
        ("activebgoncolor", CYAN_LIVE),
        ("bgcolor", WHITE_30),
        ("bgoncolor", WHITE_40),
        ("bordercolor", WHITE_20),
        ("textcolor", WHITE_60),
    ):
        assert_color(re_map[key], value)
    for bid in ("obj-20", "obj-26"):
        box = top_box(rmp, bid)
        assert_color(box["bordercolor"], WHITE_20)
        assert_color(box["textcolor"], WHITE_60)
    for mr, expected in (
        ("p mapped", ("activetextcolor 1. 1. 1. 0.6",)),
        ("p inactive", (
            "bgoncolor 0.4 0.4 0.4 0.6",
            "bgcolor 0. 0. 0. 0.14902",
            "textcolor 1. 1. 1. 0.6",
            "bgoncolor 1. 1. 1. 0.4",
            "bgcolor 1. 1. 1. 0.301961",
            "bordercolor 1. 1. 1. 0.2",
        )),
        ("p Mapping", (
            "bordercolor 1. 1. 1. 0.2",
            "activetextcolor 0.094118 0.117647 0.137255 1.",
            "activetextcolor 1. 1. 1. 0.6",
        )),
    ):
        texts = {
            h["box"].get("text")
            for h in find_box_by_text(rmp, mr)["patcher"]["boxes"]
        }
        for needle in expected:
            assert needle in texts, (mr, needle)
    for old_fragment in (
        "0.27 0.29 0.31 1.",
        "activetextcolor 0.09 0.12 0.14 1.",
        "0.784314",
        "0.572549",
        "0.65098",
    ):
        assert old_fragment not in re_root_text, old_fragment
        assert old_fragment not in re_mb_text, old_fragment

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
    print(f"MapButton p Mapping boxes {len(old_mb_obj['patcher']['boxes'])} -> {len(re_mb['patcher']['boxes'])} (incl. nested); p Mapping lines {len(re_pm['lines'])}")
    print(f"new object ids: {', '.join(ids_allocated)}")
    print(f"target after: {len(new_bytes)} bytes sha256={sha256(new_bytes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
