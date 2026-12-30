// Every field has its own NVS key: a new field takes its default value without migrations.
#include <cstring>
#include <memory>

#include "esp_log.h"
#include "esp_mac.h"
#include "nvs.h"
#include "system.h"

static const char* TAG = "config";
static constexpr const char* NAMESPACE = "hb";
// To be raised only when the meaning of an already saved value changes; in that case a migration step is added in check_version().
static constexpr uint8_t VERSION = 1;

SemaphoreHandle_t g_config_lock;
Config g_config;

static esp_err_t load(nvs_handle_t h, const Field& f, uint8_t* p) {
    switch (f.type) {
    case Type::YesNo:
    case Type::Number8: {
        uint8_t v;
        const esp_err_t e = nvs_get_u8(h, f.key, &v);
        if (e == ESP_OK && v >= f.min && v <= f.max) *p = v;
        return e;
    }
    case Type::Number16: {
        uint16_t v;
        const esp_err_t e = nvs_get_u16(h, f.key, &v);
        if (e == ESP_OK && v >= f.min && v <= f.max) memcpy(p, &v, sizeof v);
        return e;
    }
    case Type::Text: {
        size_t n = f.max;
        return nvs_get_str(h, f.key, reinterpret_cast<char*>(p), &n);
    }
    }
    return ESP_ERR_INVALID_ARG;
}

static esp_err_t store(nvs_handle_t h, const Field& f, const uint8_t* p) {
    if (f.type == Type::Text) return nvs_set_str(h, f.key, reinterpret_cast<const char*>(p));
    if (f.type != Type::Number16) return nvs_set_u8(h, f.key, *p);
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return nvs_set_u16(h, f.key, v);
}

static esp_err_t check_version(nvs_handle_t h) {
    uint8_t saved = 0;
    nvs_get_u8(h, "version", &saved);
    if (saved == VERSION) return ESP_OK;
    // An older firmware, after an automatic rollback, reads the fields it knows and leaves the others alone.
    if (saved > VERSION) {
        ESP_LOGW(TAG, "configuration written by a newer firmware (%u)", saved);
        return ESP_OK;
    }
    const esp_err_t e = nvs_set_u8(h, "version", VERSION);
    return e == ESP_OK ? nvs_commit(h) : e;
}

esp_err_t config_load() {
    g_config_lock = xSemaphoreCreateMutex();
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    config_defaults(g_config, mac);

    nvs_handle_t h;
    esp_err_t e = nvs_open(NAMESPACE, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = check_version(h);
    for (size_t i = 0; i < FIELD_COUNT; i++) {
        const esp_err_t err = load(h, FIELDS[i], reinterpret_cast<uint8_t*>(&g_config) + FIELDS[i].position);
        if (err != ESP_OK && err != ESP_ERR_NVS_NOT_FOUND) ESP_LOGW(TAG, "%s: %s", FIELDS[i].key, esp_err_to_name(err));
    }
    nvs_close(h);
    return e;
}

esp_err_t config_save(const Config& next) {
    {
        Lock b(g_config_lock);
        if (next == g_config) return ESP_OK;
        nvs_handle_t h;
        esp_err_t e = nvs_open(NAMESPACE, NVS_READWRITE, &h);
        if (e != ESP_OK) return e;
        const auto* before = reinterpret_cast<const uint8_t*>(&g_config);
        const auto* after = reinterpret_cast<const uint8_t*>(&next);
        for (size_t i = 0; i < FIELD_COUNT && e == ESP_OK; i++) {
            const Field& f = FIELDS[i];
            const size_t n = f.type == Type::Text ? f.max : f.type == Type::Number16 ? 2 : 1;
            if (memcmp(before + f.position, after + f.position, n)) e = store(h, f, after + f.position);
        }
        if (e == ESP_OK) e = nvs_commit(h);
        nvs_close(h);
        if (e != ESP_OK) {
            ESP_LOGE(TAG, "saving: %s", esp_err_to_name(e));
            return e;
        }
        g_config = next;
    }
    event_post(HbEvent::Config);
    return ESP_OK;
}

VoiceConfig config_voice() {
    return with_config([](const Config& c) {
        VoiceConfig v{};
        v.volume = c.volume;
        v.max_volume = c.max_volume;
        v.gain_db = c.gain_db;
        v.sounds = c.sounds;
        v.wake_word_enabled = c.wake_word_enabled;
        v.sensitivity = c.sensitivity;
        v.music_during_dialogue = c.music_during_dialogue;
        v.music_volume = 100;
        v.interruptible = c.interruptible;
        v.muted = c.muted;
        v.mics_used = c.mics_used;
        v.mic_clock_reduced = c.mic_clock_reduced;
        v.processing = c.processing[0] == 'f' ? 1 : c.processing[0] == 's' ? 2 : 0;
        strlcpy(v.model, c.model, sizeof v.model);
        return v;
    });
}

esp_err_t config_erase() {
    // Erases the whole namespace: the assistant key and the page password are here too.
    nvs_handle_t h;
    esp_err_t e = nvs_open(NAMESPACE, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_erase_all(h);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}
