autowatch = 1;
inlets = 8;
outlets = 8;

// Per-slot mapping resolver for M4L Map Mods.
// Inputs (one per separate JS inlet):
//   setindex <n>          slot number assigned by the root patcher
//   state <n> <payload>   registry broadcast from the root hub
//   mapid id <n>          freshly selected target (from patcher Map)
//   id <n>                current/observed target (from live.observer)
//   bang                  user pressed X / Unmap (or track list changed on inlet 6)
//   tracks bang           root track-list observer broadcast (inlet 6)
//   Map button state      0/1 arm state from the Map live.text (inlet 7)
// Outputs:
//   outlet 0: "id <n>"    target id for live.observer and Range~
//   outlet 1: hub commands (set / clear / arm)
//   outlet 4: <label>     Map button display text
//   outlet 5: "id <n>"    target id for live.remote~ (0 clears the target)
//   outlet 6: 0           disarm this slot's Map button when another slot arms
//   outlet 7: colour      mapped/unmapped Map button colour messages

var slotIndex = 0;
var record = null;
var pendingStates = {};
var lastEmittedId = 0;
var lastObservedId = 0;
var lastTargetId = 0;
var registryLoaded = false;
var legacySeenId = 0;
var armed = false;
var suppressLateObserver = false;
var restorePendingId = 0;

var taskOwner = this;
var retryTask = null;
var mapTask = null;
var obsTask = null;
var rawTask = null;
var trackTask = null;
var pendingMapId = 0;
var pendingObsId = -1;
var pendingRaw = null;
var retryOn = false;
var retryAttempts = 0;
var retryMaxAttempts = 20;

function safeCall(name, fn, args) {
    try {
        return fn.apply(null, args);
    } catch (e) {
        post("MapMod slot " + slotIndex + " " + name + " error: " + e + "\n");
        return undefined;
    }
}

// Eight separate inlets (left to right):
//   0 raw getParamInfo text, 1 live.observer output, 2 patcher Map output,
//   3 unmap bang, 4 hub state, 5 slot index, 6 root track-list broadcast,
//   7 Map button arm state.
function setindex(n) { safeCall("setindex", setindexImpl, [n]); }
function state(slot, enc) { safeCall("state", stateImpl, [slot, enc]); }
function slotarm(slot) { safeCall("slotarm", slotarmImpl, [slot]); }
function armStateImpl(n) {
    n = Number(n);
    var on = n > 0;
    if (on === armed) return;
    armed = on;
    if (on) suppressLateObserver = false;
    if (on && slotIndex > 0) outlet(1, "maparm", String(slotIndex));
}
function slotarmImpl(slot) {
    if (Number(slot) === Number(slotIndex)) return;
    if (!armed) return;
    armed = false;
    outlet(6, 0);
}
function scheduleMap(n) {
    pendingMapId = Number(n);
    if (!mapTask) mapTask = new Task(mapTaskTick, taskOwner);
    mapTask.cancel();
    mapTask.interval = 30;
    mapTask.repeat(1);
}
function scheduleObs(n) {
    pendingObsId = Number(n);
    if (!obsTask) obsTask = new Task(obsTaskTick, taskOwner);
    obsTask.cancel();
    obsTask.interval = 30;
    obsTask.repeat(1);
}
function scheduleRaw(a) {
    pendingRaw = a;
    if (!rawTask) rawTask = new Task(rawTaskTick, taskOwner);
    rawTask.cancel();
    rawTask.interval = 10;
    rawTask.repeat(1);
}
// Event-driven track-list change from the root observer. Debounce briefly so
// a drag that produces several notifications results in one resolve pass.
// Ignore initial startup notifications until the registry restore is done.
function scheduleTracks() {
    if (!record || !registryLoaded) return;
    if (!trackTask) trackTask = new Task(trackTaskTick, taskOwner);
    trackTask.cancel();
    trackTask.interval = 150;
    trackTask.repeat(1);
}
function mapTaskTick() {
    if (pendingMapId > 0) {
        var n = pendingMapId;
        pendingMapId = 0;
        safeCall("mapid", onNewMap, [n]);
    }
}
function obsTaskTick() {
    if (pendingObsId >= 0) {
        var n = pendingObsId;
        pendingObsId = -1;
        safeCall("id", onObserved, [n]);
    }
}
function rawTaskTick() {
    if (pendingRaw !== null) {
        var a = pendingRaw;
        pendingRaw = null;
        safeCall("text", handleRawText, [a]);
    }
}
function trackTaskTick() {
    if (!record) return;
    // A track move can invalidate live.remote~'s binding even when the
    // parameter id and saved path still resolve. Always reassert the
    // resolved non-zero target on a track-list event, not only when the
    // stored path string changed. If the target cannot be found after a
    // track-list change (e.g. its track was deleted), retry briefly and then
    // clear the now-dead mapping and reset the Map button UI.
    if (attemptResolve(true)) {
        cancelRetry();
    } else {
        startRetry(4, 250);
    }
}
function mapid() { safeCall("mapid", mapidImpl, [arrayfromargs(arguments)]); }
function queueTextArgs(a) {
    if (!a || !a.length) return;
    var raw = a;
    if (String(a[0]) === "text") raw = a.slice(1);
    if (!raw.length) return;
    if (raw.length === 1 && String(raw[0]) === "Map" &&
        !record && !displayOverrideShown && !displayLabel.length) return;
    scheduleRaw(raw);
}
function text() { queueTextArgs(arrayfromargs(arguments)); }
function handleObservedInput(n) {
    n = Number(n);
    if (n === 0) {
        if (!record) {
            lastObservedId = 0;
            return;
        }
        scheduleObs(n);
        return;
    }
    if (record && Number(record.id) === n && record.path && record.name) {
        if (restorePendingId && restorePendingId === n) {
            lastObservedId = n;
            cancelRetry();
            // Re-assert the stored display after cancelling the validation
            // retry. A transient early observer id 0 can clear the restored
            // label to "Map" before this confirmation arrives; applyDisplay
            // is idempotent when the label was already shown.
            applyDisplay(record, false);
            return;
        }
        if (lastObservedId === n && !retryOn) return;
    }
    scheduleObs(n);
}
function id(n) {
    if (inlet === 2) scheduleMap(n);
    else if (inlet === 1) handleObservedInput(n);
    else scheduleObs(n);
}
function msg_int(n) {
    if (inlet === 7) { safeCall("arm", armStateImpl, [n]); return; }
    if (inlet === 3) { safeCall("unmap", bangImpl, []); return; }
    if (inlet === 2) scheduleMap(n);
    else if (inlet === 1) handleObservedInput(n);
    else scheduleObs(n);
}
function msg_float(n) {
    if (inlet === 7) { safeCall("arm", armStateImpl, [n]); return; }
    if (inlet === 3) { safeCall("unmap", bangImpl, []); return; }
    if (inlet === 2) scheduleMap(n);
    else if (inlet === 1) handleObservedInput(n);
    else scheduleObs(n);
}
function list() { safeCall("list in" + inlet, listImpl, [arrayfromargs(arguments)]); }
function anything() { safeCall("anything in" + inlet, anythingImpl, [arrayfromargs(arguments)]); }
function bang() {
    if (inlet === 6) safeCall("tracks", scheduleTracks, []);
    else if (inlet === 7) safeCall("arm", armStateImpl, [1]);
    else safeCall("bang", bangImpl, []);
}
function tracks() { safeCall("tracks", scheduleTracks, []); }

