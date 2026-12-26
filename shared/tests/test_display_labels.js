// Lightweight JSC test harness for SlotStore display labels.
// Run from the repo root:
//   /System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc shared/tests/test_display_labels.js

var autowatch;
var outbox = [];
function Task(fn, ctx) {
    this.repeat = function () {};
    this.cancel = function () {};
}
function post() {}
function outlet() {
    outbox.push(Array.prototype.slice.call(arguments));
}
function arrayfromargs(a) {
    return Array.prototype.slice.call(a);
}

var mockPaths = {
    "live_set tracks 1": { id: 101, name: "1-MIDI" },
    "live_set tracks 2": { id: 102, name: "4-Audio" },
    "live_set return_tracks 0": { id: 201, name: "Return A" }
};

function LiveAPI(ctx, spec) {
    var obj = null;
    if (typeof spec === "string" && mockPaths.hasOwnProperty(spec)) {
        obj = mockPaths[spec];
    }
    this.id = obj ? obj.id : 0;
    this.path = obj ? spec : "";
    this.unquotedpath = obj ? spec : "";
    this.getstring = function (prop) {
        return obj && prop === "name" ? [obj.name] : [""];
    };
}

load("shared/src/SlotStore.js");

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

// --- Track Volume -----------------------------------------------------
check("volume rel", computeDisplayLabel({
    trackName: "4-Audio",
    rel: "mixer_device volume",
    path: "live_set tracks 2 mixer_device volume",
    name: "Track Volume"
}), "4-Audio | Vol");
check("volume path only", computeDisplayLabel({
    trackName: "4-Audio",
    path: "live_set tracks 2 mixer_device volume"
}), "4-Audio | Vol");
check("volume raw quoted", computeDisplayLabel({
    trackName: "4-Audio",
    name: '"Track Volume"'
}), "4-Audio | Vol");
check("volume raw override Volume", computeDisplayLabel({
    trackName: "4-Audio",
    name: "Track Volume"
}, "Volume"), "4-Audio | Vol");
check("volume raw override quoted", computeDisplayLabel({
    trackName: "4-Audio"
}, '"Track Volume"'), "4-Audio | Vol");
check("volume quoted trackName", computeDisplayLabel({
    trackName: '"4-Audio"',
    rel: "mixer_device volume",
    name: "Track Volume"
}), "4-Audio | Vol");
check("volume no trackName falls back", computeDisplayLabel({
    trackName: "",
    rel: "mixer_device volume",
    name: "Track Volume"
}), false);

// --- Track Pan --------------------------------------------------------
check("pan rel", computeDisplayLabel({
    trackName: "4-Audio",
    rel: "mixer_device panning",
    path: "live_set tracks 2 mixer_device panning",
    name: "Track Pan"
}), "4-Audio | pan");
check("pan path only", computeDisplayLabel({
    trackName: "4-Audio",
    path: "live_set tracks 2 mixer_device panning"
}), "4-Audio | pan");
check("pan raw quoted Track Pan", computeDisplayLabel({
    trackName: "4-Audio"
}, '"Track Pan"'), "4-Audio | pan");
check("pan raw override Pan", computeDisplayLabel({
    trackName: "4-Audio",
    name: "Track Pan"
}, "Pan"), "4-Audio | pan");
check("pan device param Pan labeled with track", computeDisplayLabel({
    trackName: "4-Audio",
    deviceId: 12,
    paramIndex: 2,
    name: "Pan"
}), "4-Audio | Pan");
check("pan no trackName falls back", computeDisplayLabel({
    trackName: "",
    rel: "mixer_device panning",
    name: "Track Pan"
}), false);

// --- Speaker On / Track Activator -------------------------------------
check("activator rel", computeDisplayLabel({
    trackName: "1-MIDI",
    rel: "mixer_device track_activator",
    path: "live_set tracks 1 mixer_device track_activator",
    name: "Speaker On"
}), "1-MIDI | Off");
check("activator raw Speaker On quoted", computeDisplayLabel({
    trackName: "1-MIDI"
}, '"Speaker On"'), "1-MIDI | Off");
check("activator raw Track Activator", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Track Activator"
}), "1-MIDI | Off");
check("activator path only", computeDisplayLabel({
    trackName: "1-MIDI",
    path: "live_set tracks 1 mixer_device track_activator"
}, ""), "1-MIDI | Off");
check("activator no trackName falls back", computeDisplayLabel({
    trackName: "",
    rel: "mixer_device track_activator",
    name: "Speaker On"
}), false);

// --- Sends ------------------------------------------------------------
check("send 0 rel", computeDisplayLabel({
    trackName: "1-MIDI",
    rel: "mixer_device sends 0",
    path: "live_set tracks 1 mixer_device sends 0",
    name: "Send A"
}), "1-MIDI | SndA");
check("send 1 rel", computeDisplayLabel({
    trackName: "1-MIDI",
    rel: "mixer_device sends 1",
    path: "live_set tracks 1 mixer_device sends 1"
}), "1-MIDI | SndB");
check("send 2 path only", computeDisplayLabel({
    trackName: "1-MIDI",
    path: "live_set tracks 1 mixer_device sends 2"
}), "1-MIDI | SndC");
check("send 3 rel", computeDisplayLabel({
    trackName: "1-MIDI",
    rel: "mixer_device sends 3"
}), "1-MIDI | SndD");
check("send raw Send A", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Send A"
}), "1-MIDI | SndA");
check("send raw Send A Volume", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Send A Volume"
}), "1-MIDI | SndA");
check("send raw Send 1", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Send 1"
}), "1-MIDI | SndA");
check("send raw Send 2", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Send 2"
}), "1-MIDI | SndB");
check("send raw quoted Send B Volume", computeDisplayLabel({
    trackName: "1-MIDI"
}, '"Send B Volume"'), "1-MIDI | SndB");
check("send no trackName falls back", computeDisplayLabel({
    trackName: "",
    rel: "mixer_device sends 0",
    name: "Send A"
}), false);
check("send letter beyond Z", letterForSendIndex(26), "AA");

