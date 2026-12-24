// inlets and outlets
inlets = 2;
outlets = 1;

var max_string_length = 12;
var msg_formated = "";
var custom_label = "";

// Right inlet: "custom <label>" sets the label shown instead of the raw
// parameter name. "custom" (or custom with an empty argument) clears it.
function custom() {
    var a = arrayfromargs(arguments);
    custom_label = a.length ? a.join(" ") : "";
}

function text(msg) {
    if (custom_label.length > 0) {
        outlet(0, custom_label);
        return;
    }
    if (msg.length > max_string_length) {
        msg_formated = msg.substring(0, max_string_length - 3);
        outlet(0, msg_formated.concat("..."));
    } else {
        outlet(0, msg);
    }
}

function list() {
    var a = arrayfromargs(arguments);
    if (a.length && String(a[0]) === "text") {
        text(a.slice(1).join(" "));
    } else if (a.length && String(a[0]) === "custom") {
        custom_label = a.slice(1).join(" ");
    }
}
