#include <cstdlib>
#include <cstring>
#include <ctime>
#include <iterator>

#include "assistant.h"
#if CONFIG_HB_BLUETOOTH
#include "bluetooth.h"
#endif
#include "esp_timer.h"
#include "internal.h"
#include "system.h"

esp_err_t api_status(httpd_req_t* r) {
    JsonDocument d;
    const Session* s = session_of(r);
    const NetworkData network = network_data();
    const AssistantData a = assistant_data();
    const MqttData q = mqtt_data();
    const VoiceMetrics v = voice_metrics();
    const Metrics m = metrics();
    const auto [name, volume] = with_config([](const Config& c) { return std::pair(JsonString(c.name), c.volume); });

    d["name"] = name;
    d["model"] = BOARD_NAME;
    d["version"] = system_version();
    d["state"] = state_name(state_current());
    d["error"] = in_recovery() ? "Too many crashes in a row: only network, page and update are active." : nullptr;
    d["setup"] = !access_is_set();
    d["csrf"] = s ? s->csrf : csrf_setup(); // without a session this is reached only during setup
    d["uptime_s"] = esp_timer_get_time() / 1000000;
    d["time"] = clock_ready() ? time(nullptr) : 0;

    JsonObject o = d["network"].to<JsonObject>();
    o["connected"] = network.connected;
    o["ssid"] = network.ssid;
    o["ip"] = network.ip;
    o["rssi"] = network.rssi;
    o["mac"] = network.mac;
    o["hostname"] = network.hostname;
    o["error"] = network.error;

    o = d["assistant"].to<JsonObject>();
    o["connected"] = a.connected;
    o["paired"] = a.paired;
    if (a.latency_ms >= 0) o["latency_ms"] = a.latency_ms;
    else o["latency_ms"] = nullptr;
    o["error"] = a.error[0] ? a.error : nullptr;

    o = d["mqtt"].to<JsonObject>();
    o["enabled"] = q.enabled;
    o["connected"] = q.connected;
    o["error"] = q.error[0] ? q.error : nullptr;

    o = d["audio"].to<JsonObject>();
    o["volume"] = volume;
    o["muted"] = v.muted;
    o["realtime"] = v.realtime;
    JsonArray mics = o["microphones"].to<JsonArray>();
    JsonArray positions = o["positions"].to<JsonArray>(), used = o["used"].to<JsonArray>();
    for (size_t i = 0; i < v.mic_count && i < std::size(geometry::MICROPHONES_MM); i++) {
        mics.add(v.mics[i]);
        used.add(v.used[i]);
        JsonArray p = positions.add<JsonArray>();
        p.add(geometry::MICROPHONES_MM[i][0]);
        p.add(geometry::MICROPHONES_MM[i][1]);
    }

    const MusicData music = music_data();
    o = d["music"].to<JsonObject>();
    o["state"] = music.state;
    o["title"] = music.title;
    o["artist"] = music.artist;
    o["output"] = "speakers";
#if CONFIG_HB_BLUETOOTH
    const BluetoothData b = bluetooth_data();
    if (b.connected && with_config([](const Config& c) { return !strcmp(c.music_output, "bluetooth"); })) o["output"] = "bluetooth";
    JsonObject t = d["bluetooth"].to<JsonObject>();
    t["available"] = true;
    t["connected"] = b.connected;
    t["name"] = b.name[0] ? b.name : nullptr;
    t["error"] = b.error[0] ? b.error : nullptr;
    if (b.latency_ms >= 0) t["latency_ms"] = b.latency_ms;
    else t["latency_ms"] = nullptr;
#endif
    o["ducked"] = music.ducked;

    o = d["memory"].to<JsonObject>();
    o["free"] = m.free;
    o["minimum"] = m.minimum;
    o["block"] = m.block;
    d["temperature_c"] = static_cast<int>(m.temperature_c * 10) / 10.0f;
    for (int i = 0; i < 2; i++) {
        if (m.cpu[i] >= 0) d["cpu"][i] = m.cpu[i];
        else d["cpu"][i] = nullptr;
    }
    d["restart"]["reason"] = restart_reason();
    d["restart"]["count"] = restart_count();
    d["update"]["on_trial"] = ota_on_trial();
    d["update"]["rolled_back"] = ota_rolled_back();
    d["update"]["models"] = models_updatable();
    return respond_json(r, d);
}

// ESP-IDF line: "I (12345) module: text". One line at a time, without keeping everything in memory.
static void line_to_json(void* arg, const char* t, size_t n) {
    auto& output = *static_cast<std::pair<ChunkedWriter*, bool>*>(arg);
    JsonDocument d;
    const char* end = t + n;
    const char* colon = static_cast<const char*>(memmem(t, n, ": ", 2));
    if (n > 5 && t[1] == ' ' && t[2] == '(' && colon) {
        char* after;
        const long ms = strtol(t + 3, &after, 10);
        d["s"] = ms / 1000.0;
        d["level"] = JsonString(t, 1);
        if (after + 2 < colon) d["module"] = JsonString(after + 2, colon - after - 2);
        d["text"] = JsonString(colon + 2, end - colon - 2);
    } else {
        d["s"] = nullptr;
        d["level"] = "I";
        d["module"] = "";
        d["text"] = JsonString(t, n);
    }
    if (output.second) output.first->write(',');
    output.second = true;
    serializeJson(d, *output.first);
}

esp_err_t api_log(httpd_req_t* r) {
    httpd_resp_set_type(r, "application/json");
    ChunkedWriter s(r);
    std::pair<ChunkedWriter*, bool> output{&s, false};
    static constexpr char BEGIN[] = "{\"lines\":[", END[] = "]}";
    s.write(reinterpret_cast<const uint8_t*>(BEGIN), sizeof BEGIN - 1);
    log_read(line_to_json, &output);
    s.write(reinterpret_cast<const uint8_t*>(END), sizeof END - 1);
    return s.finish();
}

esp_err_t api_diagnostics(httpd_req_t* r) {
    JsonDocument d;
    diagnostics_to_json(d.to<JsonObject>());
    const AssistantData a = assistant_data();
    d["assistant"]["connected"] = a.connected;
    d["assistant"]["paired"] = a.paired;
    d["assistant"]["error"] = a.error;
    const VoiceMetrics v = voice_metrics();
    d["voice"]["dropped"] = v.dropped;
    d["voice"]["muted"] = v.muted;
    d["voice"]["realtime"] = v.realtime;
    d["voice"]["load"][0] = v.load[0];
    d["voice"]["load"][1] = v.load[1];
    httpd_resp_set_hdr(r, "Content-Disposition", "attachment; filename=\"h-buddy-diagnostics.json\"");
    return respond_json(r, d);
}
