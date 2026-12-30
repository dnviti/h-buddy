// Optional MQTT. The texts of questions and answers never pass through here.
#include <atomic>
#include <cstdlib>
#include <cstring>

#include "button_press.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_timer.h"
#include "mqtt_client.h"
#include "mqtt_discovery.h"
#include "system.h"

static const char* TAG = "mqtt";

namespace {
constexpr int64_t INTERVAL = 30 * 1000000LL;
struct Settings {
    bool enabled;
    char address[65], user[33], password[65], prefix[33];
    uint16_t port;
    char name[33];
    bool operator==(const Settings&) const = default;
} s_in_use;
esp_mqtt_client_handle_t s_client;
bool s_muted_published = false; // the last one published
char s_id[24], s_base[48], s_lwt[64];
std::atomic<bool> s_connected{false}, s_to_announce{false}, s_to_publish{false}, s_new_config{false}, s_enabled{false};
std::atomic<const char*> s_error{""};

void copy_settings(Settings& i) {
    i = Settings{};
    with_config([&](const Config& c) {
        i.enabled = c.mqtt_enabled;
        strcpy(i.address, c.mqtt_address);
        strcpy(i.user, c.mqtt_user);
        strcpy(i.password, c.mqtt_password);
        strcpy(i.prefix, c.mqtt_prefix);
        i.port = c.mqtt_port;
        strcpy(i.name, c.name);
        return 0;
    });
}

void command(const char* topic, const char* value) {
    if (!strcmp(topic, "microphones")) { // only the two right values: a malformed message must not turn on the microphones
        if (!strcmp(value, "ON")) mute_set(false, "mqtt");
        else if (!strcmp(value, "OFF")) mute_set(true, "mqtt");
        s_to_publish = true; // even if nothing changed: the switch must go back to the truth
        return;
    }
    Config c = with_config([](const Config& x) { return x; });
    if (!strcmp(topic, "volume")) {
        char* end;
        const long v = strtol(value, &end, 10);
        if (end == value || v < 0 || v > 100) return;
        c.volume = v;
    } else if (!strcmp(topic, "light")) c.light_enabled = !strcmp(value, "ON");
    else {
        if (!strcmp(topic, "restart")) restart_in(500, "requested");
        return;
    }
    config_save(c);
}

void button(const char* value) {
    if (strcmp(value, "PRESS")) return;
    char t[64];
    snprintf(t, sizeof t, "%s/button/result", s_base);
    esp_mqtt_client_enqueue(s_client, t, result_name(button_press(ButtonOrigin::Mqtt)), 0, 0, 0, true);
}

void message(const esp_mqtt_event_t& e) {
    // Messages retained by the server are ignored: they are old orders. They arrive whole: the longest is a few bytes.
    char topic[80], value[16];
    if (e.retain || e.current_data_offset || e.data_len != e.total_data_len) return;
    if (e.topic_len >= static_cast<int>(sizeof topic) || e.data_len >= static_cast<int>(sizeof value)) return;
    memcpy(topic, e.topic, e.topic_len);
    topic[e.topic_len] = 0;
    memcpy(value, e.data, e.data_len);
    value[e.data_len] = 0;
    const size_t n = strlen(s_base);
    if (strncmp(topic, s_base, n) || topic[n] != '/') return;
    char* name = topic + n + 1;
    char* end = strchr(name, '/');
    if (!end) return;
    *end++ = 0;
    if (!strcmp(name, "button") && !strcmp(end, "command")) button(value);
    else if (!strcmp(end, "set")) command(name, value);
}

void on_event(void*, esp_event_base_t, int32_t id, void* data) {
    const auto& e = *static_cast<esp_mqtt_event_t*>(data);
    switch (id) {
    case MQTT_EVENT_CONNECTED: {
        char t[64];
        snprintf(t, sizeof t, "%s/+/set", s_base);
        esp_mqtt_client_subscribe(s_client, t, 0);
        snprintf(t, sizeof t, "%s/button/command", s_base);
        esp_mqtt_client_subscribe(s_client, t, 0);
        esp_mqtt_client_publish(s_client, s_lwt, "online", 0, 1, 1);
        s_error = "";
        s_connected = s_to_announce = s_to_publish = true;
        ESP_LOGI(TAG, "connected");
        break;
    }
    case MQTT_EVENT_DISCONNECTED:
        s_connected = false;
        if (!*s_error.load()) s_error = "The server cannot be reached.";
        break;
    case MQTT_EVENT_ERROR:
        if (e.error_handle->error_type == MQTT_ERROR_TYPE_CONNECTION_REFUSED) s_error = "User or password refused.";
        else s_error = "The server cannot be reached.";
        break;
    case MQTT_EVENT_DATA: message(e); break;
    default: break;
    }
}

void stop() {
    if (!s_client) return;
    if (s_connected) esp_mqtt_client_publish(s_client, s_lwt, "offline", 0, 0, 1);
    esp_mqtt_client_stop(s_client);
    esp_mqtt_client_destroy(s_client);
    s_client = nullptr;
    s_connected = false;
}

void start(const Settings& i) {
    s_error = "";
    if (!i.enabled) return;
    esp_mqtt_client_config_t c{};
    c.broker.address.hostname = i.address;
    c.broker.address.port = i.port;
    c.broker.address.transport = MQTT_TRANSPORT_OVER_TCP;
    c.credentials.client_id = s_id;
    if (i.user[0]) c.credentials.username = i.user;
    if (i.password[0]) c.credentials.authentication.password = i.password;
    c.session.last_will.topic = s_lwt;
    c.session.last_will.msg = "offline";
    c.session.last_will.qos = 1;
    c.session.last_will.retain = 1;
    c.session.keepalive = 60;
    c.network.reconnect_timeout_ms = 15000;
    c.network.timeout_ms = 4000;
    c.task.stack_size = 5120;
    c.buffer.size = 512;
    c.buffer.out_size = 1024;
    c.outbox.limit = 8192;
    s_client = esp_mqtt_client_init(&c);
    if (!s_client) {
        s_error = "Not enough memory.";
        return;
    }
    esp_mqtt_client_register_event(s_client, MQTT_EVENT_ANY, on_event, nullptr);
    esp_mqtt_client_start(s_client);
}

void send_json(const char* topic, const JsonDocument& d, bool retain) {
    const size_t n = measureJson(d) + 1;
    auto* t = static_cast<char*>(malloc(n));
    if (!t) return;
    serializeJson(d, t, n);
    esp_mqtt_client_enqueue(s_client, topic, t, n - 1, 0, retain, true);
    free(t);
}

void announce() {
    JsonDocument d;
    mqtt_discovery(d.to<JsonObject>(), s_id, s_base);
    char t[96];
    snprintf(t, sizeof t, "%s/device/%s/config", s_in_use.prefix, s_id);
    send_json(t, d, true);
}

void publish() {
    const Metrics m = metrics();
    JsonDocument d;
    d["state"] = state_name(state_current());
    with_config([&](const Config& c) {
        d["volume"] = c.volume;
        d["light"] = c.light_enabled ? "ON" : "OFF";
        return 0;
    });
    d["microphones"] = s_muted_published ? "OFF" : "ON";
    d["signal"] = network_data().rssi;
    d["memory"] = m.free / 1024;
    d["temperature"] = static_cast<int>(m.temperature_c);
    d["version"] = system_version();
    d["update"] = ota_on_trial() ? "on trial" : ota_rolled_back() ? "rolled back" : "confirmed";
    char t[64];
    snprintf(t, sizeof t, "%s/state", s_base);
    send_json(t, d, true);
}
} // namespace

