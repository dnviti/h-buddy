#include "mqtt_discovery.h"

#include <cstdio>
#include <cstring>

#include "system.h"

namespace {
struct Entity {
    const char* platform;
    const char* key; // also the name of the value in the state message
    const char* name;
    const char* icon;
    const char* device_class;
    const char* unit;
    bool diagnostic;
    bool command; // can be written on <base>/<key>/set
};
constexpr Entity ENTITIES[] = {
    {"sensor", "state", "State", "mdi:speaker-message", nullptr, nullptr, false, false},
    {"number", "volume", "Volume", "mdi:volume-high", nullptr, "%", false, true},
    {"switch", "light", "Light", "mdi:led-on", nullptr, nullptr, false, true},
    {"switch", "microphones", "Microphones", "mdi:microphone", nullptr, nullptr, false, true}, // on = listens
    {"button", "restart", "Restart", nullptr, "restart", nullptr, true, true},
    {"sensor", "signal", "Wi-Fi signal", nullptr, "signal_strength", "dBm", true, false},
    {"sensor", "memory", "Free memory", "mdi:memory", nullptr, "kB", true, false},
    {"sensor", "temperature", "Chip temperature", nullptr, "temperature", "°C", true, false},
    {"sensor", "version", "Version", "mdi:tag", nullptr, nullptr, true, false},
    {"sensor", "update", "Last update", "mdi:update", nullptr, nullptr, true, false},
};
} // namespace

void mqtt_discovery(JsonObject d, const char* id, const char* base) {
    char t[96];
    JsonObject device = d["dev"].to<JsonObject>();
    device["ids"] = id;
    // The same MAC as the integration: Home Assistant makes a single device of them.
    device["cns"][0][0] = "mac";
    device["cns"][0][1] = system_mac().text;
    device["name"] = with_config([](const Config& c) { return JsonString(c.name); });
    device["mdl"] = BOARD_NAME;
    device["mf"] = "Home made";
    device["sw"] = system_version();
    const NetworkData r = network_data();
    snprintf(t, sizeof t, "http://%s/", r.ip);
    device["cu"] = t;
    d["o"]["name"] = "h-buddy";
    snprintf(t, sizeof t, "%s/available", base);
    d["avty_t"] = t;
    snprintf(t, sizeof t, "%s/state", base);
    d["stat_t"] = t;

    JsonObject components = d["cmps"].to<JsonObject>();
    for (const Entity& v : ENTITIES) {
        JsonObject o = components[v.key].to<JsonObject>();
        o["p"] = v.platform;
        o["name"] = v.name;
        snprintf(t, sizeof t, "%s_%s", id, v.key);
        o["uniq_id"] = t;
        if (v.icon) o["ic"] = v.icon;
        if (v.device_class) o["dev_cla"] = v.device_class;
        if (v.unit) o["unit_of_meas"] = v.unit;
        if (v.diagnostic) o["ent_cat"] = "diagnostic";
        if (strcmp(v.platform, "button")) {
            snprintf(t, sizeof t, "{{ value_json.%s }}", v.key);
            o["val_tpl"] = t;
        }
        if (v.command) {
            snprintf(t, sizeof t, "%s/%s/set", base, v.key);
            o["cmd_t"] = t;
        }
    }
    JsonObject button = components["button"].to<JsonObject>();
    button["p"] = "button";
    button["name"] = "Talk";
    button["ic"] = "mdi:gesture-tap-button";
    snprintf(t, sizeof t, "%s_button", id);
    button["uniq_id"] = t;
    snprintf(t, sizeof t, "%s/button/command", base);
    button["cmd_t"] = t;
    button["pl_prs"] = "PRESS";
    components["volume"]["min"] = 0;
    components["volume"]["max"] = 100;
}
