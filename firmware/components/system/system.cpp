#include "system.h"

#include <cstdio>
#include <cstdlib>
#include <ctime>

#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif_sntp.h"
#include "esp_pm.h"
#include "esp_task_wdt.h"
#include "metrics.h"
#include "nvs_flash.h"

static const char* TAG = "system";

const char* system_version() { return esp_app_get_description()->version; }

Mac system_mac() {
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    Mac t;
    snprintf(t.text, sizeof t.text, "%02x:%02x:%02x:%02x:%02x:%02x", m[0], m[1], m[2], m[3], m[4], m[5]);
    return t;
}

void clock_start() {
    setenv("TZ", "CET-1CEST,M3.5.0,M10.5.0/3", 1);
    tzset();
    esp_sntp_config_t c = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(2, ESP_SNTP_SERVER_LIST("it.pool.ntp.org", "time.google.com"));
    const esp_err_t e = esp_netif_sntp_init(&c);
    if (e != ESP_OK) ESP_LOGE(TAG, "clock: %s", esp_err_to_name(e));
}

bool clock_ready() { return time(nullptr) > 1767225600; } // 1/1/2026

static void task(void*) {
    esp_task_wdt_add(nullptr);
    TickType_t wake_time = xTaskGetTickCount();
    for (;;) {
        esp_task_wdt_reset();
        network_loop();
        button_loop();
        light_loop();
        metrics_loop();
        health_loop();
        mqtt_loop();
        vTaskDelayUntil(&wake_time, pdMS_TO_TICKS(20));
    }
}

static void nvs_start() {
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_LOGE(TAG, "settings memory unreadable (%s): starting from scratch", esp_err_to_name(e));
        ESP_ERROR_CHECK(nvs_flash_erase());
        e = nvs_flash_init();
    }
    ESP_ERROR_CHECK(e);
}

void system_start() {
    log_start();
    nvs_start();
    health_start();
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(config_load());
    // 80 MHz when idle, 240 when needed. No light sleep: it would stop I2S and the wake word.
    const esp_pm_config_t power{.max_freq_mhz = 240, .min_freq_mhz = 80, .light_sleep_enable = false};
    if (const esp_err_t e = esp_pm_configure(&power); e != ESP_OK) ESP_LOGW(TAG, "dynamic frequency: %s", esp_err_to_name(e));
    light_start();
    button_start();
    ESP_ERROR_CHECK(network_start());
    clock_start();
    if (!in_recovery()) mqtt_start();
    xTaskCreatePinnedToCore(task, "system", 4096, nullptr, 6, nullptr, CORE_NETWORK);
}
