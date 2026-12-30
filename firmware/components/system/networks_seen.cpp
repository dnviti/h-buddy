#include <atomic>
#include <cstring>

#include "esp_timer.h"
#include "esp_wifi.h"
#include "portal.h"
#include "system.h"

namespace {
struct SeenNetwork {
    char ssid[33];
    int8_t rssi;
    bool secured;
};
constexpr size_t MAX_COUNT = 20;
constexpr int64_t STALE_US = 20 * 1000000LL;
SeenNetwork* s_networks; // exists only after the first scan
size_t s_count;
int64_t s_when;
std::atomic<bool> s_in_progress{false};

SemaphoreHandle_t lock() {
    static StaticSemaphore_t storage;
    static SemaphoreHandle_t m = xSemaphoreCreateMutexStatic(&storage);
    return m;
}

void add_network(const wifi_ap_record_t& r) {
    const char* name = reinterpret_cast<const char*>(r.ssid);
    if (!name[0]) return;
    for (size_t i = 0; i < s_count; i++)
        if (!strcmp(s_networks[i].ssid, name)) return; // already present with a better signal: they arrive in order of signal
    if (s_count == MAX_COUNT) return;
    SeenNetwork& n = s_networks[s_count++];
    strlcpy(n.ssid, name, sizeof n.ssid);
    n.rssi = r.rssi;
    n.secured = r.authmode != WIFI_AUTH_OPEN;
}
} // namespace

bool network_scan_in_progress() { return s_in_progress; }

void network_scan_done() {
    Lock b(lock());
    if (!s_networks) s_networks = static_cast<SeenNetwork*>(calloc(MAX_COUNT, sizeof(SeenNetwork)));
    if (s_networks) {
        s_count = 0;
        wifi_ap_record_t r;
        while (esp_wifi_scan_get_ap_record(&r) == ESP_OK) add_network(r);
    }
    esp_wifi_clear_ap_list();
    s_when = esp_timer_get_time();
    s_in_progress = false;
}

void networks_to_json(JsonObject output) {
    Lock b(lock());
    if (!s_in_progress && (!s_when || esp_timer_get_time() - s_when > STALE_US)) {
        s_in_progress = true;
        wifi_scan_config_t c{};
        c.scan_time.active.min = 60;
        c.scan_time.active.max = 120;
        c.home_chan_dwell_time = 60; // between one channel and the next it goes back to whoever is connected to the portal
        if (esp_wifi_scan_start(&c, false) != ESP_OK) {
            s_in_progress = false; // it is trying a connection: the page asks again shortly
            output["in_progress"] = true;
            output["networks"].to<JsonArray>();
            return;
        }
    }
    output["in_progress"] = s_in_progress.load();
    JsonArray networks = output["networks"].to<JsonArray>();
    for (size_t i = 0; i < s_count; i++) {
        JsonObject r = networks.add<JsonObject>();
        r["ssid"] = s_networks[i].ssid;
        r["rssi"] = s_networks[i].rssi;
        r["secured"] = s_networks[i].secured;
    }
}
