// Board services used by "web", "assistant" and "main".
#pragma once

#include <cstddef>
#include <cstdint>

#include "common.h"
#include "config.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

// ---- scoped lock
class Lock {
public:
    explicit Lock(SemaphoreHandle_t m) : m_(m) { xSemaphoreTake(m_, portMAX_DELAY); }
    ~Lock() { xSemaphoreGive(m_); }
    Lock(const Lock&) = delete;
    Lock& operator=(const Lock&) = delete;

private:
    SemaphoreHandle_t m_;
};

// ---- configuration (config_nvs.cpp)
extern SemaphoreHandle_t g_config_lock;
extern Config g_config; // only inside with_config()
template <class F> auto with_config(F f) {
    Lock b(g_config_lock);
    return f(static_cast<const Config&>(g_config));
}
esp_err_t config_load();
esp_err_t config_save(const Config& next); // writes only what changes and sends HbEvent::Config
VoiceConfig config_voice();
esp_err_t config_erase(); // factory reset: password and pairing included

// ---- page password (access.cpp)
bool access_is_set();
bool access_verify(const char* password); // slow on purpose: PBKDF2
esp_err_t access_set(const char* password);

// ---- identity (system.cpp): the MAC identifies the board, it does not authenticate it
struct Mac {
    char text[18]; // "aa:bb:cc:dd:ee:ff"
};
Mac system_mac();

// ---- network (network.cpp, portal.cpp, networks_seen.cpp)
struct NetworkData {
    bool connected;
    bool portal; // access point on
    char ssid[33];
    char ip[16];
    int8_t rssi;
    char mac[18];
    char hostname[33];
    const char* error; // nullptr, "password", "not_found", "address"
};
esp_err_t network_start();
void network_loop(); // from the "system" task
NetworkData network_data();
void networks_to_json(JsonObject output); // also starts a scan, if the last one is old

// ---- clock
void clock_start();
bool clock_ready();

// ---- boots, health, recovery (health.cpp)
void health_start(); // first of all: counts the restarts and decides on recovery
bool in_recovery();
const char* restart_reason();
uint32_t restart_count();
void restart_in(uint32_t ms, const char* reason); // "requested" | "update" | "factory_reset"
void health_loop();
void health_web_ready();     // heartbeat of the web server, every few seconds
void health_modules_ready(); // all modules started: needed to confirm a new firmware
struct Metrics {
    uint32_t free, minimum, block;
    int8_t cpu[2]; // -1 if not measured
    float temperature_c;
};
Metrics metrics();

// ---- update (ota.cpp)
esp_err_t ota_begin(size_t size, const char** message);
esp_err_t ota_write(const uint8_t* data, size_t n, const char** message);
esp_err_t ota_finish(const char** message); // then the board restarts by itself
void ota_cancel();
bool ota_on_trial();
bool ota_rolled_back(); // the last firmware loaded is not the one in use

// ---- voice models (models.cpp): same rules
bool models_updatable();
esp_err_t models_begin(size_t size, const char** message);
esp_err_t models_write(const uint8_t* data, size_t n, const char** message);
esp_err_t models_finish(const char** message);
void models_cancel();

// ---- circular log, survives restarts without power loss (log.cpp)
void log_start();
// Calls `line` for every line, oldest first; the text is valid only during the call.
void log_read(void (*line)(void* arg, const char* text, size_t n), void* arg);

// ---- diagnostics
void diagnostics_to_json(JsonObject output); // without secrets

// ---- microphone mute (mute.cpp): stays after a restart. True only if done and saved; the state is voice_metrics().muted
bool mute_set(bool enabled, const char* origin);

// ---- light, button, mqtt
void light_start();
void light_loop();
void light_identify();
void light_test(uint8_t r, uint8_t g, uint8_t b, uint32_t ms); // fixed colour, for the test bench
void button_start();
void button_loop();
void mqtt_start();
void mqtt_loop();
struct MqttData {
    bool enabled, connected;
    char error[48]; // empty if all is well
};
MqttData mqtt_data();

// ---- start of everything
void system_start();
const char* system_version();
