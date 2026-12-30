#include "sistema.h"

#include <cstdio>
#include <cstdlib>
#include <ctime>

#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif_sntp.h"
#include "esp_pm.h"
#include "esp_task_wdt.h"
#include "misure.h"
#include "nvs_flash.h"

static const char* TAG = "sistema";

const char* sistema_versione() { return esp_app_get_description()->version; }

Mac sistema_mac() {
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    Mac t;
    snprintf(t.testo, sizeof t.testo, "%02x:%02x:%02x:%02x:%02x:%02x", m[0], m[1], m[2], m[3], m[4], m[5]);
    return t;
}

void orologio_avvia() {
    setenv("TZ", "CET-1CEST,M3.5.0,M10.5.0/3", 1);
    tzset();
    esp_sntp_config_t c = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(2, ESP_SNTP_SERVER_LIST("it.pool.ntp.org", "time.google.com"));
    const esp_err_t e = esp_netif_sntp_init(&c);
    if (e != ESP_OK) ESP_LOGE(TAG, "orologio: %s", esp_err_to_name(e));
}

bool orologio_pronto() { return time(nullptr) > 1767225600; } // 1/1/2026

static void compito(void*) {
    esp_task_wdt_add(nullptr);
    TickType_t giro = xTaskGetTickCount();
    for (;;) {
        esp_task_wdt_reset();
        rete_ciclo();
        tasto_ciclo();
        luce_ciclo();
        misure_ciclo();
        salute_ciclo();
        mqtt_ciclo();
        vTaskDelayUntil(&giro, pdMS_TO_TICKS(20));
    }
}

static void memoria_nvs() {
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_LOGE(TAG, "memoria delle impostazioni illeggibile (%s): riparto da zero", esp_err_to_name(e));
        ESP_ERROR_CHECK(nvs_flash_erase());
        e = nvs_flash_init();
    }
    ESP_ERROR_CHECK(e);
}

void sistema_avvia() {
    registro_avvia();
    memoria_nvs();
    salute_avvio();
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(config_carica());
    // 80 MHz a riposo, 240 quando serve. Niente sonno leggero: fermerebbe I2S e la parola di attivazione.
    const esp_pm_config_t energia{.max_freq_mhz = 240, .min_freq_mhz = 80, .light_sleep_enable = false};
    if (const esp_err_t e = esp_pm_configure(&energia); e != ESP_OK) ESP_LOGW(TAG, "frequenza dinamica: %s", esp_err_to_name(e));
    luce_avvia();
    tasto_avvia();
    ESP_ERROR_CHECK(rete_avvia());
    orologio_avvia();
    if (!in_recupero()) mqtt_avvia();
    xTaskCreatePinnedToCore(compito, "sistema", 4096, nullptr, 6, nullptr, CORE_RETE);
}
