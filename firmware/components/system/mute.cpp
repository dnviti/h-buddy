// Mute from software: stops the microphone clock. It is a firmware command, not an electrical disconnection.
#include "esp_log.h"
#include "system.h"

static bool save(bool enabled) {
    Config c = with_config([](const Config& x) { return x; });
    c.muted = enabled;
    return config_save(c) == ESP_OK;
}

bool mute_set(bool enabled, const char* origin) {
    static SemaphoreHandle_t lock = xSemaphoreCreateMutex(); // two opposite commands together: the last one wins, completely
    Lock b(lock);
    // If power fails halfway, after the restart the microphones must stay off: save before turning off and after turning back on.
    bool saved = !enabled || save(true);
    voice_mute(enabled);
    for (int i = 0; i < 150 && voice_metrics().muted != enabled; i++) vTaskDelay(pdMS_TO_TICKS(10));
    const bool done = voice_metrics().muted == enabled;
    if (!enabled && done) saved = save(false);
    ESP_LOGI("mute", "from %s: microphones %s%s%s", origin, enabled ? "off" : "on", done ? "" : ", NOT confirmed", saved ? "" : ", NOT saved");
    return done && saved;
}
