// Solo per la prova sulla scheda: al posto di Home Assistant risponde un tono, con la musica sotto a giri alterni.
#include <array>
#include <atomic>
#include <cmath>
#include <cstring>

#include "assistente.h"
#include "comune.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
constexpr const char* TAG = "finto";
std::atomic<int> s_giro{0};
std::atomic<uint32_t> s_campioni{0};
std::atomic<bool> s_seguito{false};
uint32_t s_giri = 0, s_risposte = 0;

void risposta(int giro) {
    static std::array<int16_t, 480> pcm;
    voce_risposta_inizio(16000);
    uint32_t n = 0;
    const TickType_t inizio = xTaskGetTickCount();
    while (n < 16000 * 3 && giro == s_giro) {
        for (size_t i = 0; i < pcm.size(); ++i) pcm[i] = int16_t(6000 * std::sin(0.157f * float(n + i)));
        size_t fatti = 0;
        while (fatti < pcm.size() && giro == s_giro) {
            const size_t k = voce_risposta_audio(&pcm[fatti], pcm.size() - fatti);
            fatti += k;
            if (k == 0) vTaskDelay(pdMS_TO_TICKS(20));
        }
        n += pcm.size();
    }
    if (giro != s_giro) return;
    voce_risposta_fine(!s_seguito);
    ESP_LOGI(TAG, "giro %d: sentiti %lu campioni, risposta consegnata in %lu ms (%lu)", giro, s_campioni.load(), xTaskGetTickCount() - inizio, ++s_risposte);
}

// Musica finta a 48 kHz: un minuto sì e uno no, per vedere tempi e memoria con e senza.
void musica(void*) {
    static std::array<int16_t, 2 * 480> pcm;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(60000));
        if (!voce_musica_inizio(48000, 2)) {
            ESP_LOGE(TAG, "musica rifiutata");
            continue;
        }
        const TickType_t fine = xTaskGetTickCount() + pdMS_TO_TICKS(60000);
        uint32_t n = 0;
        while (xTaskGetTickCount() < fine) {
            for (size_t i = 0; i < 480; ++i) pcm[2 * i] = pcm[2 * i + 1] = int16_t(5000 * std::sin(0.0288f * float((n + i) % 48000)));
            for (size_t fatti = 0; fatti < 480;) {
                const size_t k = voce_musica_audio(&pcm[2 * fatti], 480 - fatti);
                fatti += k;
                if (k == 0) vTaskDelay(pdMS_TO_TICKS(20));
            }
            n += 480;
        }
        const MisureMusica m = voce_musica_misure();
        ESP_LOGI(TAG, "musica: %lu ms suonati, %lu vuoti", m.posizione_ms, m.vuoti);
        voce_musica_fine();
    }
}

void compito(void*) {
    int fatto = 0;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(20));
        const int giro = s_giro;
        if (giro == 0 || giro == fatto || s_campioni < 16000 * 3 / 2) continue;
        fatto = giro;
        if (s_seguito) { // dopo la domanda nessuno parla
            voce_errore("silenzio");
            continue;
        }
        voce_pensa();
        vTaskDelay(pdMS_TO_TICKS(500));
        risposta(giro);
    }
}
} // namespace

void assistente_avvia() { xTaskCreatePinnedToCore(musica, "musica", 3072, nullptr, 4, nullptr, CORE_RETE); }
bool assistente_pronto() { return true; }
bool assistente_inizia(const char* origine) {
    static const bool avviato = xTaskCreatePinnedToCore(compito, "finto", 3072, nullptr, 4, nullptr, CORE_RETE) == pdPASS;
    s_seguito = std::strcmp(origine, "seguito") == 0;
    s_campioni = 0;
    s_giro = int(++s_giri);
    return avviato;
}
bool assistente_audio(const int16_t*, size_t n) {
    s_campioni += n;
    return true;
}
void assistente_fine_audio() {}
void assistente_annulla() { s_giro = 0; }
bool assistente_testo(const char*) { return false; }
DatiAssistente assistente_dati() { return {false, false, -1, {}}; }
esp_err_t assistente_abbina(char*, int*) { return ESP_ERR_INVALID_STATE; }
void assistente_dimentica() {}
DatiMusica musica_dati() { return {"ferma", {}, {}, false}; }
void musica_pausa(bool) {}
void musica_ferma() {}
