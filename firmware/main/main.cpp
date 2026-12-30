#include "assistant.h"
#if CONFIG_HB_BLUETOOTH
#include "bluetooth.h"
#endif
#include "bench.h"
#include "esp_log.h"
#include "system.h"
#include "web.h"

static void start_voice() {
    const esp_err_t e = voice_start(config_voice());
    if (e != ESP_OK) {
        // Without voice the page, the update and written questions remain. A firmware on trial is not confirmed like this.
        ESP_LOGE("boot", "voice not started: %s", esp_err_to_name(e));
        return;
    }
    ESP_ERROR_CHECK(esp_event_handler_register(
        HB_EVENTS, static_cast<int32_t>(HbEvent::Config),
        [](void*, esp_event_base_t, int32_t, void*) { voice_configure(config_voice()); }, nullptr));
    health_modules_ready();
}

extern "C" void app_main() {
    system_start();
    if (!in_recovery()) {
        start_voice(); // before the secure network: it asks for the largest block of memory
        assistant_start();
#if CONFIG_HB_BLUETOOTH
        if (const esp_err_t e = bluetooth_start(); e != ESP_OK) ESP_LOGE("boot", "without Bluetooth: %s", esp_err_to_name(e));
#endif
    }
    ESP_ERROR_CHECK(web_start());
#if CONFIG_HB_TESTS
    bench_start();
#endif
}