function setindexImpl(n) {
    slotIndex = Number(n);
    var key = String(slotIndex);
    if (pendingStates.hasOwnProperty(key)) {
        var enc = pendingStates[key];
        delete pendingStates[key];
        pendingStates = {};
        onHubState(enc);
    } else {
        // Any other slot's early state is irrelevant to this JS instance.
        pendingStates = {};
        // Startup can broadcast the hub registry before this JS instance is
        // ready. Ask the hub for our record once we know our slot number; if
        // the hub has not loaded the pattr state yet, its later loadState()
        // broadcast will deliver it instead.
        if (slotIndex > 0 && !registryLoaded) {
            outlet(1, "mapquery", String(slotIndex));
        }
    }
}

function stateImpl(slot, enc) {
    var key = String(slot);
    if (slotIndex === 0) {
        pendingStates[key] = String(enc);
        return;
    }
    if (key !== String(slotIndex)) return;
    onHubState(String(enc));
}

function mapidImpl(a) {
    var n = parseIdArgs(a);
    if (n > 0) onNewMap(n);
}

function parseIdArgs(a) {
    if (!a || !a.length) return 0;
    if (String(a[0]) === "id") return a.length >= 2 ? Number(a[1]) : 0;
    return Number(a[0]);
}

function dispatchTextArgs(a) {
    queueTextArgs(a);
}

function dispatchStateArgs(a) {
    if (!a || !a.length) return;
    if (String(a[0]) === "state") stateImpl(a[1], a[2]);
    else stateImpl(a[0], a[1]);
}

function dispatchIndexArgs(a) {
    if (!a || !a.length) return;
    if (String(a[0]) === "setindex") setindexImpl(a[1]);
    else setindexImpl(a[0]);
}

function listImpl(a) {
    if (!a.length) return;
    switch (inlet) {
        case 0: dispatchTextArgs(a); break;
        case 1: handleObservedInput(parseIdArgs(a)); break;
        case 2: var n = parseIdArgs(a); if (n > 0) scheduleMap(n); break;
        case 3: onUserUnmap(); break;
        case 4: dispatchStateArgs(a); break;
        case 5: dispatchIndexArgs(a); break;
        case 6: scheduleTracks(); break;
        case 7: armStateImpl(a[0]); break;
    }
}

function anythingImpl(a) {
    if (!a.length) return;
    switch (inlet) {
        case 0: dispatchTextArgs(a); break;
        case 1: handleObservedInput(parseIdArgs(a)); break;
        case 2: var n = parseIdArgs(a); if (n > 0) scheduleMap(n); break;
        case 3: onUserUnmap(); break;
        case 4: dispatchStateArgs(a); break;
        case 5: dispatchIndexArgs(a); break;
        case 6: scheduleTracks(); break;
        case 7: armStateImpl(a[0]); break;
    }
}

