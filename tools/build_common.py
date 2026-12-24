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


def add_details_collapse_ui(
    rp,
    alloc,
    allocated,
    *,
    live_this_id,
    panel_id,
    panel_expanded,
    panel_collapsed,
    device_width_expanded,
    device_width_collapsed,
    toggle_presentation_rect,
    toggle_patching_rect=None,
    origin_x=1120.0,
    origin_y=-120.0,
):
    """Add the Show/Hide details toggle, persistence, and resize messages."""
    row = 0

    def take(w, h=20.0):
        nonlocal row
        bid = alloc.take()
        allocated.append(bid)
        rect = [origin_x, origin_y + row * 26.0, w, h]
        row += 1
        return bid, rect

    toggle_id, toggle_rect = take(44.0, 15.0)
    if toggle_patching_rect is not None:
        toggle_rect = list(toggle_patching_rect)
    toggle_color_attrs = (
        "activebgcolor", "activebgoncolor", "activetextcolor",
        "activetextoncolor", "bgcolor", "bgoncolor", "bordercolor",
        "focusbordercolor", "textcolor", "textoffcolor",
    )
    toggle_attrs = {
        attr: {"expression": DETAILS_THEME_EXPR} for attr in toggle_color_attrs
    }
    toggle_attrs["valueof"] = {
        "parameter_enum": ["val1", "val2"],
        "parameter_longname": "Map Details",
        "parameter_mmax": 1,
        "parameter_modmode": 0,
        "parameter_shortname": "Map Details",
        "parameter_type": 2,
    }
    toggle_box = {
        "box": {
            "annotation": "Show or hide the mapping range and curve controls.",
            "id": toggle_id,
            "maxclass": "live.text",
            "numinlets": 1,
            "numoutlets": 2,
            "outlettype": ["", ""],
            "parameter_enable": 1,
            "patching_rect": toggle_rect,
            "presentation": 1,
            "presentation_rect": list(toggle_presentation_rect),
            "saved_attribute_attributes": toggle_attrs,
            "text": "Hide",
            "texton": "Show",
            "varname": "Map Details",
        }
    }
    for attr in toggle_color_attrs:
        toggle_box["box"][attr] = list(DETAILS_DARK)

    pattr_id, pattr_rect = take(280.0)
    pattr_box = newobj(
        pattr_id,
        "pattr mapmods_collapsed @invisible 1 @thru 0 @autorestore 0",
        pattr_rect,
        1,
        3,
        ["", "", ""],
    )
    pattr_box["box"]["restore"] = ["set", 0]
    pattr_box["box"]["saved_object_attributes"] = {"parameter_enable": 0}
    pattr_box["box"]["varname"] = "mapmods_collapsed"

    route_id, route_rect = take(90.0)
    route_box = newobj(route_id, "route set", route_rect, 1, 2, ["", ""])

    sel_id, sel_rect = take(90.0)
    sel_box = newobj(sel_id, "sel 0 1", sel_rect, 3, 3, ["bang", "bang", ""])

    set_id, set_rect = take(90.0)
    set_box = newmsg(set_id, "set $1", set_rect)

    send_id, send_rect = take(180.0)
    send_box = newobj(send_id, "s ---mapmods_details", send_rect, 1, 0, [])

    def panel_msg(bid, rect, panel_rect):
        x, y, w, h = panel_rect
        return newmsg(
            bid,
            f"presentation_rect {_fmt_num(x)} {_fmt_num(y)} {_fmt_num(w)} {_fmt_num(h)}",
            rect,
        )

    p_exp_id, p_exp_rect = take(300.0)
    panel_exp_box = panel_msg(p_exp_id, p_exp_rect, panel_expanded)
    p_col_id, p_col_rect = take(300.0)
    panel_col_box = panel_msg(p_col_id, p_col_rect, panel_collapsed)

    w_exp_id, w_exp_rect = take(140.0)
    width_exp_box = newmsg(w_exp_id, f"setwidth {int(device_width_expanded)}", w_exp_rect)
    w_col_id, w_col_rect = take(140.0)
    width_col_box = newmsg(w_col_id, f"setwidth {int(device_width_collapsed)}", w_col_rect)

    rp["boxes"].extend([
        toggle_box,
        pattr_box,
        route_box,
        sel_box,
        set_box,
        send_box,
        panel_exp_box,
        panel_col_box,
        width_exp_box,
        width_col_box,
    ])
    rp["lines"].extend([
        line(live_this_id, 0, pattr_id, 0),
        line(pattr_id, 0, route_id, 0),
        line(route_id, 0, toggle_id, 0),
        line(route_id, 0, sel_id, 0),
        line(toggle_id, 0, sel_id, 0),
        line(toggle_id, 0, set_id, 0),
        line(set_id, 0, pattr_id, 0),
        line(sel_id, 0, p_exp_id, 0),
        line(p_exp_id, 0, panel_id, 0),
        line(sel_id, 0, w_exp_id, 0),
        line(w_exp_id, 0, live_this_id, 0),
        line(sel_id, 1, p_col_id, 0),
        line(p_col_id, 0, panel_id, 0),
        line(sel_id, 1, w_col_id, 0),
        line(w_col_id, 0, live_this_id, 0),
        line(sel_id, 0, send_id, 0),
        line(sel_id, 1, send_id, 0),
    ])
    return {
        "toggle": toggle_id,
        "pattr": pattr_id,
        "route": route_id,
        "sel": sel_id,
        "set": set_id,
        "send": send_id,
        "panel_expanded": p_exp_id,
        "panel_collapsed": p_col_id,
        "width_expanded": w_exp_id,
        "width_collapsed": w_col_id,
    }


