// JSC tests for MultiMapMod.MappingHub.js persistence and slot broadcasts.
// Run from repo root:
//   /System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc tests/test_mapping_hub.js

var autowatch;
var outbox = [];
function post() {}
function outlet() {
    outbox.push(Array.prototype.slice.call(arguments));
}
function arrayfromargs(a) {
    return Array.prototype.slice.call(a);
}

load("src/MultiMapMod.MappingHub.js");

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
mmmodset("1", encodeURIComponent(JSON.stringify(rec)));
check("set saves state", outbox.some(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MMMOD1:") === 0;
}), true);
var saved = outbox.filter(function (m) { return m[0] === 0; }).pop()[1];
var decoded = JSON.parse(decodeURIComponent(saved.substring(saved.indexOf(":") + 1)));
check("saved payload round-trip", decoded["1"].id, 400);
check("saved track name", decoded["1"].trackName, "Audio");

outbox = [];
mmmodquery("1");
check("query returns record", outbox[0][0] === 1 && outbox[0][1] === "state" && outbox[0][2] === "1" &&
    outbox[0][3] !== "-", true);

outbox = [];
mmmodclear("1");
check("clear saves state", outbox.some(function (m) {
    return m[0] === 0 && String(m[1]).indexOf("MMMOD1:") === 0;
}), true);
outbox = [];
mmmodquery("1");
check("clear detaches slot", outbox.some(function (m) {
    return m[0] === 1 && m[1] === "state" && m[2] === "1" && m[3] === "-";
}), true);

// Restore persisted state via the root pattr prepend path.
slots = {};
outbox = [];
loadState("MMMOD1:" + encodeURIComponent(JSON.stringify({ "4": rec })));
check("load broadcasts all 8 slots", outbox.filter(function (m) {
    return m[0] === 1 && m[1] === "state";
}).length, 8);
check("load restores slot 4", outbox.filter(function (m) {
    return m[0] === 1 && m[2] === "4";
})[0][3] !== "-", true);

// Map-button arming: hub broadcasts the armed slot to every MapButton.
outbox = [];
mmmodarm("2");
check("arm request broadcasts slotarm", outbox.length === 1 &&
    outbox[0][0] === 1 && outbox[0][1] === "slotarm" && outbox[0][2] === "2", true);

print("Passed " + passed + ", failed " + failed);
if (failed > 0) throw new Error(failed + " hub test(s) failed");