// Tap of the raw getParamInfo display message. It is deferred into this JS
// object, so it runs just after the raw text has reached the UI. Recompute the
// custom label from the raw parameter name and a fresh target lookup; if it
// applies, send it immediately so the generic raw name cannot win.
function handleRawText(a) {
    var raw = a && a.length ? a.join(" ") : "";
    if (raw.indexOf("text ") === 0) raw = raw.substring(5);
    if (raw === "Map") {
        if (record && fastValidateRecord(record)) {
            lastObservedId = Number(record.id);
            applyDisplay(record, true);
            reassertRemote(record.id);
            return;
        }
        clearDisplay();
        return;
    }
    if (!raw) return;

    var rec = record;
    var needsLookup = !rec || !rec.trackName ||
        (Number(rec.paramIndex) === 0 && !rec.deviceName);
    if (needsLookup && lastTargetId > 0) {
        var fresh = metaFromId(lastTargetId);
        if (fresh) {
            rec = fresh;
            record = fresh;
            if (slotIndex > 0) hubSet(record);
        }
    }

    var label = computeDisplayLabel(rec, raw);
    if (label) {
        var changed = (String(label) !== displayLabel) || !displayOverrideShown;
        displayLabel = String(label);
        displayOverrideShown = true;
        lastDisplayShown = displayLabel;
        if (changed) sendDisplayLabel();
    } else {
        resetDisplayOverride();
    }
}

// Unmap button path (obj-14 -> t b -> bang)
function bangImpl() {
    onUserUnmap();
}

// ---------------------------------------------------------------- hub I/O

function hubSet(rec) {
    if (slotIndex <= 0 || !rec) return;
    try {
        outlet(1, "mapset", String(slotIndex), encodeURIComponent(JSON.stringify(rec)));
    } catch (e) {
        post("MapMod slot " + slotIndex + ": could not encode record: " + e + "\n");
    }
}

function hubClear() {
    if (slotIndex > 0) outlet(1, "mapclear", String(slotIndex));
}

// Emit the resolved target id to both live.observer and Range~. All target
// changes (restore, new map, observer resolve/migration, reorder and clear)
// go through this one outlet instead of the legacy patcher id chain.
function setTargetId(n) {
    n = Number(n);
    if (!(n > 0)) n = 0;
    lastEmittedId = n;
    outlet(0, "id", n);
}

// Target id for live.remote~'s right inlet. Non-zero ids bind/reassert the
// target after a reorder or map; 0 explicitly releases the remote target.
function reassertRemote(n) {
    n = Number(n);
    if (!(n > 0)) return;
    outlet(5, "id", n);
}

function clearRemoteTarget() {
    outlet(5, "id", 0);
}

// ------------------------------------------------------------ display label

var displayOverrideShown = false;
var displayLabel = "";
var lastDisplayShown = "";

function stripLabelQuotes(v) {
    if (v === undefined || v === null) return "";
    var s = String(v).replace(/^\s+|\s+$/g, "");
    while (s.length >= 2) {
        var first = s.charAt(0);
        var last = s.charAt(s.length - 1);
        if ((first === '"' && last === '"') || (first === "'" && last === "'")) {
            s = s.substring(1, s.length - 1).replace(/^\s+|\s+$/g, "");
        } else {
            break;
        }
    }
    return s;
}

function letterForSendIndex(index) {
    var n = Number(index);
    if (!(n >= 0) || Math.floor(n) !== n) return "";
    var out = "";
    n += 1;
    while (n > 0) {
        var rem = (n - 1) % 26;
        out = String.fromCharCode(65 + rem) + out;
        n = Math.floor((n - 1) / 26);
    }
    return out;
}

function sendIndexFromRelOrPath(s) {
    var m = /(^| )mixer_device sends ([0-9]+)$/i.exec(String(s));
    return m ? Number(m[2]) : -1;
}

function sendLetterFromRaw(raw) {
    var s = stripLabelQuotes(raw);
    var m = /^send\s+([a-z])(?:\s+volume)?$/i.exec(s);
    if (m) return m[1].toUpperCase();
    m = /^send\s+([0-9]+)(?:\s+volume)?$/i.exec(s);
    if (m) {
        var n = Number(m[1]);
        // "Send 1" in a raw display name is the first send (A); also treat
        // "Send 0" as the zero-based LOM index for the first send.
        if (n === 0) return "A";
        if (n > 0) return letterForSendIndex(n - 1);
    }
    return "";
}