def add_mapbutton_details_filter(
    mp,
    alloc,
    allocated,
    *,
    numbox_ids=("obj-20", "obj-26"),
    origin_x=1120.0,
    origin_y=-120.0,
):
    """Receive the details show/hide state inside each MapButton subpatcher."""
    row = 0

    def take(text, w, h=20.0, msg=False):
        nonlocal row
        bid = alloc.take()
        allocated.append(bid)
        rect = [origin_x, origin_y + row * 26.0, w, h]
        row += 1
        if msg:
            return bid, newmsg(bid, text, rect)
        return bid, newobj(bid, text, rect)

    recv_id, recv_box = take("r ---mapmods_details", 180.0)
    sel_id, sel_box = take("sel 0 1", 80.0)
    sel_box["box"]["numinlets"] = 3
    sel_box["box"]["numoutlets"] = 3
    sel_box["box"]["outlettype"] = ["bang", "bang", ""]

    hide0_id, hide0_box = take("hidden 0", 90.0, msg=True)
    ign0_id, ign0_box = take("ignoreclick 0", 110.0, msg=True)
    hide1_id, hide1_box = take("hidden 1", 90.0, msg=True)
    ign1_id, ign1_box = take("ignoreclick 1", 110.0, msg=True)

    mp["boxes"].extend([
        recv_box, sel_box,
        hide0_box, ign0_box, hide1_box, ign1_box,
    ])
    mp["lines"].append(line(recv_id, 0, sel_id, 0))
    for out, hide_id, ign_id in ((0, hide0_id, ign0_id), (1, hide1_id, ign1_id)):
        mp["lines"].append(line(sel_id, out, hide_id, 0))
        mp["lines"].append(line(sel_id, out, ign_id, 0))
        for nid in numbox_ids:
            mp["lines"].append(line(hide_id, 0, nid, 0))
            mp["lines"].append(line(ign_id, 0, nid, 0))
    return {
        "receive": recv_id,
        "sel": sel_id,
        "hide0": hide0_id,
        "ignore0": ign0_id,
        "hide1": hide1_id,
        "ignore1": ign1_id,
    }
