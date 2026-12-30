// Memoria e periferiche della voce: apertura, chiusura, cambio di elaborazione, controllo del tempo reale.
#include <algorithm>
#include <utility>

#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_voce.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce";
constexpr uint32_t kInterna = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
constexpr uint32_t kEsterna = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
constexpr size_t kInternaPerAltri = 160 * 1024;

} // namespace

// Lavoro dei due core, blocchi persi e code piene, ogni 5 secondi.
void Voce::guarda_tempo(uint32_t adesso) {
    static std::array<uint32_t, 2> inattivo_prima{};
    static uint32_t persi_prima = 0, buchi_prima = 0;
    static float riserva = 1;
    riserva = std::min(riserva, ingresso_misure_.riserva);
    const uint32_t passati = adesso - finestra_da_;
    if (passati < 5000) return;
    const bool valida = finestra_da_ != 0 && passati < 10000; // dopo una pausa lunga i conti non valgono
    finestra_da_ = adesso;
    Finestra f;
    for (size_t c = 0; c < 2; ++c) {
        TaskStatus_t riposo;
        vTaskGetInfo(xTaskGetIdleTaskHandleForCore(BaseType_t(c)), &riposo, pdFALSE, eRunning);
        const auto inattivo = static_cast<uint32_t>(riposo.ulRunTimeCounter);
        f.core[c] = static_cast<uint8_t>(100 - std::min<uint32_t>((inattivo - inattivo_prima[c]) / (passati * 10), 100));
        inattivo_prima[c] = inattivo;
    }
    f.persi = audio_.persi() - persi_prima;
    f.buchi = buchi_ - buchi_prima;
    f.riserva = std::exchange(riserva, 1.0f);
    persi_prima += f.persi;
    buchi_prima += f.buchi;
    if (!valida) return;
    finestra_ = f;
    const Ritmo prima = tempo_reale_.ritmo(), ora = tempo_reale_.aggiorna(f);
    if (ora == prima) return;
    constexpr const char* kNomi[] = {"regge", "è al limite", "NON regge: usa meno microfoni"};
    ESP_LOGW(TAG, "tempo reale: %s. Core %u%% e %u%%, blocchi persi %u, buchi nelle casse %u, coda libera %.0f%%", kNomi[size_t(ora)], f.core[0], f.core[1],
             unsigned(f.persi), unsigned(f.buchi), double(f.riserva * 100));
}

// Dal dialogo. Spenti: clock fermo, elaborazione chiusa, nessuna voce lasciata in memoria. Accesi: al prossimo giro, perché aprire
// l'elaborazione richiede circa un secondo e chi ha dato il comando aspetta una risposta.
void Voce::microfoni(bool accesi) {
    da_accendere_ = accesi;
    ESP_LOGI(TAG, "microfoni %s", accesi ? "accesi" : "spenti");
    if (accesi) {
        microfoni_vivi_ = true; // non ancora giudicati
        giudicati_ = false;
        return;
    }
    audio_.microfoni(false);
    if (ingresso_aperto_) ingresso_.chiudi();
    ingresso_aperto_ = false;
    parole_.chiudi();
    pezzo_.fill(0);
    pezzo_pieno_ = false;
    for (Serbatoio& u : ultimi_) {
        u.svuota();
        while (u.scrivi(pezzo_.data(), kPezzo) == kPezzo) {}
        u.svuota();
    }
    fiducia_ = 0;
    ingresso_misure_.livello_db.fill(-90.0f);
    ingresso_misure_.direzione = false;
    ingresso_misure_.riserva = 1;
}

// Microfoni accesi, altra elaborazione o altro numero di microfoni: circa un secondo senza ascolto.
void Voce::riapri_ingresso() {
    da_riaprire_ = da_accendere_ = false;
    if (!audio_.aperto() || dialogo_.muto()) return;
    audio_.microfoni(false);
    if (ingresso_aperto_) ingresso_.chiudi();
    parole_.chiudi();
    apri_ingresso();
}

void Voce::apri_ingresso() {
    ingresso_aperto_ = ingresso_.apri();
    if (ingresso_aperto_) audio_.microfoni(true); // per ultimi: da qui qualcuno legge
    accesi_da_ = static_cast<uint32_t>(esp_timer_get_time() / 1000);
    giudicati_ = false;
    microfoni_vivi_ = ingresso_aperto_;
    tempo_reale_.azzera();
    finestra_da_ = 0;
}