function computeDisplayLabel(rec, rawOverride) {
    if (!rec) return "";
    var rawText = rawOverride !== undefined && rawOverride !== null && String(rawOverride).length
        ? String(rawOverride)
        : (rec.name ? String(rec.name) : "");
    var raw = stripLabelQuotes(rawText);
    var rawLower = raw.toLowerCase();
    var track = stripLabelQuotes(rec.trackName);
    var rel = stripLabelQuotes(rec.rel);
    var path = stripLabelQuotes(rec.path);
    var relLower = rel.toLowerCase();
    var pathLower = path.toLowerCase();
    var looksLikeDeviceParam = Number(rec.deviceId) > 0 ||
        Number(rec.paramIndex) >= 0 ||
        /(^| )devices [0-9]+/.test(pathLower) ||
        /(^| )parameters [0-9]+/.test(pathLower);

    // Track volume ("Track Volume" / "Volume"): "Track Name | Vol".
    var isTrackVolume = relLower === "mixer_device volume" ||
        /(^| )mixer_device volume$/.test(pathLower) ||
        rawLower === "track volume" ||
        (rawLower === "volume" && !looksLikeDeviceParam);
    if (isTrackVolume) {
        return track ? track + " | Vol" : false;
    }

    // Track panning ("Track Pan" / "Pan" / "Panning"):
    // "Track Name | pan".
    var isTrackPan = relLower === "mixer_device panning" ||
        /(^| )mixer_device panning$/.test(pathLower) ||
        rawLower === "track pan" ||
        rawLower === "panning" ||
        (rawLower === "pan" && !looksLikeDeviceParam);
    if (isTrackPan) {
        return track ? track + " | pan" : false;
    }

    // Mixer track activator ("Speaker On" / Track Activator):
    // "Track Name | Off".
    var isActivator = relLower === "mixer_device track_activator" ||
        /(^| )mixer_device track_activator$/.test(pathLower) ||
        rawLower === "track activator" || rawLower === "speaker on";
    if (isActivator) {
        return track ? track + " | Off" : false;
    }

    // Track and return-track sends: "mixer_device sends M" (zero-based in
    // Live's LOM, so 0 -> A, 1 -> B, ...): "Track Name | SndA".
    var sendIndex = sendIndexFromRelOrPath(rel);
    if (sendIndex < 0) sendIndex = sendIndexFromRelOrPath(path);
    var sendLetter = sendIndex >= 0
        ? letterForSendIndex(sendIndex)
        : sendLetterFromRaw(raw);
    if (sendLetter) {
        return track ? track + " | Snd" + sendLetter : false;
    }

    // Device activator (parameters[0], normally named "Device On"):
    // show "Track Name | Device Name".
    var isDeviceOn = Number(rec.deviceId) > 0 &&
        Number(rec.paramIndex) === 0 &&
        (rawLower === "device on" || /(^|[^a-z])on([^a-z]|$)/i.test(raw));
    if (isDeviceOn) {
        var dev = stripLabelQuotes(rec.deviceName);
        if (track && dev) return track + " | " + dev;
        if (track) return track;
        if (dev) return dev;
    }

    // Any other mapped device parameter: "Track Name | Parameter Name",
    // e.g. Auto Filter Frequency on track BASS -> "BASS | Frequency".
    if (looksLikeDeviceParam && track && raw) {
        return track + " | " + raw;
    }
    return false;
}

function emitMapColours(mapped) {
    if (mapped) {
        outlet(7, "activetextcolor", "LCD Background");
        outlet(7, "activebgcolor", "LCD Text / Icon");
    } else {
        outlet(7, "activetextcolor", "LCD Text / Icon");
        outlet(7, "activebgcolor", 0, 0, 0, 0);
    }
}

function emitDisplay(text, mapped) {
    // Apply the mapped/unmapped colours first, then the display text (same
    // order as the legacy state-text -> colour -> setText chain).
    emitMapColours(mapped);
    outlet(4, text);
}

function sendDisplayLabel() {
    if (!displayOverrideShown || !displayLabel) return;
    emitDisplay(displayLabel, true);
}

// Match stringFormat.js's truncation for the generic raw-name display so the
// direct new-mapping update agrees with later getParamInfo responses.
function formatRawDisplay(raw) {
    var s = stripLabelQuotes(raw);
    if (!s) return "";
    if (s.length > 12) return s.substring(0, 9) + "...";
    return s;
}

function resetDisplayOverride() {
    displayOverrideShown = false;
    displayLabel = "";
}

function sendRawDisplay(rec, force) {
    if (!rec) {
        lastDisplayShown = "";
        return;
    }
    var text = formatRawDisplay(rec.name);
    if (!text) {
        lastDisplayShown = "";
        return;
    }
    if (!force && text === lastDisplayShown) return;
    lastDisplayShown = text;
    emitDisplay(text, text !== "Map");
}

function applyDisplay(rec, force) {
    var label = computeDisplayLabel(rec);
    if (label) {
        var s = String(label);
        if (force || !displayOverrideShown || s !== displayLabel) {
            displayLabel = s;
            displayOverrideShown = true;
            lastDisplayShown = s;
            sendDisplayLabel();
        }
    } else {
        resetDisplayOverride();
        sendRawDisplay(rec, force);
    }
}

function clearDisplay(showMap) {
    resetDisplayOverride();
    lastDisplayShown = "";
    if (showMap) emitDisplay("Map", false);
}

function onHubState(enc) {
    registryLoaded = true;
    if (enc === "-") {
        // The registry has no record for this slot. If a legacy observer
        // already announced a target during this load, migrate it into the
        // new registry. If a local migration already happened, re-send it.
        if (record) {
            hubSet(record);
            applyDisplay(record, true);
        } else if (legacySeenId > 0) {
            migrateLegacy(legacySeenId);
        } else {
            clearDisplay();
        }
        return;
    }
    try {
        var rec = JSON.parse(decodeURIComponent(enc));
        if (!rec || typeof rec !== "object") return;
        restoreStoredMapping(rec);
    } catch (e) {
        post("MapMod slot " + slotIndex + ": bad stored record: " + e + "\n");
    }
}

// Apply a persisted mapping immediately without blocking the load on LiveAPI
// validation. The observer id confirmation cancels the deferred validation; a
// 1-shot retry validates if confirmation never arrives (or clears a dead one).
function restoreStoredMapping(rec) {
    record = rec;
    var id = Number(rec.id) || 0;
    if (id > 0) lastTargetId = id;
    legacySeenId = 0;
    lastEmittedId = 0;
    suppressLateObserver = false;
    cancelRetry();
    if (!(id > 0) || !rec.path || !rec.name) {
        if (!attemptResolve()) {
            clearDisplay();
            startRetry();
        }
        return;
    }
    lastEmittedId = id;
    lastObservedId = id;
    applyDisplay(record, true);
    startRetry(1, 400 + Math.min(Math.max(slotIndex, 1), 8) * 20);
    restorePendingId = id;
    // Bind live.remote~ before emitting the target id to Range~ so the
    // range-ready pulse cannot arrive before the remote has a target.
    reassertRemote(id);
    setTargetId(id);
}

