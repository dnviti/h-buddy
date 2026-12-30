// Muto da programma: ferma il clock dei microfoni. È un comando del firmware, non uno stacco elettrico.
#include "esp_log.h"
#include "sistema.h"

static bool salva(bool attivo) {
    Config c = con_config([](const Config& x) { return x; });
    c.muto = attivo;
    return config_salva(c) == ESP_OK;
}

bool muto_imposta(bool attivo, const char* origine) {
    static SemaphoreHandle_t blocco = xSemaphoreCreateMutex(); // due comandi opposti insieme: vince l'ultimo, per intero
    Blocco b(blocco);
    // Se manca la corrente a metà, al riavvio i microfoni devono restare spenti: si salva prima di spegnere e dopo aver riacceso.
    bool salvato = !attivo || salva(true);
    voce_muto(attivo);
    for (int i = 0; i < 150 && voce_misure().muto != attivo; i++) vTaskDelay(pdMS_TO_TICKS(10));
    const bool fatto = voce_misure().muto == attivo;
    if (!attivo && fatto) salvato = salva(false);
    ESP_LOGI("muto", "da %s: microfoni %s%s%s", origine, attivo ? "spenti" : "accesi", fatto ? "" : ", NON confermato", salvato ? "" : ", NON salvato");
    return fatto && salvato;
}
