#include "assistente.h"
#if CONFIG_ALTO_BLUETOOTH
#include "bluetooth.h"
#endif
#include "esp_log.h"
#include "prove.h"
#include "sistema.h"
#include "web.h"

static void avvia_voce() {
    const esp_err_t e = voce_avvia(config_voce());
    if (e != ESP_OK) {
        // Senza voce restano pagina, aggiornamento e domande scritte. Un firmware in prova così non viene confermato.
        ESP_LOGE("avvio", "voce non avviata: %s", esp_err_to_name(e));
        return;
    }
    ESP_ERROR_CHECK(esp_event_handler_register(
        EVENTI_ALTO, static_cast<int32_t>(EventoAlto::Configurazione),
        [](void*, esp_event_base_t, int32_t, void*) { voce_configura(config_voce()); }, nullptr));
    salute_moduli_pronti();
}

extern "C" void app_main() {
    sistema_avvia();
    if (!in_recupero()) {
        avvia_voce(); // prima della rete sicura: chiede il blocco di memoria più grande
        assistente_avvia();
#if CONFIG_ALTO_BLUETOOTH
        if (const esp_err_t e = bluetooth_avvia(); e != ESP_OK) ESP_LOGE("avvio", "senza Bluetooth: %s", esp_err_to_name(e));
#endif
    }
    ESP_ERROR_CHECK(web_avvia());
#if CONFIG_ALTO_PROVE
    prove_avvia();
#endif
}