function migrateLegacy(n) {
    legacySeenId = 0;
    suppressLateObserver = false;
    armed = false;
    var migrated = metaFromId(n);
    record = migrated ? migrated : minimalRecord(n);
    lastTargetId = n;
    lastEmittedId = n;
    lastObservedId = n;
    hubSet(record);
    reassertRemote(n);
    setTargetId(n);
    outlet(6, 0);
    if (migrated) {
        cancelRetry();
        applyDisplay(record, true);
    } else {
        clearDisplay(true);
        startRetry();
    }
}

// -------------------------------------------------------------- main events

function onNewMap(n) {
    n = Number(n);
    if (!(n > 0)) return;
    lastTargetId = n;
    suppressLateObserver = false;
    cancelRetry();
    var rec = metaFromId(n);
    record = rec ? rec : minimalRecord(n);
    registryLoaded = true;
    legacySeenId = 0;
    hubSet(record);
    reassertRemote(n);
    // Mapping completes the arm; clear the JS arm flag explicitly instead of
    // relying on the programmatic Map-button off message echoing back.
    armed = false;
    // Turn the Map toggle off before the mapped state colours are applied,
    // so the button uses the mapped active background.
    outlet(6, 0);
    if (rec) applyDisplay(record, true); else clearDisplay(true);
    lastObservedId = n; // skip the duplicate observer confirmation echo
    setTargetId(n);
    if (!rec) startRetry();
}

function onObserved(n) {
    n = Number(n);
    if (n > 0) {
        lastTargetId = n;
        lastEmittedId = n;
        if (!record) {
            // Do not migrate until the registry has been read: during load
            // the authoritative pattr state arrives shortly after init.
            if (!registryLoaded) {
                legacySeenId = n;
                return;
            }
            // Ignore a late positive observer notification from an earlier
            // mapping after an explicit unmap; arming or hub restore re-enables
            // migration.
            if (suppressLateObserver && !armed) return;
            lastObservedId = n;
            migrateLegacy(n);
            return;
        }
        if (Number(record.id) === n) {
            // Observer confirmation. The track-list observer owns path
            // relocation, so an unchanged id needs no LiveAPI resolve pass.
            applyDisplay(record);
            if (!record.path || !record.name) {
                // Metadata lookup failed on a fresh map; keep retrying so the
                // button label/state resolves instead of being canceled here.
                if (!retryOn) startRetry();
                return;
            }
            cancelRetry();
            if (lastObservedId !== n) {
                lastObservedId = n;
                if (lastEmittedId !== n) setTargetId(n);
                reassertRemote(n);
            }
        } else {
            // The legacy observer announced some other id than the registry
            // record. If the registry record still resolves, trust it and
            // re-assert it. If it is dead (e.g. stale state from an earlier
            // build), heal the registry from the valid legacy observer id.
            lastEmittedId = 0;
            if (!attemptResolve()) {
                var adopted = metaFromId(n);
                record = adopted ? adopted : minimalRecord(n);
                cancelRetry();
                lastTargetId = n;
                lastEmittedId = n;
                lastObservedId = n;
                hubSet(record);
                reassertRemote(n);
                setTargetId(n);
                armed = false;
                outlet(6, 0);
                if (adopted) {
                    applyDisplay(record, true);
                } else {
                    clearDisplay(true);
                    startRetry();
                }
            }
        }
        return;
    }

    // id 0: the target vanished or was temporarily invalidated.
    // Do not discard the stored record; try to re-resolve it.
    lastObservedId = 0;
    if (record) {
        // A delayed id 0 from a previous clear can land after a fresh map.
        // If the current target is still valid, keep it mapped and refresh
        // its display/remote binding instead of dropping back to Map.
        if (fastValidateRecord(record)) {
            lastObservedId = Number(record.id);
            applyDisplay(record, true);
            reassertRemote(record.id);
            return;
        }
        lastEmittedId = 0;
        // Reset the UI explicitly. The legacy p Mapping id-0 UI reset path
        // was removed because a stale id 0 after unmap could disarm a fresh
        // Map click before the new target was selected.
        clearDisplay(true);
        // Keep an already-short track-loss retry window; otherwise use the
        // bounded transient retry window.
        if (!retryOn) startRetry();
    }
}

function onUserUnmap() {
    stopAll();
    record = null;
    lastTargetId = 0;
    lastEmittedId = 0;
    lastObservedId = 0;
    legacySeenId = 0;
    suppressLateObserver = true;
    armed = false;
    setTargetId(0);
    clearRemoteTarget();
    outlet(6, 0);
    clearDisplay(true);
    hubClear();
}

// Target permanently gone after retries: clear the registry entry and fully
// reset the Map button text/state/colours back to the unmapped appearance.
function clearLostMapping() {
    stopAll();
    var hadRecord = !!record;
    record = null;
    lastTargetId = 0;
    lastEmittedId = 0;
    lastObservedId = 0;
    legacySeenId = 0;
    suppressLateObserver = true;
    clearDisplay(true);
    setTargetId(0);
    clearRemoteTarget();
    if (hadRecord) hubClear();
}

