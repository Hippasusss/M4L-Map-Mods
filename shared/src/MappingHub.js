autowatch = 1;
inlets = 1;
outlets = 2;

// Root-side persistent mapping registry for M4L Map Mods.
// Receives "set"/"clear"/"query"/"arm" commands from the eight MapButton
// slots, stores one JSON table in the parameter-enabled [pattr mapmods_maps],
// and broadcasts per-slot records back through "s ---mapmods_hub_reply".

var PREFIX = "MAPMODS1:";
var slots = {};
var enabled = false;
var stateLoaded = false;
var stateKey = "";
var lastBroadcastKey = null;

function list() {
    // Messages arriving as lists (for example through [prepend]/[deferlow])
    // are dispatched here rather than to a selector-named function.
    anything.apply(this, arrayfromargs(arguments));
}

function updateStateKey() {
    try {
        stateKey = PREFIX + encodeURIComponent(JSON.stringify(slots));
    } catch (e) {
        stateKey = "";
    }
    stateLoaded = true;
}

function flushState() {
    if (!stateLoaded) return;
    if (lastBroadcastKey === stateKey) return;
    broadcastAll();
    lastBroadcastKey = stateKey;
}

// The root patcher bangs the hub from live.thisdevice -> delay 250.
// Before that point the Live API may not be initialized yet, so restored
// registry state must be cached without announcing it to SlotStore. Once
// enabled, replay the latest state once; then ask pattr for its state as a
// fallback if the early restore did not output (duplicates are suppressed).
function enableHub() {
    enabled = true;
    flushState();
    outlet(0, "bang");
}

function bang() { enableHub(); }
function mapenable() { enableHub(); }

function mapquery(slot) {
    if (!enabled) return;
    sendSlot(String(slot));
}
function mapset(slot, enc) { setSlot(String(slot), String(enc)); }
function mapclear(slot) { clearSlot(String(slot)); }
function maparm(slot) { broadcastArm(String(slot)); }

function anything() {
    var a = arrayfromargs(arguments);
    var cmd = "";
    try { cmd = String(messagename); } catch (e) { cmd = ""; }
    // In Max JS the selector of an unknown message is exposed as
    // "messagename" and is NOT part of the arguments. For list-form input,
    // the first atom is the command instead.
    if (cmd === "" || cmd === "list") {
        if (!a.length) return;
        cmd = String(a[0]);
        a = a.slice(1);
    }
    if (cmd === "map_state") {
        if (a.length >= 1) loadState(a[0]);
    } else if (cmd === "mapset" && a.length >= 2) {
        setSlot(String(a[0]), String(a[1]));
    } else if (cmd === "mapclear" && a.length >= 1) {
        clearSlot(String(a[0]));
    } else if (cmd === "mapquery" && a.length >= 1) {
        mapquery(String(a[0]));
    } else if (cmd === "maparm" && a.length >= 1) {
        broadcastArm(String(a[0]));
    } else if (cmd === "queryall") {
        broadcastAll();
    }
}

function loadState(raw) {
    if (raw === undefined || raw === null) return;
    var s = String(raw);
    if (s.indexOf(PREFIX) !== 0) return;
    try {
        var data = JSON.parse(decodeURIComponent(s.substring(PREFIX.length)));
        if (data && typeof data === "object") {
            slots = data;
            stateLoaded = true;
            stateKey = s;
            if (enabled) flushState();
        }
    } catch (e) {
        post("MapMod hub: could not parse stored mapping state: " + e + "\n");
    }
}

function encodeSlot(slot) {
    var rec = slots[slot];
    if (!rec) return "-";
    try {
        return encodeURIComponent(JSON.stringify(rec));
    } catch (e) {
        return "-";
    }
}

function sendSlot(slot) {
    outlet(1, "state", String(slot), encodeSlot(String(slot)));
}

function broadcastAll() {
    for (var i = 1; i <= 8; i++) sendSlot(String(i));
}

function broadcastArm(slot) {
    outlet(1, "slotarm", String(slot));
}

function save() {
    var encoded;
    try {
        encoded = PREFIX + encodeURIComponent(JSON.stringify(slots));
    } catch (e) {
        post("MapMod hub: could not serialize mapping state: " + e + "\n");
        return;
    }
    outlet(0, encoded);
}

function setSlot(slot, enc) {
    try {
        var rec = JSON.parse(decodeURIComponent(enc));
        if (!rec || typeof rec !== "object") return;
        slots[slot] = rec;
        updateStateKey();
        // Local edits are already reflected in SlotStore; suppress the
        // pattr change echo so it does not trigger an all-slot restore burst.
        if (enabled) lastBroadcastKey = stateKey;
        save();
    } catch (e) {
        post("MapMod hub: bad slot record for slot " + slot + ": " + e + "\n");
    }
}

function clearSlot(slot) {
    if (slots[slot]) {
        delete slots[slot];
        updateStateKey();
        if (enabled) lastBroadcastKey = stateKey;
        save();
    }
}
