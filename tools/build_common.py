"""Shared helpers for building the M4L Map Mods Max for Live devices."""

from __future__ import annotations

import copy
import hashlib
import json
import struct
from pathlib import Path

MB_LAYOUT_PATH = Path(__file__).resolve().parent.parent / "shared" / "base" / "MapButtonLayout.json"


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


def outlet_box(bid, rect):
    return {
        "box": {
            "id": bid,
            "maxclass": "outlet",
            "numinlets": 1,
            "numoutlets": 0,
            "patching_rect": rect,
            "style": "",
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


def iter_boxes(patcher, trail=""):
    for holder in patcher.get("boxes", []):
        box = holder["box"]
        tr = trail + "/" + box.get("id", "?")
        yield tr, box
        if "patcher" in box:
            yield from iter_boxes(box["patcher"], tr)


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

    def local_key(key):
        src, dst = key.split("->")
        src0, src1 = src.split(":")
        dst0, dst1 = dst.split(":")
        return f"{local(src0)}:{src1}->{local(dst0)}:{dst1}"

    for path, routing in layout.get("line_routing", {}).items():
        if path == "":
            patcher = mp
        else:
            patcher = find_box_by_text(mp, path)["patcher"]
        lines = patcher.get("lines", [])
        for ln in lines:
            pl = ln["patchline"]
            pl.pop("midpoints", None)
            pl.pop("order", None)
        if not routing:
            continue
        lines_by_key = {}
        for ln in lines:
            pl = ln["patchline"]
            key = (
                f"{pl['source'][0]}:{pl['source'][1]}->"
                f"{pl['destination'][0]}:{pl['destination'][1]}"
            )
            assert key not in lines_by_key, (path, key)
            lines_by_key[key] = pl
        mapped = {local_key(key): attrs for key, attrs in routing.items()}
        missing = sorted(set(mapped) - set(lines_by_key))
        assert not missing, (path, missing)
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

    def local_key(key):
        src, dst = key.split("->")
        src0, src1 = src.split(":")
        dst0, dst1 = dst.split(":")
        return f"{local(src0)}:{src1}->{local(dst0)}:{dst1}"

    for path, routing in layout.get("line_routing", {}).items():
        patcher = mp if path == "" else find_box_by_text(mp, path)["patcher"]
        expected = {local_key(key): attrs for key, attrs in routing.items()}
        lines_by_key = {}
        for ln in patcher.get("lines", []):
            pl = ln["patchline"]
            key = (
                f"{pl['source'][0]}:{pl['source'][1]}->"
                f"{pl['destination'][0]}:{pl['destination'][1]}"
            )
            lines_by_key[key] = pl
        for key, attrs in expected.items():
            pl = lines_by_key[key]
            if "midpoints" in attrs:
                assert pl.get("midpoints") == attrs["midpoints"], (path, key, "midpoints")
            else:
                assert "midpoints" not in pl, (path, key, "stale midpoints")
            if "order" in attrs:
                assert pl.get("order") == attrs["order"], (path, key, "order")
            else:
                assert "order" not in pl, (path, key, "stale order")
        for key, pl in lines_by_key.items():
            if key not in expected:
                assert "midpoints" not in pl and "order" not in pl, (path, key, "stale routing")



def rebuild_mapbutton_mapping(mapping, js_id, r_reply_id, s_hub_id, r_tracks_id, pm_inlet_id):
    """Reduce p Mapping to the minimal SlotStore-owned target/display graph.

    SlotStore (js) owns target-id routing to live.observer/Range~, remote~ target
    binding, display text, Map-button colours, and unmap/id-0 clearing. The
    patcher keeps only the scaled-value/startup path, the selected-parameter
    capture, the observer, the hub/track receivers and the p Mapping ports.
    """
    keep = {
        "obj-1", "obj-2", "obj-4", "obj-9", "obj-10", "obj-12", "obj-18",
        "obj-20", "obj-39", "obj-57", "obj-58", "obj-61", "obj-62", "obj-63",
        "obj-65", "obj-121",
        js_id, r_reply_id, s_hub_id, r_tracks_id, pm_inlet_id,
    }
    present = {h["box"]["id"] for h in mapping.get("boxes", [])}
    assert keep <= present, sorted(keep - present)
    mapping["boxes"] = [h for h in mapping["boxes"] if h["box"]["id"] in keep]
    assert {h["box"]["id"] for h in mapping["boxes"]} == keep

    mapping["lines"] = [
        # Scaled value + device-load initial-value path into live.remote~.
        line("obj-2", 0, "obj-61", 0),
        line("obj-2", 0, "obj-62", 0),
        line("obj-61", 0, "obj-58", 0),
        line("obj-61", 1, "obj-63", 0),
        line("obj-62", 0, "obj-65", 0),
        line("obj-12", 0, "obj-58", 1),
        line("obj-12", 0, "obj-63", 1),
        line("obj-12", 0, "obj-65", 1),
        line("obj-63", 0, "obj-58", 1),
        line("obj-58", 0, "obj-121", 0),
        line("obj-65", 0, "obj-121", 0),
        # Target id: JS owns both live.observer and Range~ (port 0).
        line(js_id, 0, "obj-18", 1),
        line(js_id, 0, "obj-1", 0),
        line("obj-18", 0, js_id, 1),
        # Selected-parameter capture and Map toggle.
        line("obj-57", 0, js_id, 2),
        line("obj-20", 0, "obj-57", 0),
        line("obj-20", 0, js_id, 7),
        # Clear/unmap inlet goes straight to SlotStore.
        line("obj-10", 0, js_id, 3),
        # Slot index.
        line(pm_inlet_id, 0, js_id, 5),
        # Hub replies, hub commands and track-list broadcast.
        line(r_reply_id, 0, js_id, 4),
        line(r_tracks_id, 0, js_id, 6),
        line(js_id, 1, s_hub_id, 0),
        # Remote target id (including id 0 clear) to live.remote~.
        line(js_id, 5, "obj-121", 1),
        # Root outputs: colour (port 1), display (port 2), disarm (port 3).
        line(js_id, 7, "obj-39", 0),
        line(js_id, 4, "obj-9", 0),
        line(js_id, 6, "obj-4", 0),
    ]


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




DETAILS_CLEAR = [0.0, 0.0, 0.0, 0.0]
DETAILS_DARK = [0.09411764705882353, 0.09411764705882353, 0.09411764705882353, 1.0]
DETAILS_THEME_EXPR = "themecolor.live_lcd_bg"


def _fmt_num(v):
    return f"{float(v):.6f}".rstrip("0").rstrip(".")


MAP8_SUBPATCHER_FIXED_RECTS = {
    "inlet_details": [551.5463608503342, 29.896905541419983, 18.0, 18.0],
    "inlet_map": [641.2370774745941, 29.896905541419983, 18.0, 18.0],
    "outlet_width": [652.5772830247879, 321.6494665145874, 18.0, 18.0],
    "outlet_layout": [765.9793385267258, 970.1030384302139, 52.577316641807556, 52.577316641807556],
    "trig": [641.2370774745941, 82.47422218322754, 70.0, 20.0],
    "expr": [551.5463608503342, 119.58762216567993, 160.0, 20.0],
    "sel": [551.5463608503342, 154.63916659355164, 120.0, 20.0],
    "state_trigger_0": [72.0, 223.0, 70.0, 20.0],
    "state_trigger_1": [416.0, 223.0, 70.0, 20.0],
    "state_trigger_2": [774.0, 227.0, 70.0, 20.0],
    "state_trigger_3": [1121.0, 223.0, 70.0, 20.0],
    "width_exp": [47.1830992102623, 267.0, 75.0, 20.0],
    "width_col": [371.0, 267.0, 79.0, 20.0],
    "width_compact": [954.0, 271.0, 77.0, 20.0],
}

MAP8_SUBPATCHER_CHUNK_RECTS = {
    0: [
        [122.51552271842957, 355.67008316516876, 320.0, 120.0],
        [122.51552271842957, 495.8762608766556, 320.0, 98.0],
        [122.51552271842957, 619.5875941514969, 320.0, 120.0],
        [122.51552271842957, 762.8865551948547, 320.0, 53.0],
    ],
    1: [
        [466.84540033340454, 358.7628664970398, 320.0, 120.0],
        [466.84540033340454, 495.8762608766556, 320.0, 98.0],
        [466.84540033340454, 619.5875941514969, 320.0, 120.0],
        [462.72168922424316, 757.731916308403, 320.0, 53.0],
    ],
    2: [
        [824.577339053154, 358.7628664970398, 320.0, 120.0],
        [824.577339053154, 694.845321893692, 320.0, 109.0],
        [824.577339053154, 489.6906942129135, 320.0, 120.0],
        [824.577339053154, 623.7113052606583, 320.0, 42.0],
    ],
    3: [
        [1172.0, 420.61853313446045, 320.0, 120.0],
        [1172.0, 569.07213306427, 320.0, 109.0],
        [1172.0, 694.845321893692, 320.0, 120.0],
        [1172.0, 358.7628664970398, 320.0, 42.0],
    ],
}

MAP8_SUBPATCHER_LINE_ROUTING = {
    ("inlet_details", 0, "expr", 0): {"order": 0},
    ("state_trigger_0", 1, "chunk_0_0", 0): {
        "midpoints": [132.5, 246.0, 132.01552271842957, 246.0], "order": 3,
    },
    ("state_trigger_0", 1, "chunk_0_1", 0): {
        "midpoints": [132.5, 342.0, 108.0, 342.0, 108.0, 492.0, 132.01552271842957, 492.0], "order": 2,
    },
    ("state_trigger_0", 1, "chunk_0_2", 0): {
        "midpoints": [132.5, 342.0, 108.0, 342.0, 108.0, 606.0, 132.01552271842957, 606.0], "order": 1,
    },
    ("state_trigger_0", 1, "chunk_0_3", 0): {
        "midpoints": [132.5, 342.0, 108.0, 342.0, 108.0, 759.0, 132.01552271842957, 759.0], "order": 0,
    },
    ("state_trigger_1", 1, "chunk_1_0", 0): {
        "midpoints": [476.5, 246.0, 476.34540033340454, 246.0], "order": 2,
    },
    ("state_trigger_1", 1, "chunk_1_1", 0): {
        "midpoints": [476.5, 345.0, 453.0, 345.0, 453.0, 492.0, 476.34540033340454, 492.0], "order": 1,
    },
    ("state_trigger_1", 1, "chunk_1_2", 0): {
        "midpoints": [476.5, 345.0, 453.0, 345.0, 453.0, 606.0, 476.34540033340454, 606.0], "order": 0,
    },
    ("state_trigger_1", 1, "chunk_1_3", 0): {
        "midpoints": [476.5, 345.0, 453.0, 345.0, 453.0, 750.0, 472.22168922424316, 750.0], "order": 3,
    },
    ("state_trigger_2", 1, "chunk_2_0", 0): {
        "midpoints": [834.5, 249.0, 834.077339053154, 249.0], "order": 3,
    },
    ("state_trigger_2", 1, "chunk_2_1", 0): {
        "midpoints": [834.5, 345.0, 810.0, 345.0, 810.0, 681.0, 834.077339053154, 681.0], "order": 0,
    },
    ("state_trigger_2", 1, "chunk_2_2", 0): {
        "midpoints": [834.5, 345.0, 810.0, 345.0, 810.0, 486.0, 834.077339053154, 486.0], "order": 2,
    },
    ("state_trigger_2", 1, "chunk_2_3", 0): {
        "midpoints": [834.5, 345.0, 810.0, 345.0, 810.0, 618.0, 834.077339053154, 618.0], "order": 1,
    },
    ("state_trigger_3", 1, "chunk_3_0", 0): {
        "midpoints": [1181.5, 345.0, 1158.0, 345.0, 1158.0, 417.0, 1181.5, 417.0], "order": 2,
    },
    ("state_trigger_3", 1, "chunk_3_1", 0): {
        "midpoints": [1181.5, 345.0, 1158.0, 345.0, 1158.0, 555.0, 1181.5, 555.0], "order": 1,
    },
    ("state_trigger_3", 1, "chunk_3_2", 0): {
        "midpoints": [1181.5, 345.0, 1158.0, 345.0, 1158.0, 690.0, 1181.5, 690.0], "order": 0,
    },
    ("state_trigger_3", 1, "chunk_3_3", 0): {
        "midpoints": [1181.5, 246.0, 1181.5, 246.0], "order": 3,
    },
}

MAP8_SUBPATCHER_COLUMN_X = [
    122.51552271842957, 466.84540033340454,
    824.577339053154, 1172.0,
]


def collapse_ui_root_layout(origin_x):
    """Human-readable two-column root layout for the collapse controls."""
    return {
        "subpatcher": [origin_x, -111.0, 130.0, 20.0],
        "live_this": [origin_x, -61.0, 77.0, 20.0],
        "thispatcher": [origin_x + 111.0, -61.0, 90.0, 20.0],
        "pattr_details": [origin_x, -3.0, 309.0, 20.0],
        "route_details": [origin_x, 30.0, 90.0, 20.0],
        "details_toggle": [origin_x, 59.0, 44.0, 15.0],
        "set_details": [origin_x + 81.0, 101.0, 90.0, 20.0],
        "pattr_map": [origin_x + 339.0, -3.0, 341.0, 20.0],
        "route_map": [origin_x + 339.0, 23.0, 90.0, 20.0],
        "map_toggle": [origin_x + 339.0, 51.0, 44.0, 15.0],
        "set_map": [origin_x + 381.0, 85.0, 45.0, 20.0],
    }


def multimap_collapse_ui_root_layout():
    """User-adjusted MultiMap helper block layout in the main patcher."""
    return {
        "subpatcher": [934.0, -111.0, 130.0, 20.0],
        "live_this": [934.0, -71.0, 79.0, 20.0],
        "thispatcher": [1040.0, -71.0, 90.0, 20.0],
        "pattr_map": [934.0, -29.0, 341.0, 20.0],
        "route_map": [934.0, -3.0, 90.0, 20.0],
        "map_toggle": [934.0, 25.0, 44.0, 15.0],
        "set_map": [976.0, 59.0, 45.0, 20.0],
        "pattr_details": [1302.0, -29.0, 309.0, 20.0],
        "route_details": [1302.0, 4.0, 90.0, 20.0],
        "details_toggle": [1302.0, 33.0, 44.0, 15.0],
        "set_details": [1383.0, 75.0, 90.0, 20.0],
    }


def _collapse_message_height(text):
    # Approximate wrapped height for a 320px-wide Max message box, matching
    # the readable box sizes used in Map8Mod's saved subpatcher layout.
    lines = max(1, (len(text) + 53) // 54)
    return float(min(120, max(42, lines * 10 + 12)))


def add_details_collapse_ui(
    rp,
    alloc,
    allocated,
    *,
    live_this_id=None,
    panel_id,
    panel_expanded,
    panel_collapsed,
    device_width_expanded,
    device_width_collapsed,
    device_width_compact,
    details_toggle_presentation_rect,
    map_toggle_presentation_rect,
    details_toggle_compact_rect=None,
    map_toggle_compact_rect=None,
    compact_rects=None,
    panel_compact_expanded=None,
    panel_compact_collapsed=None,
    details_toggle_patching_rect=None,
    map_toggle_patching_rect=None,
    patching_rects=None,
    layout_mode="mirror",
    origin_x=1120.0,
    origin_y=-120.0,
):
    """Add invisible Hide/Show toggles, persistence, and layout switching.

    All layout commands are generated as compact comma-separated scripting
    messages inside a subpatcher, so the root patcher stays uncluttered.
    """
    row = 0
    root_created = {}

    def take(w, h=20.0):
        nonlocal row
        bid = alloc.take()
        allocated.append(bid)
        rect = [origin_x, origin_y + row * 26.0, w, h]
        row += 1
        return bid, rect

    toggle_color_attrs = (
        "activebgcolor", "activebgoncolor", "activetextcolor",
        "activetextoncolor", "bgcolor", "bgoncolor", "bordercolor",
        "focusbordercolor", "textcolor", "textoffcolor",
    )

    def make_toggle(rect, presentation_rect, parameter_name, scripting_name):
        attrs = {attr: {"expression": ""} for attr in toggle_color_attrs}
        attrs["valueof"] = {
            "parameter_enum": ["val1", "val2"],
            "parameter_longname": parameter_name,
            "parameter_mmax": 1,
            "parameter_modmode": 0,
            "parameter_shortname": parameter_name,
            "parameter_type": 2,
        }
        box = {
            "box": {
                "annotation": "Show or hide part of the device interface.",
                "id": rect[0],
                "maxclass": "live.text",
                "numinlets": 1,
                "numoutlets": 2,
                "outlettype": ["", ""],
                "parameter_enable": 1,
                "patching_rect": list(rect[1]),
                "presentation": 1,
                "presentation_rect": list(presentation_rect),
                "saved_attribute_attributes": attrs,
                "text": "Hide",
                "texton": "Show",
                "varname": scripting_name,
            }
        }
        for attr in toggle_color_attrs:
            box["box"][attr] = list(DETAILS_CLEAR)
        return box

    def take_toggle(presentation_rect, patching_override, parameter_name, scripting_name):
        nonlocal row
        bid = alloc.take()
        allocated.append(bid)
        rect = list(patching_override) if patching_override is not None else [
            origin_x, origin_y + row * 26.0, 44.0, 15.0,
        ]
        if patching_override is None:
            row += 1
        return bid, make_toggle(
            (bid, rect), presentation_rect, parameter_name, scripting_name,
        )

    details_toggle_id, details_toggle_box = take_toggle(
        details_toggle_presentation_rect,
        details_toggle_patching_rect,
        "Map Details",
        "mapmods_details_toggle",
    )
    root_created["details_toggle"] = details_toggle_box
    map_toggle_id, map_toggle_box = take_toggle(
        map_toggle_presentation_rect,
        map_toggle_patching_rect,
        "Map Panel",
        "mapmods_map_toggle",
    )
    root_created["map_toggle"] = map_toggle_box

    def take_pattr(varname):
        bid, rect = take(300.0)
        box = newobj(
            bid,
            f"pattr {varname} @invisible 1 @thru 0 @autorestore 0",
            rect,
            1,
            3,
            ["", "", ""],
        )
        box["box"]["restore"] = ["set", 0]
        box["box"]["saved_object_attributes"] = {"parameter_enable": 0}
        box["box"]["varname"] = varname
        return bid, box

    pattr_details_id, pattr_details_box = take_pattr("mapmods_collapsed")
    root_created["pattr_details"] = pattr_details_box
    pattr_map_id, pattr_map_box = take_pattr("mapmods_maps_collapsed")
    root_created["pattr_map"] = pattr_map_box

    route_details_id, route_details_rect = take(90.0)
    route_details_box = newobj(route_details_id, "route set", route_details_rect, 1, 2, ["", ""])
    root_created["route_details"] = route_details_box
    route_map_id, route_map_rect = take(90.0)
    route_map_box = newobj(route_map_id, "route set", route_map_rect, 1, 2, ["", ""])
    root_created["route_map"] = route_map_box

    set_details_id, set_details_rect = take(90.0)
    set_details_box = newmsg(set_details_id, "set $1", set_details_rect)
    root_created["set_details"] = set_details_box
    set_map_id, set_map_rect = take(90.0)
    set_map_box = newmsg(set_map_id, "set $1", set_map_rect)
    root_created["set_map"] = set_map_box

    if live_this_id is None:
        live_this_id, live_this_rect = take(80.0)
        live_this_box = newobj(
            live_this_id, "live.thisdevice", live_this_rect, 1, 3,
            ["bang", "int", "int"],
        )
        live_this_boxes = [live_this_box]
        root_created["live_this"] = live_this_box
    else:
        live_this_boxes = []

    thispatcher_id, thispatcher_rect = take(90.0)
    thispatcher_box = newobj(
        thispatcher_id, "thispatcher", thispatcher_rect, 1, 2, ["", ""],
    )
    root_created["thispatcher"] = thispatcher_box

    subpatcher_id, subpatcher_rect = take(130.0)
    subpatcher_box = newobj(
        subpatcher_id, "p mapmods_layout", subpatcher_rect, 2, 2, ["", ""],
    )
    subpatcher_box["box"]["saved_object_attributes"] = {
        "description": "", "digest": "", "globalpatchername": "",
        "style": "", "tags": "",
    }
    root_created["subpatcher"] = subpatcher_box

    # Every moved control needs a clean, unique Max scripting name so the
    # subpatcher can address it via thispatcher's script send/sendbox.
    panel_box = top_box(rp, panel_id)
    assert panel_box.get("maxclass") == "panel", panel_box.get("maxclass")
    panel_box["varname"] = "mapmods_panel"
    panel_name = "mapmods_panel"

    if details_toggle_compact_rect is None:
        details_toggle_compact_rect = details_toggle_presentation_rect
    if map_toggle_compact_rect is None:
        map_toggle_compact_rect = map_toggle_presentation_rect
    if panel_compact_expanded is None:
        panel_compact_expanded = panel_expanded
    if panel_compact_collapsed is None:
        panel_compact_collapsed = panel_collapsed

    def target_name(target_id, box):
        name = box.get("varname")
        assert isinstance(name, str) and name, (target_id, "missing varname")
        assert not any(ch in name for ch in " ,()[]{}\t\r\n"), (
            target_id, "unsafe scripting name", name,
        )
        return name

    moves = []
    for target_id, compact_rect in (compact_rects or {}).items():
        box = top_box(rp, target_id)
        maxclass = box.get("maxclass")
        assert maxclass in {
            "bpatcher", "live.numbox", "live.text", "live.dial", "panel",
        }, (target_id, maxclass)
        moves.append((
            target_id, maxclass, target_name(target_id, box),
            list(box["presentation_rect"]), list(compact_rect),
        ))
    moves.append((
        details_toggle_id, "live.text", "mapmods_details_toggle",
        list(details_toggle_presentation_rect),
        list(details_toggle_compact_rect),
    ))
    moves.append((
        map_toggle_id, "live.text", "mapmods_map_toggle",
        list(map_toggle_presentation_rect),
        list(map_toggle_compact_rect),
    ))
    target_names = [panel_name] + [m[2] for m in moves]
    assert len(target_names) == len(set(target_names)), (
        "duplicate scripting names", target_names,
    )
    target_owner_ids = {panel_id, details_toggle_id, map_toggle_id} | {
        m[0] for m in moves
    }
    for holder in rp["boxes"]:
        box = holder["box"]
        name = box.get("varname")
        if name in target_names and box.get("id") not in target_owner_ids:
            raise AssertionError(("scripting name already in use", box.get("id"), name))

    # Build the hidden layout subpatcher.
    template = None
    for holder in rp["boxes"]:
        box = holder["box"]
        if (
            "patcher" in box
            and box.get("maxclass") == "newobj"
            and str(box.get("text", "")).startswith("p ")
        ):
            template = box["patcher"]
            break
    assert template is not None, "no subpatcher template found"
    sub = copy.deepcopy(template)
    sub["rect"] = [59.0, 103.0, 840.0, 760.0]
    sub["boxes"] = []
    sub["lines"] = []
    sub["bgcolor"] = [0.094118, 0.094118, 0.094118, 1.0]
    subpatcher_box["box"]["patcher"] = sub

    inner_row = 0

    def inner_take(w, h=20.0):
        nonlocal inner_row
        bid = alloc.take()
        allocated.append(bid)
        rect = [40.0, 120.0 + inner_row * 26.0, w, h]
        inner_row += 1
        return bid, rect

    def take_at(rect):
        bid = alloc.take()
        allocated.append(bid)
        return bid, list(rect)

    def make_inlet(bid, rect):
        box = inlet_box(bid, rect)
        box["box"]["comment"] = ""
        box["box"]["style"] = ""
        return box

    def make_outlet(bid, rect):
        return {
            "box": {
                "comment": "",
                "id": bid,
                "maxclass": "outlet",
                "numinlets": 1,
                "numoutlets": 0,
                "patching_rect": list(rect),
                "style": "",
            }
        }

    inlet_details_id, inlet_details_rect = take_at([30.0, 30.0, 18.0, 18.0])
    inlet_map_id, inlet_map_rect = take_at([180.0, 30.0, 18.0, 18.0])
    inlet_details_box = make_inlet(inlet_details_id, inlet_details_rect)
    inlet_map_box = make_inlet(inlet_map_id, inlet_map_rect)

    outlet_width_id, outlet_width_rect = take_at([30.0, 900.0, 18.0, 18.0])
    outlet_layout_id, outlet_layout_rect = take_at([180.0, 900.0, 18.0, 18.0])
    outlet_width_box = make_outlet(outlet_width_id, outlet_width_rect)
    outlet_layout_box = make_outlet(outlet_layout_id, outlet_layout_rect)

    trig_id, trig_rect = inner_take(70.0)
    trig_box = newobj(trig_id, "t b i", trig_rect, 1, 2, ["bang", "int"])
    expr_id, expr_rect = inner_take(160.0)
    expr_box = newobj(expr_id, "expr $i1 + 2*$i2", expr_rect, 2, 1, ["int"])
    sel_id, sel_rect = inner_take(120.0)
    sel_box = newobj(
        sel_id, "sel 0 1 2 3", sel_rect, 5, 5,
        ["bang", "bang", "bang", "bang", ""],
    )
    inner_boxes = [inlet_details_box, inlet_map_box]
    inner_lines = [
        line(inlet_details_id, 0, expr_id, 0),
        line(inlet_map_id, 0, trig_id, 0),
        line(trig_id, 1, expr_id, 1),
        line(trig_id, 0, expr_id, 0),
        line(expr_id, 0, sel_id, 0),
    ]
    inner_boxes.extend([trig_box, expr_box, sel_box])

    layout_roles = {
        "inlet_details": inlet_details_box,
        "inlet_map": inlet_map_box,
        "outlet_width": outlet_width_box,
        "outlet_layout": outlet_layout_box,
        "trig": trig_box,
        "expr": expr_box,
        "sel": sel_box,
    }

    def rect_text(target_rect):
        x, y, w, h = target_rect
        return (
            f"presentation_rect {_fmt_num(x)} {_fmt_num(y)} "
            f"{_fmt_num(w)} {_fmt_num(h)}"
        )

    def command_for(maxclass, name, target_rect):
        verb = "script sendbox" if maxclass == "bpatcher" else "script send"
        return f"{verb} {name} {rect_text(target_rect)}"

    def chunk_commands(commands, max_chars=600):
        chunks = []
        current = []
        current_len = 0
        for cmd in commands:
            extra = len(cmd) + (2 if current else 0)
            if current and current_len + extra > max_chars:
                chunks.append(", ".join(current))
                current = []
                current_len = 0
                extra = len(cmd)
            current.append(cmd)
            current_len += extra
        if current:
            chunks.append(", ".join(current))
        return chunks

    panel_states = [
        list(panel_expanded),
        list(panel_collapsed),
        list(panel_compact_expanded),
        list(panel_compact_collapsed),
    ]
    state_trigger_ids = []
    state_trigger_boxes = []
    state_message_ids = []
    state_lines = []
    for state in range(4):
        tid, trect = inner_take(70.0)
        tbox = newobj(tid, "t b b", trect, 1, 2, ["bang", "bang"])
        state_trigger_ids.append(tid)
        state_trigger_boxes.append(tbox)
        layout_roles[f"state_trigger_{state}"] = tbox
        state_lines.append(line(sel_id, state, tid, 0))

    chunk_entries = []
    for state in range(4):
        commands = [command_for("panel", panel_name, panel_states[state])]
        for _target_id, maxclass, name, open_rect, compact_rect in moves:
            rect = open_rect if state in (0, 1) else compact_rect
            commands.append(command_for(maxclass, name, rect))
        state_entries = []
        for idx, text in enumerate(chunk_commands(commands)):
            msg_id, msg_rect = inner_take(320.0)
            msg_box = newmsg(msg_id, text, msg_rect)
            state_message_ids.append(msg_id)
            inner_boxes.append(msg_box)
            role = f"chunk_{state}_{idx}"
            layout_roles[role] = msg_box
            state_entries.append((role, msg_id, text))
            inner_lines.append(line(state_trigger_ids[state], 1, msg_id, 0))
            inner_lines.append(line(msg_id, 0, outlet_layout_id, 0))
        chunk_entries.append(state_entries)

    w_exp_id, w_exp_rect = inner_take(140.0)
    width_exp_box = newmsg(w_exp_id, f"setwidth {int(device_width_expanded)}", w_exp_rect)
    w_col_id, w_col_rect = inner_take(140.0)
    width_col_box = newmsg(w_col_id, f"setwidth {int(device_width_collapsed)}", w_col_rect)
    w_compact_id, w_compact_rect = inner_take(140.0)
    width_compact_box = newmsg(
        w_compact_id, f"setwidth {int(device_width_compact)}", w_compact_rect,
    )
    layout_roles["width_exp"] = width_exp_box
    layout_roles["width_col"] = width_col_box
    layout_roles["width_compact"] = width_compact_box
    inner_boxes.extend([
        width_exp_box, width_col_box, width_compact_box,
        outlet_width_box, outlet_layout_box,
    ] + state_trigger_boxes)
    inner_lines.extend([
        line(state_trigger_ids[0], 0, w_exp_id, 0),
        line(state_trigger_ids[1], 0, w_col_id, 0),
        line(state_trigger_ids[2], 0, w_compact_id, 0),
        line(state_trigger_ids[3], 0, w_compact_id, 0),
        line(w_exp_id, 0, outlet_width_id, 0),
        line(w_col_id, 0, outlet_width_id, 0),
        line(w_compact_id, 0, outlet_width_id, 0),
    ] + state_lines)

    # Apply the human-readable layout used in Map8Mod to both devices.
    for role, rect in MAP8_SUBPATCHER_FIXED_RECTS.items():
        layout_roles[role]["box"]["patching_rect"] = list(rect)
    if layout_mode == "map8":
        assert all(len(entries) == 4 for entries in chunk_entries), [
            len(entries) for entries in chunk_entries
        ]
        for state, entries in enumerate(chunk_entries):
            for idx, (role, _mid, _text) in enumerate(entries):
                layout_roles[role]["box"]["patching_rect"] = list(
                    MAP8_SUBPATCHER_CHUNK_RECTS[state][idx]
                )
    elif layout_mode == "mirror":
        for state, entries in enumerate(chunk_entries):
            x = MAP8_SUBPATCHER_COLUMN_X[state]
            y = 355.67008316516876
            for role, _mid, text in entries:
                height = _collapse_message_height(text)
                layout_roles[role]["box"]["patching_rect"] = [x, y, 320.0, height]
                y += height + 22.0
    else:
        raise ValueError(layout_mode)

    id_to_role = {
        box["box"]["id"]: role for role, box in layout_roles.items()
    }
    if layout_mode == "map8":
        line_routing = MAP8_SUBPATCHER_LINE_ROUTING
    else:
        line_routing = {
            ("inlet_details", 0, "expr", 0): {"order": 0},
        }
        for state, entries in enumerate(chunk_entries):
            trigger_role = f"state_trigger_{state}"
            trigger_rect = layout_roles[trigger_role]["box"]["patching_rect"]
            trigger_mid_x = trigger_rect[0] + 60.5
            for idx, (role, _mid, _text) in enumerate(entries):
                rect = layout_roles[role]["box"]["patching_rect"]
                center_x = rect[0] + 9.5
                lane_x = rect[0] - 14.0
                if idx == 0:
                    midpoints = [
                        trigger_mid_x, trigger_rect[1] + 23.0,
                        center_x, trigger_rect[1] + 23.0,
                    ]
                else:
                    end_y = rect[1] - 4.0
                    midpoints = [
                        trigger_mid_x, 345.0, lane_x, 345.0,
                        lane_x, end_y, center_x, end_y,
                    ]
                line_routing[(trigger_role, 1, role, 0)] = {
                    "midpoints": midpoints,
                    "order": len(entries) - 1 - idx,
                }
    for ln in inner_lines:
        pl = ln["patchline"]
        source, dest = pl["source"], pl["destination"]
        key = (
            id_to_role.get(source[0], source[0]), source[1],
            id_to_role.get(dest[0], dest[0]), dest[1],
        )
        attrs = line_routing.get(key)
        if attrs:
            if "midpoints" in attrs:
                pl["midpoints"] = list(attrs["midpoints"])
            if "order" in attrs:
                pl["order"] = attrs["order"]

    sub["boxes"].extend(inner_boxes)
    sub["lines"].extend(inner_lines)

    if patching_rects:
        for role, rect in patching_rects.items():
            if role in root_created:
                root_created[role]["box"]["patching_rect"] = list(rect)

    rp["boxes"].extend([
        details_toggle_box,
        map_toggle_box,
        pattr_details_box,
        pattr_map_box,
        route_details_box,
        route_map_box,
        set_details_box,
        set_map_box,
        thispatcher_box,
        subpatcher_box,
    ] + live_this_boxes)
    rp["lines"].extend([
        # Restore both persisted bits through their toggles.
        line(live_this_id, 0, pattr_details_id, 0),
        line(live_this_id, 0, pattr_map_id, 0),
        line(pattr_details_id, 0, route_details_id, 0),
        line(route_details_id, 0, details_toggle_id, 0),
        line(pattr_map_id, 0, route_map_id, 0),
        line(route_map_id, 0, map_toggle_id, 0),
        # Store both toggle states.
        line(details_toggle_id, 0, set_details_id, 0),
        line(set_details_id, 0, pattr_details_id, 0),
        line(map_toggle_id, 0, set_map_id, 0),
        line(set_map_id, 0, pattr_map_id, 0),
        # Feed toggle values into the layout subpatcher.
        line(details_toggle_id, 0, subpatcher_id, 0),
        line(map_toggle_id, 0, subpatcher_id, 1),
        # Subpatcher outputs: width -> live.thisdevice, layout -> thispatcher.
        line(subpatcher_id, 0, live_this_id, 0),
        line(subpatcher_id, 1, thispatcher_id, 0),
    ])
    rp.setdefault("parameters", {})[details_toggle_id] = [
        "Map Details", "Map Details", 0,
    ]
    rp["parameters"][map_toggle_id] = [
        "Map Panel", "Map Panel", 0,
    ]
    return {
        "toggle": details_toggle_id,
        "details_toggle": details_toggle_id,
        "map_toggle": map_toggle_id,
        "pattr_details": pattr_details_id,
        "pattr_map": pattr_map_id,
        "width_expanded": w_exp_id,
        "width_collapsed": w_col_id,
        "width_compact": w_compact_id,
        "live_this": live_this_id,
        "thispatcher": thispatcher_id,
        "subpatcher": subpatcher_id,
        "state_message_ids": state_message_ids,
    }

RANGE_PATCHER_COMMENTS = {"obj-2", "obj-12", "obj-38", "obj-39"}
RANGE_PATCHER_RECTS = {
    "obj-2": [21.0, 13.0, 69.0, 18.0],
    "obj-3": [168.0, 472.0, 56.0, 20.0],
    "obj-6": [152.0, 32.0, 18.0, 18.0],
    "obj-8": [112.0, 32.0, 18.0, 18.0],
    "obj-9": [147.5, 158.0, 36.0, 20.0],
    "obj-10": [187.5, 158.0, 36.0, 20.0],
    "obj-11": [52.0, 392.0, 50.0, 20.0],
    "obj-12": [180.0, 13.0, 54.0, 18.0],
    "obj-13": [116.0, 543.0, 32.5, 20.0],
    "obj-19": [116.0, 624.0, 48.0, 48.0],
    "obj-22": [48.0, 32.0, 18.0, 18.0],
    "obj-27": [64.0, 208.0, 50.0, 20.0],
    "obj-31": [192.0, 59.0, 67.0, 20.0],
    "obj-38": [108.0, 13.0, 28.0, 18.0],
    "obj-39": [148.0, 13.0, 30.0, 18.0],
    "obj-49": [168.0, 289.0, 159.0, 20.0],
    "obj-50": [168.0, 324.0, 169.0, 20.0],
    "obj-51": [192.0, 32.0, 18.0, 18.0],
    "obj-52": [187.5, 134.0, 39.0, 20.0],
    "obj-53": [147.5, 134.0, 39.0, 20.0],
    "obj-55": [168.0, 192.0, 59.0, 20.0],
    "obj-56": [168.0, 400.0, 39.0, 20.0],
    "obj-57": [168.0, 361.0, 86.5, 20.0],
    "obj-58": [264.0, 400.0, 39.0, 20.0],
    "obj-59": [308.0, 243.0, 39.0, 20.0],
    "obj-60": [261.0, 243.0, 39.0, 20.0],
    "obj-61": [264.0, 361.0, 86.5, 20.0],
    "obj-65": [240.0, 530.0, 50.0, 20.0],
    "obj-66": [240.0, 502.0, 32.5, 20.0],
    "obj-67": [168.0, 435.0, 115.0, 20.0],
    "obj-68": [240.0, 472.0, 32.5, 20.0],
    "obj-69": [116.0, 575.0, 32.5, 20.0],
    "obj-129": [240.0, 88.0, 59.0, 20.0],
    "obj-130": [240.0, 136.0, 59.0, 20.0],
    "obj-132": [240.0, 112.0, 89.0, 20.0],
    "obj-133": [240.0, 160.0, 99.0, 20.0],
}


def cleanup_range_patcher(rangep):
    """Remove unused legacy Range~ outputs, comments and monitoring helpers.

    Only the scaled-signal outlet (obj-19) and the added range-ready pulse are
    consumed by MapButton. Drop the stock raw-signal/scope/target-min/target-max
    outputs, scope-only arithmetic and non-essential comments, then apply the
    tidy Range~ patch layout.
    """
    present = {h["box"]["id"] for h in rangep["boxes"]}
    required = {
        "obj-1", "obj-5", "obj-15", "obj-16", "obj-24",
        "obj-40", "obj-41", "obj-42",
    }
    assert required <= present, sorted(required - present)
    comments_to_remove = {
        h["box"]["id"] for h in rangep["boxes"]
        if h["box"].get("maxclass") == "comment"
        and h["box"]["id"] not in RANGE_PATCHER_COMMENTS
    }
    remove_patcher_boxes(rangep, required | comments_to_remove)
    for holder in rangep["boxes"]:
        bid = holder["box"]["id"]
        assert bid in RANGE_PATCHER_RECTS, bid
        holder["box"]["patching_rect"] = list(RANGE_PATCHER_RECTS[bid])
    remaining_outlets = sorted(
        (h["box"]["patching_rect"][0], h["box"]["id"])
        for h in rangep["boxes"] if h["box"].get("maxclass") == "outlet"
    )
    assert [bid for _, bid in remaining_outlets] == ["obj-19"], remaining_outlets


def add_range_ready_pulse(rangep, alloc, allocated):
    """Emit a range-ready pulse whenever a target min/max reply arrives.

    Range~ scales the one-shot source value using target min/max data that Live
    returns asynchronously. Route each min/max reply through t b f so the
    scaling flonum updates first, then its bang outlet pulses a new rightmost
    outlet. The root uses that pulse to bang the real source control so its
    current value is re-emitted through the normal path after range data
    arrives. No timers are used.
    """
    lines = rangep["lines"]

    def remove_line(src, dst):
        matches = [
            i for i, holder in enumerate(lines)
            if holder["patchline"]["source"] == [src[0], src[1]]
            and holder["patchline"]["destination"] == [dst[0], dst[1]]
        ]
        assert len(matches) == 1, (src, dst, len(matches))
        lines.pop(matches[0])

    def add_line(src, src_out, dst, dst_in):
        lines.append(line(src, src_out, dst, dst_in))

    remove_line(("obj-133", 0), ("obj-60", 0))
    remove_line(("obj-133", 1), ("obj-59", 0))

    outlets = [h["box"] for h in rangep["boxes"] if h["box"].get("maxclass") == "outlet"]
    assert outlets
    outlet_x = max(float(b["patching_rect"][0]) for b in outlets)
    ready_outlet_index = len(outlets)
    ready_outlet_id = alloc.take()
    allocated.append(ready_outlet_id)
    rangep["boxes"].append(
        outlet_box(ready_outlet_id, [379.0, 622.5, 51.0, 51.0])
    )

    def take(text, rect, nin, nout, otype):
        bid = alloc.take()
        allocated.append(bid)
        box = newobj(bid, text, list(rect), nin, nout, otype)
        rangep["boxes"].append(box)
        return bid, box

    min_order_id, _ = take("t b f", [240.0, 192.0, 40.0, 20.0], 1, 2, ["bang", "float"])
    max_order_id, _ = take("t b f", [287.0, 192.0, 40.0, 20.0], 1, 2, ["bang", "float"])

    # Min/max reply: t b f updates the scaling flonum first (float outlet),
    # then its bang outlet pulses the root source control to re-emit its
    # current value with the updated scaling.
    add_line("obj-133", 0, min_order_id, 0)
    add_line(min_order_id, 1, "obj-60", 0)
    add_line(min_order_id, 0, ready_outlet_id, 0)
    add_line("obj-133", 1, max_order_id, 0)
    add_line(max_order_id, 1, "obj-59", 0)
    add_line(max_order_id, 0, ready_outlet_id, 0)

    return {
        "min_order": min_order_id,
        "max_order": max_order_id,
        "ready_outlet": ready_outlet_id,
        "ready_outlet_index": ready_outlet_index,
    }