void mqtt_start() {
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    snprintf(s_id, sizeof s_id, "hb-%02x%02x%02x%02x%02x%02x", m[0], m[1], m[2], m[3], m[4], m[5]);
    snprintf(s_base, sizeof s_base, "h-buddy/%s", s_id + strlen("hb-"));
    snprintf(s_lwt, sizeof s_lwt, "%s/available", s_base);
    s_new_config = true;
    ESP_ERROR_CHECK(esp_event_handler_register(
        HB_EVENTS, ESP_EVENT_ANY_ID,
        [](void*, esp_event_base_t, int32_t id, void*) {
            if (id == static_cast<int32_t>(HbEvent::Config)) s_new_config = true;
            if (id == static_cast<int32_t>(HbEvent::State)) s_to_publish = true;
        },
        nullptr));
}

void mqtt_loop() {
    static int64_t last = 0;
    if (!s_id[0]) return; // not started in recovery
    if (s_new_config && network_data().connected) {
        s_new_config = false;
        Settings next;
        copy_settings(next);
        if (!(next == s_in_use)) {
            stop();
            s_in_use = next; // the client keeps pointers to these texts
            s_enabled = next.enabled;
            start(s_in_use);
        }
        s_to_publish = true;
    }
    if (!s_connected) return;
    if (s_to_announce.exchange(false)) announce();
    if (const bool muted = voice_metrics().muted; muted != s_muted_published) {
        s_muted_published = muted;
        s_to_publish = true;
    }
    const int64_t now = esp_timer_get_time();
    if (s_to_publish.exchange(false) || now - last > INTERVAL) {
        last = now;
        publish();
    }
}

MqttData mqtt_data() {
    MqttData d{s_enabled, s_connected, {}};
    strlcpy(d.error, s_error.load(), sizeof d.error);
    return d;
}
