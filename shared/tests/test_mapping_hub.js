// JSC tests for M4L Map Mods.MappingHub.js persistence and slot broadcasts.
// Run from repo root:
//   /System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc shared/tests/test_mapping_hub.js

var autowatch;
var outbox = [];
function post() {}
function outlet() {
    outbox.push(Array.prototype.slice.call(arguments));
}
function arrayfromargs(a) {
    return Array.prototype.slice.call(a);
}

load("shared/src/MappingHub.js");

var passed = 0;
var failed = 0;
function check(name, actual, expected) {
    if (actual === expected) {
        passed++;
        print("PASS " + name);
    } else {
        failed++;
        print("FAIL " + name + ": got " + JSON.stringify(actual) +
            ", expected " + JSON.stringify(expected));
    }
}

var rec = {
    id: 400, path: "live_set tracks 1 devices 0 parameters 0", name: "Dry/Wet",
    trackId: 100, trackName: "Audio", rel: "devices 0 parameters 0",
    devRel: "devices 0", deviceId: 300, deviceName: "Reverb", paramIndex: 0
};

outbox = [];
mapset("1", encodeURIComponent(JSON.stringify(rec)));
check("set saves state", outbox.some(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MAPMODS1:") === 0;
}), true);
var saved = outbox.filter(function (m) { return m[0] === 0; }).pop()[1];
var decoded = JSON.parse(decodeURIComponent(saved.substring(saved.indexOf(":") + 1)));
check("saved payload round-trip", decoded["1"].id, 400);
check("saved track name", decoded["1"].trackName, "Audio");

outbox = [];
mapquery("1");
check("query is suppressed before hub enable", outbox.length, 0);

outbox = [];
mapenable();
check("enable requests pattr replay", outbox.some(function (m) {
    return m[0] === 0 && m[1] === "bang";
}), true);

outbox = [];
mapquery("1");
check("query returns record", outbox[0][0] === 1 && outbox[0][1] === "state" && outbox[0][2] === "1" &&
    outbox[0][3] !== "-", true);

outbox = [];
mapclear("1");
check("clear saves state", outbox.some(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MAPMODS1:") === 0;
}), true);
outbox = [];
mapquery("1");
check("clear detaches slot", outbox.some(function (m) {
    return m[0] === 1 && m[1] === "state" && m[2] === "1" && m[3] === "-";
}), true);

// Restore persisted state via the root pattr prepend path.
slots = {};
outbox = [];
loadState("MAPMODS1:" + encodeURIComponent(JSON.stringify({ "4": rec })));
check("load broadcasts all 8 slots", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);
check("load restores slot 4", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "4";
})[0][3] !== "-", true);

// Map-button arming: hub broadcasts the armed slot to every MapButton.
outbox = [];
maparm("2");
check("arm request broadcasts slotarm", outbox.length === 1 &&
    outbox[0][0] === 1 && outbox[0][1] === "slotarm" && outbox[0][2] === "2", true);

// Startup gate: a parameter-enabled pattr emits saved state during patcher
// load, before live.thisdevice and before the Live API is initialized. The
// hub must cache that state, suppress queries, and replay it only after the
// root's delay 250 bang enables the hub.
slots = {};
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
var startupRaw = "MAPMODS1:" + encodeURIComponent(JSON.stringify({ "4": rec }));
outbox = [];
loadState(startupRaw);
check("early load caches state without broadcasting", outbox.length, 0);
outbox = [];
mapquery("4");
check("early mapquery emits nothing", outbox.length, 0);
outbox = [];
mapenable();
check("enable broadcasts all eight slots once", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);
check("enable restores cached slot 4", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "4";
})[0][3] !== "-", true);
check("enable asks pattr for a fallback replay", outbox.some(function (m) {
    return m[0] === 0 && m[1] === "bang";
}), true);

// The pattr replay caused by the fallback bang is identical state and must
// not cause a second SlotStore restore burst.
outbox = [];
loadState(startupRaw);
check("duplicate pattr replay does not rebroadcast", outbox.length, 0);

// A genuinely late Live parameter restore after enable still broadcasts.
outbox = [];
loadState("MAPMODS1:" + encodeURIComponent(JSON.stringify({ "5": rec })));
check("late state change after enable broadcasts", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);
check("late state change updates slot 5", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "5";
})[0][3] !== "-", true);