// ------------------------------------------------------------- resolution

function toText(v) {
    if (v === undefined || v === null) return "";
    if (typeof v === "string") return v;
    if (Object.prototype.toString.call(v) === "[object String]") return String(v);
    if (v.length !== undefined) return v.length ? toText(v[0]) : "";
    return String(v);
}

function apiIsValid(api) {
    if (!api) return false;
    try {
        // LiveAPI.id is reliable across Max versions; .valid is not always
        // exposed to classic [js] objects.
        return Number(api.id) > 0;
    } catch (e) {
        return false;
    }
}

function apiString(api, prop) {
    if (!apiIsValid(api)) return "";
    try {
        return toText(api.getstring(prop));
    } catch (e) {
        return "";
    }
}

function apiPath(api) {
    if (!apiIsValid(api)) return "";
    try {
        var p = api.unquotedpath;
        if (p !== undefined && p !== null && String(p).length) return String(p);
    } catch (e) {}
    try {
        var q = api.path;
        if (q !== undefined && q !== null) return String(q);
    } catch (e) {}
    return "";
}

function apiFromId(id) {
    id = Number(id);
    if (!(id > 0)) return null;
    try {
        var api = new LiveAPI(null, "id " + id);
        if (apiIsValid(api) && Number(api.id) === id) return api;
    } catch (e) {}
    return null;
}

function copyRecord(rec) {
    if (!rec) return null;
    var pi = rec.paramIndex;
    return {
        id: Number(rec.id) || 0,
        path: String(rec.path || ""),
        name: String(rec.name || ""),
        trackId: Number(rec.trackId) || 0,
        trackName: String(rec.trackName || ""),
        rel: String(rec.rel || ""),
        devRel: String(rec.devRel || ""),
        deviceId: Number(rec.deviceId) || 0,
        deviceName: String(rec.deviceName || ""),
        paramIndex: (pi === undefined || pi === null || pi === "") ? -1 : Number(pi)
    };
}

function metaFromApi(api, forcedId, previous) {
    if (!apiIsValid(api)) return null;
    var id = forcedId;
    try {
        if (id === undefined) id = Number(api.id);
    } catch (e) {
        return null;
    }
    id = Number(id);
    if (!(id > 0)) return null;
    try {
        if (Number(api.id) !== id) return null;
    } catch (e) {
        return null;
    }
    var path = apiPath(api);
    var name = apiString(api, "name");
    if (!path || !name) return null;
    return makeRecord(id, path, name, previous);
}

function metaFromId(id, previous) {
    var api = apiFromId(id);
    if (!api) return null;
    return metaFromApi(api, Number(id), previous);
}

function metaFromPath(path, previous) {
    if (!path) return null;
    try {
        var api = new LiveAPI(null, path);
        var id = Number(api.id);
        if (!(id > 0)) return null;
        return metaFromApi(api, id, previous);
    } catch (e) {
        return null;
    }
}

// Fast restore validation: one LiveAPI lookup and two property reads. If the
// object is alive at the same path, cached metadata is still valid and we
// skip track/device/parameter child lookups entirely.
function fastValidateRecord(rec) {
    if (!rec || !(Number(rec.id) > 0) || !rec.path) return null;
    try {
        var api = new LiveAPI(null, "id " + rec.id);
        if (Number(api.id) !== Number(rec.id)) return null;
        var p = api.unquotedpath;
        if (p === undefined || p === null || !String(p).length) p = api.path;
        if (p && String(p) === String(rec.path)) return copyRecord(rec);
    } catch (e) {}
    return null;
}

function isNumberToken(s) {
    return /^[0-9]+$/.test(String(s));
}

function parsePath(path) {
    var out = {
        trackPrefix: "",
        trackId: 0,
        trackName: "",
        rel: "",
        devRel: "",
        deviceId: 0,
        deviceName: "",
        paramIndex: -1
    };
    if (!path) return out;
    var tok = String(path).split(" ");
    if (tok[0] !== "live_set") {
        out.rel = String(path);
        return out;
    }
    var start = 0;
    if (tok[1] === "tracks" && tok.length >= 3 && isNumberToken(tok[2])) {
        out.trackPrefix = "live_set tracks " + tok[2];
        start = 3;
    } else if (tok[1] === "return_tracks" && tok.length >= 3 && isNumberToken(tok[2])) {
        out.trackPrefix = "live_set return_tracks " + tok[2];
        start = 3;
    } else if (tok[1] === "master_track") {
        out.trackPrefix = "live_set master_track";
        start = 2;
    } else {
        out.rel = String(path);
        return out;
    }
    out.rel = tok.slice(start).join(" ");
    var t = apiFromPath(out.trackPrefix);
    if (t) {
        out.trackId = Number(t.id);
        out.trackName = apiString(t, "name");
    }
    var relTok = out.rel.split(" ");
    for (var i = relTok.length - 2; i >= 0; i--) {
        if (relTok[i] === "parameters" && isNumberToken(relTok[i + 1])) {
            out.paramIndex = Number(relTok[i + 1]);
            out.devRel = relTok.slice(0, i).join(" ");
            if (out.trackPrefix && out.devRel) {
                var d = apiFromPath(out.trackPrefix + " " + out.devRel);
                if (d) {
                    out.deviceId = Number(d.id);
                    out.deviceName = apiString(d, "name");
                }
            }
            break;
        }
    }
    return out;
}