// --- parsePath / makeRecord inventory ---------------------------------
var sendRec = makeRecord(901, "live_set tracks 2 mixer_device sends 1", "Send B");
check("parsePath send rel", sendRec.rel, "mixer_device sends 1");
check("parsePath send trackName", sendRec.trackName, "4-Audio");
check("makeRecord send label", computeDisplayLabel(sendRec), "4-Audio | SndB");

var retRec = makeRecord(902, "live_set return_tracks 0 mixer_device sends 0", "Send A");
check("parsePath return send rel", retRec.rel, "mixer_device sends 0");
check("parsePath return send trackName", retRec.trackName, "Return A");
check("makeRecord return send label", computeDisplayLabel(retRec), "Return A | SndA");

var volRec = makeRecord(903, "live_set tracks 2 mixer_device volume", "Track Volume");
check("parsePath volume label", computeDisplayLabel(volRec), "4-Audio | Vol");

var actRec = makeRecord(904, "live_set tracks 1 mixer_device track_activator", "Speaker On");
check("parsePath activator label", computeDisplayLabel(actRec), "1-MIDI | Off");

// --- Existing device activation / unrelated params --------------------
check("device on unchanged", computeDisplayLabel({
    trackName: "1-MIDI",
    deviceId: 301,
    paramIndex: 0,
    deviceName: "Auto Filter",
    name: "Device On"
}), "1-MIDI | Auto Filter");
check("device on raw quoted", computeDisplayLabel({
    trackName: "1-MIDI",
    deviceId: 301,
    paramIndex: 0,
    deviceName: '"Auto Filter"'
}, '"Device On"'), "1-MIDI | Auto Filter");
check("device param gets track prefix", computeDisplayLabel({
    trackName: "BASS",
    deviceId: 301,
    paramIndex: 1,
    deviceName: "Auto Filter",
    path: "live_set tracks 0 devices 0 parameters 1",
    name: "Frequency"
}), "BASS | Frequency");
check("device param quoted raw name", computeDisplayLabel({
    trackName: "BASS",
    deviceId: 301,
    paramIndex: 1,
    deviceName: "Auto Filter",
    name: '"Frequency"'
}), "BASS | Frequency");
check("device param raw override", computeDisplayLabel({
    trackName: "BASS",
    deviceId: 301,
    paramIndex: 1,
    deviceName: "Auto Filter"
}, "Frequency"), "BASS | Frequency");
check("device param makeRecord path", computeDisplayLabel(
    makeRecord(905, "live_set tracks 2 devices 0 parameters 1", "Frequency")
), "4-Audio | Frequency");
check("device param no trackName falls back", computeDisplayLabel({
    trackName: "",
    deviceId: 301,
    paramIndex: 1,
    deviceName: "Auto Filter",
    name: "Frequency"
}), false);
check("device Volume is not track volume", computeDisplayLabel({
    trackName: "1-MIDI",
    deviceId: 301,
    paramIndex: 1,
    deviceName: "Auto Filter",
    path: "live_set tracks 1 devices 0 parameters 1",
    name: "Volume"
}), "1-MIDI | Volume");
check("unrelated raw", computeDisplayLabel({
    trackName: "1-MIDI",
    name: "Cutoff"
}), false);
check("null record", computeDisplayLabel(null), "");

// --- Custom display flow emits label off outlet 4, colours off outlet 7 --
outbox = [];
applyDisplay(volRec);
check("applyDisplay mapped text colour", outbox.length === 3 &&
    outbox[0][0] === 7 && outbox[0][1] === "activetextcolor" && outbox[0][2] === "LCD Background", true);
check("applyDisplay mapped bg colour", outbox.length === 3 &&
    outbox[1][0] === 7 && outbox[1][1] === "activebgcolor" && outbox[1][2] === "LCD Text / Icon", true);
check("applyDisplay display outlet", outbox.length === 3 &&
    outbox[2][0] === 4 && outbox[2][1] === "4-Audio | Vol", true);

outbox = [];
applyDisplay(volRec);
check("applyDisplay dedupes unchanged label", outbox.length, 0);
outbox = [];
applyDisplay(volRec, true);
check("applyDisplay force refreshes display and mapped colours", outbox.length === 3 &&
    outbox[0][0] === 7 && outbox[0][1] === "activetextcolor" && outbox[0][2] === "LCD Background" &&
    outbox[1][0] === 7 && outbox[1][1] === "activebgcolor" && outbox[1][2] === "LCD Text / Icon" &&
    outbox[2][0] === 4 && outbox[2][1] === "4-Audio | Vol", true);

outbox = [];
clearDisplay(true);
check("clearDisplay resets display and unmapped colours", outbox.length === 3 &&
    outbox[0][0] === 7 && outbox[0][1] === "activetextcolor" && outbox[0][2] === "LCD Text / Icon" &&
    outbox[1][0] === 7 && outbox[1][1] === "activebgcolor" &&
    outbox[1][2] === 0 && outbox[1][3] === 0 && outbox[1][4] === 0 && outbox[1][5] === 0 &&
    outbox[2][0] === 4 && outbox[2][1] === "Map", true);
outbox = [];

print("Passed " + passed + ", failed " + failed);
if (failed > 0) throw new Error(failed + " display label test(s) failed");
