#include "esp_prova.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cstring>

#include "catena.h"
#include "allineatore.h"
#include "comune.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "modelli.h"

extern const uint8_t kCampione[] asm("_binary_okay_nabu_pcm_start");
extern const uint8_t kCampioneFine[] asm("_binary_okay_nabu_pcm_end");

namespace voce {
namespace {

constexpr const char* TAG = "voce_prova";
constexpr size_t kGiro = 16000 * 10; // il campione si ripete ogni 10 s

uint32_t s_scatti = 0;

const int16_t* campione() { return reinterpret_cast<const int16_t*>(kCampione); }
size_t lunghezza() { return size_t(kCampioneFine - kCampione) / sizeof(int16_t); }

} // namespace

void prova_misura_modello() {
    ESP_LOGW(TAG, "MODO PROVA: non e' il firmware di casa");
    constexpr size_t kMemoria = 64 * 1024;
    auto* memoria = static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kMemoria, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    static Parola parola;
    for (const DatiModello& m : modelli()) {
        const int64_t apre = esp_timer_get_time();
        if (memoria == nullptr || !parola.apri(m, &modello_voce(), memoria, kMemoria)) {
            ESP_LOGE(TAG, "modello %s non aperto", m.id);
            continue;
        }
        ESP_LOGI(TAG, "modello %s: memoria %u, apertura %lld us", m.id, unsigned(parola.memoria_usata()), esp_timer_get_time() - apre);
        // Un secondo di silenzio e poi il campione: gli stessi dati di confronta.py.
        std::array<int16_t, kPasso> pcm;
        uint32_t righe = 0, somma_righe = 0, giri = 0, somma_giri = 0, massimo = 0;
        const size_t blocchi = 100 + lunghezza() / kPasso;
        for (size_t b = 0; b < blocchi; ++b) {
            if (b < 100) pcm.fill(0);
            else std::memcpy(pcm.data(), campione() + (b - 100) * kPasso, sizeof pcm);
            const int64_t t = esp_timer_get_time();
            const Punteggio p = parola.elabora(pcm.data());
            const auto us = static_cast<uint32_t>(esp_timer_get_time() - t);
            massimo = std::max(massimo, us);
            if (!p.calcolato) {
                ++righe;
                somma_righe += us;
                continue;
            }
            ++giri;
            somma_giri += us;
            printf("P %s %u %u %u %d\n", m.id, unsigned(b), p.parola, p.voce, p.scatta);
            if (giri % 20 == 0) vTaskDelay(1);
        }
        ESP_LOGI(TAG, "modello %s: riga senza modello %lu us, con i due modelli %lu us, massimo %lu us, media per 10 ms %lu us", m.id,
                 somma_righe / std::max(righe, 1ul), somma_giri / std::max(giri, 1ul), massimo, (somma_righe + somma_giri) / uint32_t(blocchi));
        parola.chiudi();
    }
    parola.libera();
    heap_caps_free(memoria);
}

#if !CONFIG_VOCE_AFE
bool IngressoProva::campioni(int32_t* stereo) {
    static TickType_t ora = xTaskGetTickCount();
    static size_t posto = 0;
    static uint32_t giri = 0;
    static int16_t prima = 0;
    vTaskDelayUntil(&ora, pdMS_TO_TICKS(10));
    // Come dai microfoni: 24 bit in alto, voce a circa -40 dB e un filo di rumore diverso nei due canali.
    for (size_t i = 0; i < kBlocco; ++i) {
        const int16_t v = posto + i < lunghezza() ? campione()[posto + i] : int16_t(0);
        const uint32_t r = esp_random();
        stereo[2 * i] = (int32_t(v) << 13) + (int32_t(r & 0x1ff) - 256) * 256;
        stereo[2 * i + 1] = (int32_t(prima) << 13) + (int32_t((r >> 16) & 0x1ff) - 256) * 256;
        prima = v; // il destro sente un campione dopo: voce da sinistra, circa -21 gradi
    }
    posto += kBlocco;
    if (posto >= kGiro) {
        posto = 0;
        ESP_LOGI(TAG, "campione ripetuto %lu volte, parola riconosciuta %lu", ++giri, s_scatti);
    }
    return true;
}
#endif

void prova_scattata() { ++s_scatti; }

namespace {
std::atomic<uint32_t> s_casse_somma{0}, s_casse_giri{0}, s_casse_massimo{0};
}

void prova_casse(uint32_t us) {
    s_casse_somma += us;
    ++s_casse_giri;
    if (us > s_casse_massimo) s_casse_massimo = us;
}

void prova_tempi(uint32_t parola_us, uint32_t persi) {
    static uint32_t n = 0, somma = 0, massimo = 0;
    somma += parola_us;
    massimo = std::max(massimo, parola_us);
    if (++n < 1000) return;
    constexpr uint32_t kInterna = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    const uint32_t giri = s_casse_giri.exchange(0), casse = s_casse_somma.exchange(0), casse_massimo = s_casse_massimo.exchange(0);
    ESP_LOGI(TAG, "per 10 ms: parola %lu us (massimo %lu), casse %lu us (massimo %lu); persi %lu; interna libera %u, minima %u, blocco %u; pila %u",
             somma / n, massimo, casse / std::max(giri, uint32_t(1)), casse_massimo, persi, unsigned(heap_caps_get_free_size(kInterna)),
             unsigned(heap_caps_get_minimum_free_size(kInterna)), unsigned(heap_caps_get_largest_free_block(kInterna)),
             unsigned(uxTaskGetStackHighWaterMark(nullptr)));
    n = somma = massimo = 0;
}

#if CONFIG_VOCE_AFE
// Ogni 5 s, se le casse suonano. Atteso: da 0 a pochi campioni, sempre lo stesso. Se cambia, l'eco non si toglie bene.
void prova_allineamento(const int16_t* alternati) {
    constexpr size_t kLungo = 16 * kBlocco;
    constexpr int kAnticipo = 64, kCerca = 256; // si vede anche un microfono in anticipo, che sarebbe un errore
    static std::array<int16_t, kLungo> rif, mic;
    static size_t pieni = 0;
    static uint32_t pausa = 0;
    if (pausa > 0) {
        --pausa;
        return;
    }
    for (size_t i = 0; i < kBlocco; ++i) {
        mic[pieni + i] = alternati[5 * i];
        rif[pieni + i] = alternati[5 * i + 4];
    }
    pieni += kBlocco;
    if (pieni < kLungo) return;
    pieni = 0;
    pausa = 500;
    const RitardoMisurato r = misura_ritardo(rif.data() + kAnticipo, mic.data(), kLungo - kAnticipo, kCerca);
    if (r.fiducia > 0) ESP_LOGI(TAG, "eco: ritardo %d campioni, fiducia %.2f", r.campioni - kAnticipo, double(r.fiducia));
}
#endif

} // namespace voce