function apiFromPath(path) {
    if (!path) return null;
    try {
        var api = new LiveAPI(null, path);
        if (apiIsValid(api) && Number(api.id) > 0) return api;
    } catch (e) {}
    return null;
}

function makeRecord(id, path, name, previous) {
    if (previous &&
        Number(previous.id) === Number(id) &&
        String(previous.path) === String(path) &&
        String(previous.name) === String(name)) {
        return copyRecord(previous);
    }
    var m = parsePath(path);
    return {
        id: Number(id),
        path: String(path),
        name: String(name),
        trackId: m.trackId,
        trackName: m.trackName,
        rel: m.rel,
        devRel: m.devRel,
        deviceId: m.deviceId,
        deviceName: m.deviceName,
        paramIndex: m.paramIndex
    };
}

function minimalRecord(id) {
    return {
        id: Number(id),
        path: "",
        name: "",
        trackId: 0,
        trackName: "",
        rel: "",
        devRel: "",
        deviceId: 0,
        deviceName: "",
        paramIndex: -1
    };
}

function sameRecord(a, b) {
    if (!a || !b) return false;
    var keys = ["id", "path", "name", "trackId", "trackName", "rel", "devRel", "deviceId", "deviceName", "paramIndex"];
    for (var i = 0; i < keys.length; i++) {
        if (String(a[keys[i]]) !== String(b[keys[i]])) return false;
    }
    return true;
}

function identityMatches(cand, rec) {
    if (!cand || !rec) return false;
    if (rec.name && cand.name && String(rec.name) !== String(cand.name)) return false;
    var sameTrackName = rec.trackName && cand.trackName && String(rec.trackName) === String(cand.trackName);
    if (Number(rec.trackId) > 0) {
        if (!(Number(cand.trackId) > 0)) return false;
        if (Number(rec.trackId) !== Number(cand.trackId)) {
            // Some Live operations (track reorder) can invalidate/recreate a
            // track handle. Allow a changed track id only when the track name
            // and relative parameter identity still agree.
            if (!sameTrackName) return false;
        }
    }
    if (Number(rec.deviceId) > 0) {
        if (!(Number(cand.deviceId) > 0)) return false;
        if (Number(rec.deviceId) !== Number(cand.deviceId)) {
            // Allow a changed device id only when the same-named device sits
            // on the same persistent/named track and the parameter agrees.
            var sameDeviceName = rec.deviceName && cand.deviceName && String(rec.deviceName) === String(cand.deviceName);
            var sameTrack = (Number(rec.trackId) > 0 && Number(rec.trackId) === Number(cand.trackId)) || sameTrackName;
            if (!(sameDeviceName && sameTrack)) return false;
            if (rec.rel && cand.rel && String(rec.rel) !== String(cand.rel) && Number(rec.paramIndex) >= 0 && Number(cand.paramIndex) >= 0 && Number(rec.paramIndex) !== Number(cand.paramIndex)) return false;
            return true;
        }
        if (Number(rec.paramIndex) >= 0 && Number(cand.paramIndex) >= 0 && Number(rec.paramIndex) !== Number(cand.paramIndex)) return false;
    }
    if (rec.rel && cand.rel && String(rec.rel) !== String(cand.rel)) {
        // A device parameter may keep its device id while its chain path
        // changes; mixer parameters must keep their exact relative path.
        if (!(Number(rec.deviceId) > 0 && Number(cand.deviceId) > 0 && Number(rec.deviceId) === Number(cand.deviceId))) return false;
    }
    return true;
}

function findParamOnDevice(devicePath, rec) {
    if (!devicePath) return null;
    if (Number(rec.paramIndex) >= 0) {
        var c1 = metaFromPath(devicePath + " parameters " + rec.paramIndex);
        if (c1 && identityMatches(c1, rec)) return c1;
    }
    try {
        var dev = new LiveAPI(null, devicePath);
        if (!apiIsValid(dev)) return null;
        var count = dev.getcount("parameters");
        for (var i = 0; i < count; i++) {
            var c = metaFromPath(devicePath + " parameters " + i);
            if (c && identityMatches(c, rec)) return c;
        }
    } catch (e) {}
    return null;
}

function tryTrackRelative(trackPath, rec) {
    if (!trackPath) return null;
    if (rec.rel) {
        var c = metaFromPath(trackPath + " " + rec.rel);
        if (c && identityMatches(c, rec)) return c;
    }
    if (Number(rec.deviceId) > 0) {
        var d = apiFromId(rec.deviceId);
        if (d) {
            var c2 = findParamOnDevice(apiPath(d), rec);
            if (c2 && identityMatches(c2, rec)) return c2;
        }
    }
    if (rec.devRel && Number(rec.paramIndex) >= 0) {
        var c3 = metaFromPath(trackPath + " " + rec.devRel + " parameters " + rec.paramIndex);
        if (c3 && identityMatches(c3, rec)) return c3;
    }
    if (rec.deviceName) {
        try {
            var tr = new LiveAPI(null, trackPath);
            if (!apiIsValid(tr)) return null;
            var n = tr.getcount("devices");
            for (var i = 0; i < n; i++) {
                var dp = trackPath + " devices " + i;
                var da = apiFromPath(dp);
                if (da && apiString(da, "name") === rec.deviceName) {
                    var c4 = findParamOnDevice(dp, rec);
                    if (c4 && identityMatches(c4, rec)) return c4;
                }
            }
        } catch (e) {}
    }
    return null;
}

