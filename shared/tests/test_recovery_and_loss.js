// JSC mock tests for M4L Map Mods slot recovery, reorder reassert and target loss.
// Run from repo root:
//   /System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc shared/tests/test_recovery_and_loss.js

var autowatch;
var outbox = [];
var tasks = [];
function Task(fn, ctx) {
    this.fn = fn;
    this.ctx = ctx;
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

var objectsByPath = {};
var objectsById = {};
var liveApiCalls = 0;

function register(path, id, name) {
    var o = { id: id, name: name, path: path };
    objectsByPath[path] = o;
    objectsById[id] = o;
}
function unregister(path) {
    var o = objectsByPath[path];
    if (o) delete objectsById[o.id];
    delete objectsByPath[path];
}
function countPrefix(prefix) {
    var n = 0;
    for (var k in objectsByPath) {
        if (objectsByPath.hasOwnProperty(k) &&
            (k === prefix || k.indexOf(prefix + " ") === 0)) n++;
    }
    return n;
}

register("live_set", 1, "Song");
register("live_set tracks 0", 100, "Audio");
register("live_set tracks 0 mixer_device volume", 400, "Track Volume");
register("live_set tracks 1", 101, "Other");
register("live_set tracks 1 mixer_device volume", 401, "Track Volume");
register("live_set tracks 0 devices 0", 500, "Auto Filter");
register("live_set tracks 0 devices 0 parameters 1", 501, "Frequency");
register("live_set tracks 0 devices 0 parameters 2", 502, "Long Parameter Name");

function LiveAPI(ctx, spec) {
    liveApiCalls++;
    var obj = null;
    if (typeof spec === "number") {
        obj = objectsById[spec] || null;
    } else if (typeof spec === "string") {
        var m = /^id ([0-9]+)$/.exec(spec);
        if (m) obj = objectsById[Number(m[1])] || null;
        else obj = objectsByPath[spec] || null;
    }
    this.id = obj ? obj.id : 0;
    this.path = obj ? obj.path : "";
    this.unquotedpath = obj ? obj.path : "";
    this.getstring = function (prop) {
        return obj && prop === "name" ? [obj.name] : [""];
    };
    this.getcount = function (prop) {
        if (obj && obj.path === "live_set" && prop === "tracks") {
            return countPrefix("live_set tracks");
        }
        if (obj && obj.path === "live_set" && prop === "return_tracks") {
            return countPrefix("live_set return_tracks");
        }
        if (obj && prop === "parameters") {
            return countPrefix(obj.path + " parameters");
        }
        return 0;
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

function findOut(selector, pred) {
    return outbox.some(function (m) {
        return m[0] === selector && (!pred || pred(m));
    });
}

// ---------------------------------------------------------------- map
slotIndex = 1;
outbox = [];
onNewMap(400);
check("new map stores record", record && record.id === 400, true);
check("new map hub save", findOut(1, function (m) { return m[1] === "mapset" && m[2] === "1"; }), true);
check("new map reasserts remote id", findOut(5, function (m) { return m[1] === "id" && m[2] === 400; }), true);
check("new map emits target id", findOut(0, function (m) { return m[1] === "id" && m[2] === 400; }), true);
check("new map emits label", findOut(4, function (m) { return m[1] === "Audio | Vol"; }), true);
check("new map emits mapped colours", findOut(7, function (m) { return m[1] === "activetextcolor" && m[2] === "LCD Background"; }) && findOut(7, function (m) { return m[1] === "activebgcolor" && m[2] === "LCD Text / Icon"; }), true);
check("new map turns Map toggle off", findOut(6, function (m) { return Number(m[1]) === 0; }), true);
outbox = [];
onNewMap(400);
check("remap same custom label re-emits display", findOut(4, function (m) { return m[1] === "Audio | Vol"; }), true);
check("remap turns Map toggle off before mapped display", outbox.some(function (m) { return m[0] === 6 && Number(m[1]) === 0; }), true);

// A confirming observer echo for the already-known target must not trigger
// another remote reassert or display update.
outbox = [];
onObserved(400);
onObserved(400);
check("observer echo is deduplicated", outbox.length, 0);

// Delayed clear messages from a previous mapping must not darken a fresh map.
outbox = [];
onObserved(0);
check("stale id 0 keeps valid mapping", record && record.id === 400, true);
check("stale id 0 refreshes mapped display", findOut(4, function (m) { return m[1] === "Audio | Vol"; }), true);
check("stale id 0 reasserts remote", findOut(5, function (m) { return m[1] === "id" && m[2] === 400; }), true);
outbox = [];
handleRawText(["Map"]);
check("stale raw Map keeps valid mapping", record && record.id === 400, true);
check("stale raw Map refreshes mapped display", findOut(4, function (m) { return m[1] === "Audio | Vol"; }), true);
check("stale raw Map does not send unmapped state", findOut(4, function (m) { return m[1] === "Map"; }), false);

// ------------------------------------------------ track reorder recovery
// Simulate Live moving "Audio" from track index 0 to track index 1 and
// renumbering its path while keeping the persistent object id.
unregister("live_set tracks 0");
unregister("live_set tracks 0 mixer_device volume");
register("live_set tracks 1", 100, "Audio");
register("live_set tracks 1 mixer_device volume", 400, "Track Volume");
objectsByPath["live_set tracks 0"] = { id: 101, name: "Other", path: "live_set tracks 0" };
objectsById[101] = objectsByPath["live_set tracks 0"];

outbox = [];
trackTaskTick();
check("reorder resolves stored record", record !== null && record.path ===
    "live_set tracks 1 mixer_device volume", true);
check("reorder updates hub", findOut(1, function (m) { return m[1] === "mapset"; }), true);
check("reorder reasserts remote id", findOut(5, function (m) { return m[1] === "id" && m[2] === 400; }), true);
check("reorder keeps custom label", displayLabel === "Audio | Vol", true);
check("reorder does not re-emit observer target", findOut(0), false);

// An unrelated track-list event (same id and path) should only reassert the
// remote target; no hub rewrite or display churn.
outbox = [];
trackTaskTick();
check("unchanged track event reasserts remote id", findOut(5, function (m) { return m[1] === "id" && m[2] === 400; }), true);
check("unchanged track event skips hub rewrite", findOut(1), false);

// ---------------------------------------------------------- lost target
// Delete the mapped track. Track-list event starts a bounded 4 x 250 ms
// retry, then clears the record and resets the UI.
unregister("live_set tracks 1");
unregister("live_set tracks 1 mixer_device volume");

outbox = [];
trackTaskTick();
check("loss starts retry", retryOn === true, true);
check("loss retry count is 4", retryMaxAttempts, 4);
check("loss retry interval is 250", retryTask.interval, 250);
check("loss hides/clears label while retrying", displayLabel === "" && displayOverrideShown === false, true);
check("loss does not clear hub before retries exhaust", findOut(1, function (m) { return m[1] === "mapclear"; }), false);

outbox = [];
retryTick();
retryTick();
retryTick();
check("record retained before final retry", record !== null, true);
retryTick();
check("record cleared after 4 failed retries", record, null);
check("lost mapping clears hub", findOut(1, function (m) { return m[1] === "mapclear" && m[2] === "1"; }), true);
check("lost mapping emits observer id 0", findOut(0, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("lost mapping resets display text Map", findOut(4, function (m) { return m[1] === "Map"; }), true);
check("lost mapping resets unmapped colours", findOut(7, function (m) { return m[1] === "activetextcolor" && m[2] === "LCD Text / Icon"; }), true);
check("lost mapping clears remote target", findOut(5, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("lost mapping leaves display label cleared", displayLabel === "" && displayOverrideShown === false, true);

// --------------------------------------------------------- explicit unmap
slotIndex = 2;
register("live_set tracks 0 mixer_device volume", 401, "Track Volume");
outbox = [];
onNewMap(401);
check("second slot maps", record && record.id === 401, true);
check("second slot custom label", displayLabel === "Other | Vol", true);
outbox = [];
onUserUnmap();
check("unmap clears record", record, null);
check("unmap clears hub", findOut(1, function (m) { return m[1] === "mapclear" && m[2] === "2"; }), true);
check("unmap clears display override", displayLabel === "" && displayOverrideShown === false, true);
check("unmap emits target id 0", findOut(0, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("unmap clears remote target", findOut(5, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("unmap turns Map toggle off", findOut(6, function (m) { return Number(m[1]) === 0; }), true);
check("unmap resets display text Map", findOut(4, function (m) { return m[1] === "Map"; }), true);
check("unmap resets unmapped colours", findOut(7, function (m) { return m[1] === "activebgcolor" && m[2] === 0; }), true);

// ------------------------------------- new mapping display fixes
// Device parameters use a custom "Track | Parameter" label and the direct
// new-map update must drive both the mapped-state colour branch and the
// display chain so the Map button updates immediately without a reload.
slotIndex = 3;
outbox = [];
onNewMap(501);
check("generic new map stores record", record && record.id === 501 && record.name === "Frequency", true);
check("generic new map hub save", findOut(1, function (m) { return m[1] === "mapset" && m[2] === "3"; }), true);
check("generic new map display label", findOut(4, function (m) { return m[1] === "Other | Frequency"; }), true);
check("generic new map mapped colours", findOut(7, function (m) { return m[1] === "activetextcolor" && m[2] === "LCD Background"; }), true);

slotIndex = 4;
outbox = [];
onNewMap(502);
check("long device param keeps full track label", findOut(4, function (m) { return m[1] === "Other | Long Parameter Name"; }), true);
outbox = [];
onNewMap(502);
check("remap same device param re-emits display", findOut(4, function (m) { return m[1] === "Other | Long Parameter Name"; }), true);
check("remap same device param re-emits mapped colours", findOut(7, function (m) { return m[1] === "activebgcolor" && m[2] === "LCD Text / Icon"; }), true);

// If metadata lookup fails on a fresh map, the observer confirmation echo
// must not cancel the retry; once the object is available the retry resolves
// metadata and updates the display.
slotIndex = 5;
outbox = [];
onNewMap(503);
check("missing metadata starts retry", record && record.id === 503 && retryOn === true, true);
outbox = [];
onObserved(503);
check("observer echo keeps incomplete retry", retryOn, true);
register("live_set tracks 0 devices 0 parameters 3", 503, "Resonance");
outbox = [];
retryTick();
check("retry resolves metadata", record && record.id === 503 && record.name === "Resonance", true);
check("retry drives display text", findOut(4, function (m) { return m[1] === "Other | Resonance"; }), true);
check("retry clears retry flag", retryOn, false);

// Legacy observer-first migration must also attach remote control and UI.
slotIndex = 6;
onUserUnmap();
outbox = [];
migrateLegacy(501);
check("legacy migration stores record", record && record.id === 501 && record.name === "Frequency", true);
check("legacy migration hub save", findOut(1, function (m) { return m[1] === "mapset" && m[2] === "6"; }), true);
check("legacy migration reasserts remote", findOut(5, function (m) { return m[1] === "id" && m[2] === 501; }), true);
check("legacy migration drives display and target", findOut(4, function (m) { return m[1] === "Other | Frequency"; }) && findOut(0, function (m) { return m[1] === "id" && m[2] === 501; }), true);

// ------------------------------------------------ arm mutual exclusion
slotIndex = 7;
armed = false;
inlet = 7;
outbox = [];
msg_int(1);
check("Map int on inlet 7 arms slot", armed === true, true);
check("arming slot broadcasts arm request", findOut(1, function (m) { return m[1] === "maparm" && m[2] === "7"; }), true);
inlet = 0;
outbox = [];
slotarm(7);
check("own arm broadcast keeps slot armed", armed === true && outbox.length === 0, true);
slotarm(2);
check("other arm broadcast disarms slot", armed === false, true);
check("disarm sends Map off on outlet 6", outbox.some(function (m) { return m[0] === 6 && Number(m[1]) === 0; }), true);
outbox = [];
slotarm(3);
check("unarmed slot ignores other arm", outbox.length === 0, true);
armStateImpl(1);
outbox = [];
inlet = 7;
msg_int(0);
inlet = 0;
check("Map off clears armed flag", armed === false && outbox.length === 0, true);

// -------------------------------------------- map/unmap/remap race
// A late observer id 0 after unmap must not cancel the first re-arm or clear
// the Map button; the next target must map and finish the arm.
slotIndex = 3;
armed = false;
record = null;
onNewMap(501);
onUserUnmap();
check("unmap clears armed flag", armed === false, true);
outbox = [];
armStateImpl(1);
check("re-arm sets armed flag", armed === true, true);
outbox = [];
onObserved(0);
check("late id 0 keeps re-armed Map button on", armed === true && outbox.length === 0, true);
outbox = [];
onNewMap(501);
check("first remap after unmap succeeds", record && record.id === 501, true);
check("successful remap consumes arm flag", armed === false, true);
check("successful remap turns Map toggle off", findOut(6, function (m) { return Number(m[1]) === 0; }), true);
check("successful remap shows mapped label", findOut(4, function (m) { return m[1] === "Other | Frequency"; }), true);

// ---------------------------------------- startup restore / deferred validation
slotIndex = 8;
armed = false;
var restoreRec = {
    id: 501, path: "live_set tracks 0 devices 0 parameters 1", name: "Frequency",
    trackId: 100, trackName: "Audio", rel: "devices 0 parameters 1",
    devRel: "devices 0", deviceId: 500, deviceName: "Auto Filter", paramIndex: 1
};
outbox = [];
liveApiCalls = 0;
onHubState(encodeURIComponent(JSON.stringify(restoreRec)));
check("restore applies stored record optimistically", record && record.id === 501, true);
check("restore applies mapped display without LiveAPI", findOut(4, function (m) {
    return m[1] === "Audio | Frequency";
}) && liveApiCalls === 0, true);
check("restore binds observer target", findOut(0, function (m) {
    return m[1] === "id" && m[2] === 501;
}), true);
check("restore reasserts remote", findOut(5, function (m) {
    return m[1] === "id" && m[2] === 501;
}), true);
check("restore schedules deferred validation", retryOn === true && restorePendingId === 501, true);
var remoteIdx = -1;
var targetIdx = -1;
for (var ri = 0; ri < outbox.length; ri++) {
    var rm = outbox[ri];
    if (rm[0] === 5 && rm[1] === "id" && rm[2] === 501 && remoteIdx < 0) remoteIdx = ri;
    if (rm[0] === 0 && rm[1] === "id" && rm[2] === 501 && targetIdx < 0) targetIdx = ri;
}
check("restore binds remote before Range target", remoteIdx >= 0 && targetIdx > remoteIdx, true);

outbox = [];
liveApiCalls = 0;
pendingObsId = -1;
handleObservedInput(501);
check("observer confirmation cancels restore validation", retryOn === false && restorePendingId === 0, true);
check("observer confirmation needs no LiveAPI", liveApiCalls === 0, true);
check("observer confirmation schedules no task", pendingObsId, -1);

// Without an observer confirmation, the one-shot retry validates once.
outbox = [];
onHubState(encodeURIComponent(JSON.stringify(restoreRec)));
liveApiCalls = 0;
outbox = [];
retryTick();
check("deferred validation resolves valid restore", record && record.id === 501 && retryOn === false, true);
check("deferred validation uses one LiveAPI lookup", liveApiCalls, 1);

// An invalid restored record clears itself after the one-shot validation.
var badRec = {
    id: 999, path: "live_set tracks 9 mixer_device volume", name: "Track Volume",
    trackId: 0, trackName: "", rel: "", devRel: "", deviceId: 0, deviceName: "", paramIndex: -1
};
outbox = [];
onHubState(encodeURIComponent(JSON.stringify(badRec)));
check("invalid restore starts optimistic", record && record.id === 999, true);
outbox = [];
retryTick();
check("invalid restored record clears after validation", record, null);
check("invalid restored record clears hub", findOut(1, function (m) {
    return m[1] === "mapclear" && m[2] === "8";
}), true);

// ---------------------------------------- unmap cancels queued work
slotIndex = 3;
armed = false;
record = null;
scheduleMap(501);
scheduleObs(501);
outbox = [];
onUserUnmap();
mapTaskTick();
obsTaskTick();
check("unmap cancels queued map/observer tasks", record, null);

// A late positive observer id after unmap must not recreate the mapping.
outbox = [];
onObserved(501);
check("late observer after unmap does not resurrect", record, null);
armStateImpl(1);
outbox = [];
onObserved(501);
check("armed observer-first mapping still migrates", record && record.id === 501, true);
armStateImpl(0);
onUserUnmap();

// Duplicate observer confirms and no-op raw Map clear do not allocate Tasks.
slotIndex = 3;
armed = false;
record = null;
lastObservedId = 0;
pendingObsId = -1;
pendingRaw = null;
displayOverrideShown = false;
displayLabel = "";
handleObservedInput(0);
check("empty observer id 0 skipped", pendingObsId, -1);
queueTextArgs(["Map"]);
check("empty raw Map skipped", pendingRaw, null);

// Direct p Mapping clear inlet sends the 0 message straight to JS inlet 3.
slotIndex = 3;
armed = false;
record = null;
onNewMap(501);
outbox = [];
inlet = 3;
msg_int(0);
inlet = 0;
check("clear inlet message unmaps", record === null, true);
check("clear inlet clears target id", findOut(0, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("clear inlet clears remote target", findOut(5, function (m) { return m[1] === "id" && m[2] === 0; }), true);
check("clear inlet resets Map toggle", findOut(6, function (m) { return Number(m[1]) === 0; }), true);

// A confirming observer echo for a newly emitted target must not loop target
// or remote outputs back into the observer/remote chain.
inlet = 0;
onNewMap(501);
outbox = [];
handleObservedInput(501);
handleObservedInput(501);
check("target echo is deduplicated", outbox.length, 0);

// ---------------------------------------- startup state handshake
// A slot that becomes ready after an earlier hub broadcast queries the hub
// for its record instead of staying stuck on "Map".
record = null;
registryLoaded = false;
pendingStates = {};
slotIndex = 0;
outbox = [];
setindexImpl(4);
check("startup slot assigns its index", slotIndex, 4);
check("startup slot queries hub for state", findOut(1, function (m) {
    return m[1] === "mapquery" && m[2] === "4";
}), true);
outbox = [];
stateImpl("4", encodeURIComponent(JSON.stringify(restoreRec)));
check("hub reply after setindex restores label", findOut(4, function (m) {
    return m[1] === "Audio | Frequency";
}), true);

// State broadcast before setindex is retained in pendingStates and restores
// the label without an extra query.
record = null;
registryLoaded = false;
pendingStates = {};
slotIndex = 0;
outbox = [];
stateImpl("4", encodeURIComponent(JSON.stringify(restoreRec)));
setindexImpl(4);
check("pending startup state restores label", findOut(4, function (m) {
    return m[1] === "Audio | Frequency";
}), true);
check("pending startup state avoids duplicate query", findOut(1, function (m) {
    return m[1] === "mapquery";
}), false);

// An early "-" response (hub has not loaded pattr state yet) must not prevent
// the later full loadState broadcast from restoring the label.
record = null;
registryLoaded = false;
pendingStates = {};
slotIndex = 4;
outbox = [];
stateImpl("4", "-");
check("early empty hub reply leaves slot unmapped", record === null, true);
outbox = [];
stateImpl("4", encodeURIComponent(JSON.stringify(restoreRec)));
check("late full state restores label", findOut(4, function (m) {
    return m[1] === "Audio | Frequency";
}), true);

// Restore -> transient clear -> observer confirmation must re-assert the
// restored label instead of leaving the button on "Map".
record = null;
registryLoaded = false;
pendingStates = {};
slotIndex = 4;
outbox = [];
onHubState(encodeURIComponent(JSON.stringify(restoreRec)));
check("restore waits for observer confirmation", restorePendingId === 501 && retryOn === true, true);
outbox = [];
clearDisplay(true);
check("transient clear resets display to Map", findOut(4, function (m) {
    return m[1] === "Map";
}), true);
outbox = [];
handleObservedInput(501);
check("observer confirmation reasserts restored label", findOut(4, function (m) {
    return m[1] === "Audio | Frequency";
}), true);
check("observer confirmation still cancels validation", restorePendingId === 0 && retryOn === false, true);

print("Passed " + passed + ", failed " + failed);
if (failed > 0) throw new Error(failed + " recovery test(s) failed");
