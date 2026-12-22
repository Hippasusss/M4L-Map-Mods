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
  * root live.path/live.observer watches Song tracks/return_tracks and
    broadcasts ---mmmod_tracks (event-driven, no polling) to every slot
  * live.remote~ uses native Persistent Mapping; legacy/internal "id 0"
    clears are dropped, and only the explicit Unmap/X path (obj-14) can clear
    the remote target
  * SlotStore also emits resolved non-zero targets on a dedicated outlet into
    the same zero-dropping live.remote~ filter, and forces that reassert on
    every track-list event, so track reorders reattach live.remote~ even when
    the parameter id is unchanged and live.observer does not re-emit it
  * p changeButtonStates only updates the X Unmap live.text to "on" with a
    silent "set 1" (and ignores 0) instead of sending raw ints, so a
    transient observer id 0 or UI refresh cannot programmatically make X
    output 0 into p Mapping's clear inlet and spuriously unmap the slot;
    only a real X click clears it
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
S_TRACKS = "---mmmod_tracks"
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
    lp_tracks_id = root_alloc.take(); ids_allocated.append(lp_tracks_id)
    lp_seltrack_id = root_alloc.take(); ids_allocated.append(lp_seltrack_id)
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
    lp_tracks_box = newobj(lp_tracks_id, "live.path live_set", [330.0, 360.0, 130.0, 20.0], 1, 3, ["", "", ""])
    lp_seltrack_box = newobj(lp_seltrack_id, "live.path live_set view selected_track", [330.0, 392.0, 250.0, 20.0], 1, 3, ["", "", ""])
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
            lp_seltrack_box,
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
            line(d250_id, 0, pr_id, 0),
            line("obj-26", 0, pr_id, 0),
            # Event-driven track-list observation (no polling): live.path sends
            # the Song id to both observers (deferred out of the notification
            # context); any tracks/return_tracks change is reduced to a bang
            # and broadcast device-locally to every slot.
            line(lp_tracks_id, 1, d_path_id, 0),
            line(d_path_id, 0, obs_tracks_id, 1),
            line(d_path_id, 0, obs_return_id, 1),
            line(obs_tracks_id, 0, t_tracks_id, 0),
            line(obs_return_id, 0, t_tracks_id, 0),
            # Selecting a track (e.g. while dragging it) also triggers a refresh
            line(lp_seltrack_id, 1, t_tracks_id, 0),
            line(t_tracks_id, 0, s_tracks_id, 0),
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
        ((lp_tracks_id, 1), (d_path_id, 0)),
        ((d_path_id, 0), (obs_tracks_id, 1)),
        ((d_path_id, 0), (obs_return_id, 1)),
        ((obs_tracks_id, 0), (t_tracks_id, 0)),
        ((obs_return_id, 0), (t_tracks_id, 0)),
        ((lp_seltrack_id, 1), (t_tracks_id, 0)),
        ((t_tracks_id, 0), (s_tracks_id, 0)),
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
    r_tracks_id = bp_alloc.take(); ids_allocated.append(r_tracks_id)
    remote_route_id = bp_alloc.take(); ids_allocated.append(remote_route_id)
    remote_sel_id = bp_alloc.take(); ids_allocated.append(remote_sel_id)
    remote_prepend_id = bp_alloc.take(); ids_allocated.append(remote_prepend_id)

    pm_inlet = inlet_box(pm_inlet_id, [1130.0, 23.0, 18.0, 18.0])
    js_box = newobj(js_id, f"js {SLOT_NAME}", [920.0, 176.0, 280.0, 20.0], 7, 6, ["", "", "", "", "", ""])
    r_reply_box = newobj(r_reply_id, f"r {S_REPLY}", [920.0, 108.0, 150.0, 20.0])
    s_hub_box = newobj(s_hub_id, f"s {S_HUB}", [920.0, 142.0, 130.0, 20.0])
    tb_unmap_box = newobj(tb_unmap_id, "t b", [920.0, 74.0, 32.0, 20.0], 1, 1, ["bang"])
    r_tracks_box = newobj(r_tracks_id, f"r {S_TRACKS}", [1090.0, 108.0, 160.0, 20.0])
    remote_route_box = newobj(remote_route_id, "route id", [110.0, 640.0, 66.0, 20.0], 1, 2, ["", ""])
    remote_sel_box = newobj(remote_sel_id, "sel 0", [190.0, 640.0, 36.0, 20.0], 1, 2, ["", ""])
    remote_prepend_box = newobj(remote_prepend_id, "prepend id", [250.0, 632.0, 78.0, 20.0])

    # device-local refresh sender (existing box from previous fix)
    send_box = next(h["box"] for h in pm["boxes"] if h["box"]["id"] == "obj-283")
    assert send_box["text"] == "s mmmod_refresh", send_box["text"]
    send_box["text"] = f"s {S_REFRESH}"

    pm["boxes"].extend(
        [pm_inlet, js_box, r_reply_box, s_hub_box, tb_unmap_box, r_tracks_box,
         remote_route_box, remote_sel_box, remote_prepend_box]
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

    # live.remote~ uses native Persistent Mapping. Its right inlet is fed by
    # legacy id messages from three sources (device load, bypass/value changes,
    # and the observer/display chain). Those paths all emit "id 0" on internal
    # or transient events, including when a mapped track is reordered, which
    # would wipe the natively restored target. Route them through a filter that
    # always passes non-zero mapping ids and always drops "id 0".
    #
    # The only legitimate remote clear is the user pressing Unmap/X. That
    # button is the sole source of p Mapping's clear inlet -> obj-14 "id 0",
    # so obj-14 is wired directly to live.remote~'s right inlet. This clears
    # both the active remote target and its native persistent mapping without
    # allowing any internal/transient id 0 through.
    remote_box = pm_boxes_by_id["obj-121"]
    assert remote_box["text"] == "live.remote~"
    remote_box.setdefault("saved_object_attributes", {})["_persistence"] = 1
    moved_sources = []
    kept_lines = []
    for ln in pm["lines"]:
        pl = ln["patchline"]
        if pl["destination"] == ["obj-121", 1]:
            moved_sources.append(tuple(pl["source"]))
        else:
            kept_lines.append(ln)
    assert sorted(moved_sources) == sorted([("obj-13", 0), ("obj-55", 0), ("obj-64", 0)]), moved_sources
    pm["lines"] = kept_lines
    for src in moved_sources:
        pm["lines"].append(line(src[0], src[1], remote_route_id, 0))
    pm["lines"].extend(
        [
            line(remote_route_id, 0, remote_sel_id, 0),
            # non-zero ids go straight through as "id N"; sel 0's zero outlet
            # is intentionally left unconnected so internal id 0 clears drop
            line(remote_sel_id, 1, remote_prepend_id, 0),
            line(remote_prepend_id, 0, "obj-121", 1),
            # explicit user Unmap/X (obj-14 is driven only by the clear inlet)
            line("obj-14", 0, "obj-121", 1),
        ]
    )

    # Leave the raw getParamInfo text path untouched. The JS re-asserts its
    # custom label over the next half second (and on each poll) through
    # obj-15 (mapped state) and obj-9 (text outlet), so it wins the race with
    # the asynchronous raw-name response without any gate timing dependency.
    pm["lines"].extend(
        [
            # One cord per JS inlet, left to right:
            #   0 raw getParamInfo text, 1 observer id, 2 patcher Map id,
            #   3 unmap bang, 4 hub state, 5 slot index, 6 track-list bang.
            line("obj-84", 1, js_id, 0),
            line("obj-18", 0, js_id, 1),
            line("obj-57", 0, js_id, 2),
            line("obj-14", 0, tb_unmap_id, 0),
            line(tb_unmap_id, 0, js_id, 3),
            line(r_reply_id, 0, js_id, 4),
            line(pm_inlet_id, 0, js_id, 5),
            line(r_tracks_id, 0, js_id, 6),
            line(js_id, 1, s_hub_id, 0),
            line(js_id, 0, "obj-18", 1),
            # Direct non-zero id reassert for live.remote~ (track reorder
            # recovery), merged into the same zero-dropping filter.
            line(js_id, 5, remote_route_id, 0),
            # Also feed the resolved id into p Mapping's register/display/
            # Range~ chain (bypasses the mapped-state gate so a relocated or
            # re-created parameter id updates Range~ and getParamInfo even
            # when the display still shows a mapped parameter).
            line(js_id, 5, "obj-40", 0),
            line(js_id, 2, "obj-15", 0),
            line(js_id, 4, "obj-9", 0),
            line(js_id, 3, "obj-8", 1),
        ]
    )

    pm_cords = cord_set(pm["lines"])
    for required in [
        ((pm_inlet_id, 0), (js_id, 5)),
        ((r_tracks_id, 0), (js_id, 6)),
        ((r_reply_id, 0), (js_id, 4)),
        (("obj-57", 0), (js_id, 2)),
        (("obj-18", 0), (js_id, 1)),
        (("obj-14", 0), (tb_unmap_id, 0)),
        ((tb_unmap_id, 0), (js_id, 3)),
        (("obj-84", 1), (js_id, 0)),
        ((js_id, 1), (s_hub_id, 0)),
        ((js_id, 0), ("obj-18", 1)),
        ((js_id, 5), (remote_route_id, 0)),
        ((js_id, 5), ("obj-40", 0)),
        ((js_id, 2), ("obj-15", 0)),
        ((js_id, 4), ("obj-9", 0)),
        ((js_id, 3), ("obj-8", 1)),
        # native persistent live.remote~ wiring
        ((remote_route_id, 0), (remote_sel_id, 0)),
        ((remote_sel_id, 1), (remote_prepend_id, 0)),
        ((remote_prepend_id, 0), ("obj-121", 1)),
        (("obj-13", 0), (remote_route_id, 0)),
        (("obj-55", 0), (remote_route_id, 0)),
        (("obj-64", 0), (remote_route_id, 0)),
        # explicit Unmap/X clear path only
        (("obj-14", 0), ("obj-121", 1)),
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

    # Exactly two sources may drive live.remote~'s id inlet: non-zero mapped
    # ids from the legacy filter, and the explicit Unmap/X path (obj-14).
    remote_id_sources = sorted(
        c[0] for c in pm_cords if c[1] == ("obj-121", 1)
    )
    assert remote_id_sources == sorted([(remote_prepend_id, 0), ("obj-14", 0)]), remote_id_sources
    # Internal id 0 branch must stay disconnected: sel 0 outlet 0 has no wires.
    assert all(c[0] != (remote_sel_id, 0) for c in pm_cords), "internal id 0 must be dropped"
    # Unmatched (non-"id") messages such as a stray bang must not reach remote.
    assert all(c[0] != (remote_route_id, 1) for c in pm_cords)
    # The direct JS reassert path must feed the non-zero filter, never the
    # live.remote~ id inlet directly.
    assert ((js_id, 5), (remote_route_id, 0)) in pm_cords
    assert all(c[1] != ("obj-121", 1) or c[0] in ((remote_prepend_id, 0), ("obj-14", 0)) for c in pm_cords)
    # No legacy/startup timer may open a zero gate on live.remote~.
    pm_text = json.dumps(pm)
    assert "delay 2200" not in pm_text

    # obj-14 "id 0" must be driven only from the Unmap/X clear inlet chain.
    obj14_sources = sorted(c[0] for c in pm_cords if c[1] == ("obj-14", 0))
    assert obj14_sources == [("obj-7", 1)], obj14_sources

    # MapButton X live.text is a toggle whose outlet feeds p Mapping's clear
    # inlet. p changeButtonStates must not send raw int 0/1 to it (which makes
    # live.text emit the value again, so a transient observer id 0 / display
    # refresh to "Map" looks like an explicit Unmap). Only send a silent
    # "set 1" when mapped; ignore 0 so X is never programmatically cleared or
    # triggered except by an actual mouse click.
    cbs_candidates = [
        h["box"] for h in mp["boxes"]
        if h["box"].get("text") == "p changeButtonStates" and "patcher" in h["box"]
    ]
    assert len(cbs_candidates) == 1, len(cbs_candidates)
    cbs = cbs_candidates[0]["patcher"]
    x_sel_id = bp_alloc.take(); ids_allocated.append(x_sel_id)
    x_set_id = bp_alloc.take(); ids_allocated.append(x_set_id)
    x_sel_box = newobj(x_sel_id, "sel 1", [44.0, 244.0, 33.0, 20.0], 2, 2, ["bang", ""])
    x_set_box = newmsg(x_set_id, "set 1", [36.0, 286.0, 42.0, 20.0])
    cbs_old = cord_set(cbs["lines"])
    assert (("obj-18", 0), ("obj-37", 0)) in cbs_old
    cbs["lines"] = [
        ln for ln in cbs["lines"]
        if not (
            ln["patchline"]["source"] == ["obj-18", 0]
            and ln["patchline"]["destination"] == ["obj-37", 0]
        )
    ]
    cbs["boxes"].extend([x_sel_box, x_set_box])
    cbs["lines"].extend(
        [
            line("obj-18", 0, x_sel_id, 0),
            line(x_sel_id, 0, x_set_id, 0),
            line(x_set_id, 0, "obj-37", 0),
        ]
    )
    cbs_cords = cord_set(cbs["lines"])
    assert (("obj-18", 0), (x_sel_id, 0)) in cbs_cords
    assert ((x_sel_id, 0), (x_set_id, 0)) in cbs_cords
    assert ((x_set_id, 0), ("obj-37", 0)) in cbs_cords
    assert (("obj-18", 0), ("obj-37", 0)) not in cbs_cords
    assert (("obj-17", 0), (x_sel_id, 0)) not in cbs_cords
    assert x_set_box["box"]["maxclass"] == "message"
    assert x_set_box["box"]["text"] == "set 1"

    assert js_box["box"]["numinlets"] == 7
    assert js_box["box"]["numoutlets"] == 6
    js_inlets = sorted(c[1][1] for c in pm_cords if c[1][0] == js_id)
    assert js_inlets == [0, 1, 2, 3, 4, 5, 6], js_inlets
    js_outlets = sorted(c[0][1] for c in pm_cords if c[0][0] == js_id)
    assert js_outlets == [0, 1, 2, 3, 4, 5, 5], js_outlets
    assert pm_boxes_by_id["obj-40"]["text"] == "t b l"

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
        assert '"text" : "r mmmod_tracks"' not in txt
        assert '"text" : "s mmmod_tracks"' not in txt
    assert f'"{S_HUB}"' in re_root_text or S_HUB in re_root_text
    assert S_HUB in re_mb_text and S_REPLY in re_mb_text and S_REFRESH in re_mb_text
    assert S_TRACKS in re_root_text and S_TRACKS in re_mb_text
    assert '"text": "set 1"' in re_mb_text
    re_root_boxes = {h["box"]["id"]: h["box"] for h in re_root["patcher"]["boxes"]}
    assert re_root_boxes[lp_tracks_id]["text"] == "live.path live_set"
    assert re_root_boxes[d_path_id]["text"] == "deferlow"
    assert re_root_boxes[obs_tracks_id]["text"] == "live.observer tracks"
    assert re_root_boxes[obs_return_id]["text"] == "live.observer return_tracks"
    assert re_root_boxes[t_tracks_id]["text"] == "t b"
    assert re_root_boxes[s_tracks_id]["text"] == f"s {S_TRACKS}"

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