bool Voce::riprendi() {
    // I modelli rendono di più nella memoria interna, ma il Wi-Fi, il Bluetooth e il front-end ne hanno più bisogno.
    const bool interna = kMemoriaUnica || heap_caps_get_free_size(kInterna) > kModelli * kPerModello + kInternaPerAltri;
    memoria_modello_ = interna ? static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kModelli * kPerModello, kInterna)) : nullptr;
    if (memoria_modello_ == nullptr && !kMemoriaUnica)
        memoria_modello_ = static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kModelli * kPerModello, kEsterna));
    if constexpr (kMemoriaUnica) {
        memoria_risposta_ = reinterpret_cast<int16_t*>(memoria_modello_);
        campioni_risposta_ = kPerModello / sizeof(int16_t);
    } else {
#if CONFIG_VOCE_AFE
        memoria_risposta_ = static_cast<int16_t*>(heap_caps_malloc(kCampioniRisposta * sizeof(int16_t), kEsterna));
        campioni_risposta_ = kCampioniRisposta;
#endif
    }
    if (memoria_modello_ == nullptr || memoria_risposta_ == nullptr) {
        ESP_LOGE(TAG, "manca la memoria per la voce");
        if (!kMemoriaUnica) heap_caps_free(memoria_risposta_);
        heap_caps_free(memoria_modello_);
        memoria_modello_ = nullptr;
        memoria_risposta_ = nullptr;
        return false;
    }
    tutto_libero_ = false;
    casse_libere_ = false;
    modello_guasto_ = false;
    allineatore_.azzera();
    const esp_err_t e = audio_.apri();
    if (e != ESP_OK) ESP_LOGE(TAG, "microfoni e casse non avviati: %s", esp_err_to_name(e));
    // Senza front-end resta tutto il resto: risposte alle domande scritte e musica.
    if (e == ESP_OK && !dialogo_.muto()) apri_ingresso();
    da_riaprire_ = da_accendere_ = false;
    sveglia_casse();
    return true;
}

void Voce::libera_tutto() {
    if (coda_aperta_) miscelatore_.voce().ferma();
    miscelatore_.musica().ferma();
    // Il compito delle casse sfuma e si ferma: finché non lo dice, la memoria è ancora in uso.
    for (int i = 0; i < 50 && !casse_libere_; ++i) vTaskDelay(pdMS_TO_TICKS(10));
    if (!casse_libere_) return;
    audio_.microfoni(false);
    if (ingresso_aperto_) ingresso_.chiudi();
    ingresso_aperto_ = false;
    audio_.chiudi();
    miscelatore_.voce().chiudi();
    coda_aperta_ = coda_vecchia_ = coda_voluta_ = false;
    lascia_musica();
    parole_.libera();
    if (!kMemoriaUnica) heap_caps_free(memoria_risposta_);
    heap_caps_free(memoria_modello_);
    memoria_modello_ = nullptr;
    memoria_risposta_ = nullptr;
    tutto_libero_ = memoria_musica_ == nullptr;
}

#if CONFIG_VOCE_AFE
bool Voce::prova_eco(std::array<EcoMicrofono, kMicrofoni>& esiti) {
    if (compito_ascolto_ == nullptr || fermo() || !ingresso_.toglie_eco() || dialogo_.muto() || miscelatore_.musica().abbassata()) return false;
    constexpr size_t kCanaliEco = kMicrofoni + 1;
    auto* memoria = static_cast<int16_t*>(heap_caps_malloc(kCanaliEco * Registratore::kCampioni * sizeof(int16_t), kEsterna));
    if (memoria == nullptr) return false;
    miscelatore_.suona_fisso(Suono::Fruscio);
    sveglia_casse();
    vTaskDelay(pdMS_TO_TICKS(500)); // le casse partono, la stanza si riempie
    Registratore& r = ingresso_.registratore();
    r.inizia(memoria, kCanaliEco);
    for (int i = 0; i < 100 && !r.pronto(); ++i) vTaskDelay(pdMS_TO_TICKS(10));
    const bool fatto = r.pronto();
    r.smetti();
    vTaskDelay(pdMS_TO_TICKS(20));
    if (fatto) {
        const int16_t* riferimento = memoria + kMicrofoni * Registratore::kCampioni;
        for (size_t c = 0; c < kMicrofoni; ++c) {
            esiti[c] = misura_eco(riferimento, memoria + c * Registratore::kCampioni, Registratore::kCampioni);
            vTaskDelay(1); // conti lunghi: si lascia respirare chi aspetta
        }
    }
    heap_caps_free(memoria);
    return fatto;
}
#endif

} // namespace voce