function searchByTrackName(rec) {
    if (!rec.trackName || !rec.rel) return null;
    try {
        var song = new LiveAPI(null, "live_set");
        if (!apiIsValid(song)) return null;
        var count = song.getcount("tracks");
        for (var i = 0; i < count; i++) {
            var tp = "live_set tracks " + i;
            var ta = apiFromPath(tp);
            if (ta && apiString(ta, "name") === rec.trackName) {
                var c = tryTrackRelative(tp, rec);
                if (c && identityMatches(c, rec)) return c;
            }
        }
        var rc = song.getcount("return_tracks");
        for (var j = 0; j < rc; j++) {
            var rp = "live_set return_tracks " + j;
            var ra = apiFromPath(rp);
            if (ra && apiString(ra, "name") === rec.trackName) {
                var c2 = tryTrackRelative(rp, rec);
                if (c2 && identityMatches(c2, rec)) return c2;
            }
        }
    } catch (e) {}
    return null;
}

function resolveRecord(rec) {
    if (!rec) return null;
    var cand = null;

    // 0./1. One LiveAPI lookup for the persistent id. If the path is
    // unchanged, reuse cached metadata directly; if it moved, read metadata
    // from the same API object instead of creating a second LiveAPI.
    if (Number(rec.id) > 0) {
        var idApi = apiFromId(rec.id);
        if (idApi) {
            var idPath = apiPath(idApi);
            if (idPath && String(idPath) === String(rec.path)) {
                return copyRecord(rec);
            }
            cand = metaFromApi(idApi, Number(rec.id), null);
            if (cand && identityMatches(cand, rec)) return cand;
        }
    }

    // 2. Saved path still resolves to the same object (identity checked).
    if (rec.path) {
        cand = metaFromPath(rec.path);
        if (cand && identityMatches(cand, rec)) return cand;
    }

    // 3. Track moved: follow the persistent track id, then the saved
    //    relative parameter path (or device id / name).
    if (Number(rec.trackId) > 0) {
        var t = apiFromId(rec.trackId);
        if (t) {
            cand = tryTrackRelative(apiPath(t), rec);
            if (cand && identityMatches(cand, rec)) return cand;
        }
    }

    // 4. Device moved within its track: follow the persistent device id.
    if (Number(rec.deviceId) > 0 && rec.rel) {
        var d = apiFromId(rec.deviceId);
        if (d) {
            var dp = apiPath(d);
            if (dp) {
                cand = metaFromPath(dp + " parameters " + rec.paramIndex);
                if (cand && identityMatches(cand, rec)) return cand;
                cand = findParamOnDevice(dp, rec);
                if (cand && identityMatches(cand, rec)) return cand;
            }
        }
    }

    // 5. Last resort: track/return-track name plus saved relative path.
    cand = searchByTrackName(rec);
    if (cand && identityMatches(cand, rec)) return cand;

    return null;
}

// --------------------------------------------------------- resolve timing

function attemptResolve(force) {
    if (!record) return false;
    // Fast id/path validation always runs first; full child metadata is
    // parsed only when the id is dead or the parameter path changed.
    var res = resolveRecord(record);
    if (!res) {
        lastEmittedId = 0; // ensure a later success re-emits even with same id
        clearDisplay();
        return false;
    }
    var changed = !sameRecord(record, res);
    var pathChanged = record.path !== res.path;
    record = res;
    if (pathChanged) {
        post("MapMod slot " + slotIndex + " relocated id=" + res.id +
            " trackId=" + res.trackId + " path=" + res.path + "\n");
    }
    if (changed) hubSet(record);
    var idChanged = lastEmittedId !== Number(res.id);
    applyDisplay(record, idChanged);
    if (idChanged) {
        lastObservedId = Number(res.id);
        setTargetId(Number(res.id));
        reassertRemote(res.id);
    } else if (force || pathChanged) {
        reassertRemote(res.id);
    }
    return true;
}

function retryTick() {
    if (!record) {
        cancelRetry();
        return;
    }
    if (attemptResolve()) {
        cancelRetry();
        return;
    }
    retryAttempts++;
    if (retryAttempts >= retryMaxAttempts) {
        clearLostMapping();
    }
}

function startRetry(attempts, interval) {
    if (!record) return;
    if (!retryTask) retryTask = new Task(retryTick, taskOwner);
    retryTask.cancel();
    restorePendingId = 0;
    retryMaxAttempts = Number(attempts) > 0 ? Number(attempts) : 20;
    retryAttempts = 0;
    retryTask.interval = Number(interval) > 0 ? Number(interval) : 500;
    retryTask.repeat(retryMaxAttempts);
    retryOn = true;
}

function cancelRetry() {
    if (retryTask) retryTask.cancel();
    restorePendingId = 0;
    retryOn = false;
}

function cancelPendingIO() {
    pendingMapId = 0;
    pendingObsId = -1;
    pendingRaw = null;
    if (mapTask) mapTask.cancel();
    if (obsTask) obsTask.cancel();
    if (rawTask) rawTask.cancel();
}

function stopAll() {
    if (trackTask) trackTask.cancel();
    cancelPendingIO();
    cancelRetry();
}