// With pattr @thru 1, a local save is echoed back through the prepend path.
// The hub already updated local state, so that echo must not trigger a
// redundant all-slot restore burst.
outbox = [];
mapset("6", encodeURIComponent(JSON.stringify(rec)));
var echo = outbox.filter(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MAPMODS1:") === 0;
}).pop()[1];
check("local edit saves full state", String(echo).indexOf("%226%22") >= 0, true);
outbox = [];
loadState(echo);
check("local pattr echo does not rebroadcast", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 0);
outbox = [];
mapquery("6");
check("local edit still visible to query", outbox[0][3] !== "-", true);

// The root delay sends a raw bang into the hub. It enables the hub and asks
// pattr to replay; state arriving from that replay is then broadcast.
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
slots = {};
outbox = [];
bang();
check("bang enables hub and broadcasts empty slots without state", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state" && m[3] === "-";
}).length, 8);
check("bang requests pattr replay", outbox.some(function (m) {
    return m[0] === 0 && m[1] === "bang";
}), true);
outbox = [];
loadState(startupRaw);
check("pattr replay after bang broadcasts state", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);

// Disabled state can still be saved by local edits; enable replays it.
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
slots = {};
outbox = [];
mapset("2", encodeURIComponent(JSON.stringify(rec)));
outbox = [];
mapenable();
check("enable broadcasts local state saved before enable", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state" && m[2] === "2" && m[3] !== "-";
}).length, 1);

// Legacy pre-v1.0 keys/prefixes: old saved state must restore when the new
// mapmods_maps pattr is still its empty default, and must not be clobbered by
// that empty default arriving in either order.
var legacyRec = {
    id: 501, path: "live_set tracks 0 devices 0 parameters 1", name: "Frequency",
    trackId: 100, trackName: "Audio", rel: "devices 0 parameters 1",
    devRel: "devices 0", deviceId: 500, deviceName: "Auto Filter", paramIndex: 1
};
var legacyRaw = "MMMOD1:" + encodeURIComponent(JSON.stringify({ "3": legacyRec }));
var emptyCurrent = "MAPMODS1:" + encodeURIComponent("{}");
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
slots = {};
outbox = [];
loadState(emptyCurrent);
check("empty current state caches as loaded", stateLoaded === true && outbox.length === 0, true);
outbox = [];
loadLegacyState(legacyRaw);
check("legacy state overrides empty current", stateLoaded === true, true);
outbox = [];
mapenable();
check("enable broadcasts legacy slot 3", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "3" && m[3] !== "-";
}).length, 1);
check("enable broadcasts all slots for legacy", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);

// Empty current-format default arriving after legacy state must not wipe it.
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
slots = {};
outbox = [];
loadLegacyState(legacyRaw);
outbox = [];
loadState(emptyCurrent);
check("later empty current does not clobber legacy", stateLoaded === true, true);
outbox = [];
mapenable();
check("legacy survives later empty current", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "3" && m[3] !== "-";
}).length, 1, true);

// A non-empty current-format state is authoritative over legacy state.
outbox = [];
loadState("MAPMODS1:" + encodeURIComponent(JSON.stringify({ "5": rec })));
check("non-empty current overrides legacy", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "5" && m[3] !== "-";
}).length, 1, true);
outbox = [];
loadLegacyState(legacyRaw);
check("legacy ignored after current loaded", outbox.length, 0);

// Map8 legacy prefix M8MOD1 is accepted too.
enabled = false;
stateLoaded = false;
stateKey = "";
lastBroadcastKey = null;
currentStateLoaded = false;
legacyStateActive = false;
slots = {};
outbox = [];
loadLegacyState("M8MOD1:" + encodeURIComponent(JSON.stringify({ "2": rec })));
mapenable();
check("M8MOD1 legacy prefix restores slot 2", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "2" && m[3] !== "-";
}).length, 1, true);

// Local edit saving converted state writes canonical MAPMODS1; its dual pattr
// echoes (new + legacy) must not trigger redundant broadcasts.
outbox = [];
mapset("7", encodeURIComponent(JSON.stringify(rec)));
var canonicalSave = outbox.filter(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MAPMODS1:") === 0;
}).pop()[1];
outbox = [];
loadState(canonicalSave);
loadLegacyState(canonicalSave.replace("MAPMODS1:", "MMMOD1:"));
check("dual pattr echoes do not rebroadcast", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 0);

print("Passed " + passed + ", failed " + failed);
if (failed > 0) throw new Error(failed + " hub test(s) failed");
