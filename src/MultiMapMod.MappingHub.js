autowatch = 1;
inlets = 1;
outlets = 2;

// Root-side persistent mapping registry for MultiMapMod.
// Receives "set"/"clear"/"query" commands from the eight MapButton slots,
// stores one JSON table in the parameter-enabled [pattr mmmod_maps], and
// broadcasts per-slot records back through "s mmmod_hub_reply".

var PREFIX = "MMMOD1:";
var slots = {};

function list() {
    // Messages arriving as lists (for example through [prepend]/[deferlow])
    // are dispatched here rather than to a selector-named function.
    anything.apply(this, arrayfromargs(arguments));
}

// Explicit handlers avoid any special meaning of generic "set"/"clear"
// selectors inside the JS engine.
function mmmodquery(slot) { sendSlot(String(slot)); }
function mmmodset(slot, enc) { setSlot(String(slot), String(enc)); }
function mmmodclear(slot) { clearSlot(String(slot)); }

function anything() {
    var a = arrayfromargs(arguments);
    var cmd = "";
    try { cmd = String(messagename); } catch (e) { cmd = ""; }
    // In Max JS the selector of an unknown message is exposed as "messagename"
    // and is NOT part of the arguments. For list-form input, the first atom is
    // the command instead.
    if (cmd === "" || cmd === "list") {
        if (!a.length) return;
        cmd = String(a[0]);
        a = a.slice(1);
    }
    if (cmd === "mmmod_state") {
        if (a.length >= 1) loadState(a[0]);
    } else if ((cmd === "mmmodset" || cmd === "set") && a.length >= 2) {
        setSlot(String(a[0]), String(a[1]));
    } else if ((cmd === "mmmodclear" || cmd === "clear") && a.length >= 1) {
        clearSlot(String(a[0]));
    } else if ((cmd === "mmmodquery" || cmd === "query") && a.length >= 1) {
        sendSlot(String(a[0]));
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
            var count = 0;
            for (var k in slots) if (slots.hasOwnProperty(k)) count++;
            post("MMOD hub loaded " + count + " mappings (len=" + s.length + ")\n");
            broadcastAll();
        }
    } catch (e) {
        post("MultiMapMod hub: could not parse stored mapping state: " + e + "\n");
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

function save() {
    var encoded;
    try {
        encoded = PREFIX + encodeURIComponent(JSON.stringify(slots));
    } catch (e) {
        post("MultiMapMod hub: could not serialize mapping state: " + e + "\n");
        return;
    }
    post("MMOD hub save len=" + encoded.length + "\n");
    outlet(0, encoded);
}

function setSlot(slot, enc) {
    try {
        var rec = JSON.parse(decodeURIComponent(enc));
        if (!rec || typeof rec !== "object") return;
        slots[slot] = rec;
        post("MMOD hub set slot=" + slot + " id=" + rec.id + "\n");
        save();
    } catch (e) {
        post("MultiMapMod hub: bad slot record for slot " + slot + ": " + e + "\n");
    }
}

function clearSlot(slot) {
    if (slots[slot]) {
        delete slots[slot];
        post("MMOD hub clear slot=" + slot + "\n");
        save();
    }
}
