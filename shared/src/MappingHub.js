autowatch = 1;
inlets = 1;
outlets = 2;

// Root-side persistent mapping registry for M4L Map Mods.
// Receives "set"/"clear"/"query"/"arm" commands from the eight MapButton
// slots, stores one JSON table in the parameter-enabled [pattr mapmods_maps],
// and broadcasts per-slot records back through "s ---mapmods_hub_reply".

var PREFIX = "MAPMODS1:";
var ACCEPTED_PREFIXES = ["MAPMODS1:", "MMMOD1:", "M8MOD1:"];
var slots = {};
var enabled = false;
var stateLoaded = false;
var stateKey = "";
var lastBroadcastKey = null;
var currentStateLoaded = false;
var legacyStateActive = false;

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
    currentStateLoaded = true;
    legacyStateActive = false;
}

function stateHasEntries(data) {
    if (!data || typeof data !== "object") return false;
    for (var key in data) {
        if (Object.prototype.hasOwnProperty.call(data, key)) return true;
    }
    return false;
}

function parseState(raw) {
    if (raw === undefined || raw === null) return null;
    var s = String(raw);
    var body = null;
    for (var i = 0; i < ACCEPTED_PREFIXES.length; i++) {
        var prefix = ACCEPTED_PREFIXES[i];
        if (s.indexOf(prefix) === 0) {
            body = s.substring(prefix.length);
            break;
        }
    }
    if (body === null) return null;
    try {
        var data = JSON.parse(decodeURIComponent(body));
        if (data && typeof data === "object") return data;
    } catch (e) {
        post("MapMod hub: could not parse stored mapping state: " + e + "\n");
    }
    return null;
}

function canonicalStateKey() {
    try {
        return PREFIX + encodeURIComponent(JSON.stringify(slots));
    } catch (e) {
        return "";
    }
}

function commitState(data, source) {
    var nonEmpty = stateHasEntries(data);
    if (source === "current") {
        if (!nonEmpty && legacyStateActive && !currentStateLoaded) {
            // The new-format pattr starts with its empty default while a
            // legacy mmmod_maps/m8mod_maps parameter still holds the registry.
            return;
        }
        if (nonEmpty) {
            currentStateLoaded = true;
            legacyStateActive = false;
        } else if (!legacyStateActive) {
            currentStateLoaded = false;
        }
    } else {
        if (currentStateLoaded) return;
        if (!nonEmpty) {
            if (stateLoaded) return;
        } else {
            legacyStateActive = true;
        }
    }
    slots = data;
    stateLoaded = true;
    stateKey = canonicalStateKey();
    if (enabled) flushState();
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
    if (!stateLoaded) {
        // No usable registry arrived during patch load. Broadcast an empty
        // registry so SlotStores can recover legacy mappings from persisted
        // observer targets instead of waiting forever for a state message.
        slots = {};
        stateLoaded = true;
        stateKey = canonicalStateKey();
    }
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
    } else if (cmd === "map_legacy_state") {
        if (a.length >= 1) loadLegacyState(a[0]);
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
    var data = parseState(raw);
    if (data) commitState(data, "current");
}

function loadLegacyState(raw) {
    var data = parseState(raw);
    if (data) commitState(data, "legacy");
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
