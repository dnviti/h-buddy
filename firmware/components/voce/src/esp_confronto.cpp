// Confronto fra le due elaborazioni di ESP-SR sulla scheda vera, con suoni preparati dal PC: non servono microfoni.
// TCP 5006. Dal PC: 'A','F','E', elaborazione (1 o 2) + 16 x microfoni usati, campioni per canale (u32), poi gli ingressi a 16 bit alternati
// (quattro microfoni e riferimento). Verso il PC: canali per volta (u32), campioni per canale e volta (u32), pezzi con le voci
// separate una dopo l'altra e la via unica per ultima; alla fine un u32 zero e la riga dei tempi.
#include <algorithm>
#include <array>
#include <cstdio>

#include "comune.h"
#include "esp_afe.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_prova.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce_confronto";
constexpr uint16_t kPorta = 5006;

bool tutto(int s, void* dati, size_t n) {
    auto* p = static_cast<uint8_t*>(dati);
    while (n > 0) {
        const int k = recv(s, p, n, 0);
        if (k <= 0) return false;
        p += k;
        n -= size_t(k);
    }
    return true;
}

bool manda(int s, const void* dati, size_t n) {
    const auto* p = static_cast<const uint8_t*>(dati);
    while (n > 0) {
        const int k = send(s, p, n, 0);
        if (k <= 0) return false;
        p += k;
        n -= size_t(k);
    }
    return true;
}

bool rispondi(int s, const Afe::Risultato& r) {
    const uint32_t testa[2] = {uint32_t(r.canali + 1), uint32_t(r.n)};
    if (!manda(s, testa, sizeof testa)) return false;
    for (size_t v = 0; v <= r.canali; ++v)
        if (!manda(s, r.vie[v], r.n * sizeof(int16_t))) return false;
    return true;
}

void servi(int s) {
    std::array<uint8_t, 4> firma;
    uint32_t campioni = 0;
    if (!tutto(s, firma.data(), firma.size()) || !tutto(s, &campioni, sizeof campioni)) return;
    if (firma[0] != 'A' || firma[1] != 'F' || firma[2] != 'E' || (firma[3] & 15) < 1 || (firma[3] & 15) > 2) return;
    const auto microfoni = uint8_t(firma[3] >> 4);
    if (microfoni < 2 || microfoni > Afe::kMontati) return;
    constexpr uint32_t kInterna = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    const size_t interna = heap_caps_get_free_size(kInterna), esterna = heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    static Afe afe;
    if (afe.apri(static_cast<Elaborazione>(firma[3] & 15), microfoni) != ESP_OK) return;
    const size_t usa_interna = interna - heap_caps_get_free_size(kInterna), usa_esterna = esterna - heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    const size_t n = afe.campioni_per_volta();
    auto* pezzo = static_cast<int16_t*>(heap_caps_malloc(n * Afe::kIngressi * sizeof(int16_t), MALLOC_CAP_8BIT));
    int64_t dai = 0, prendi = 0;
    uint32_t massimo = 0, fatti = 0;
    for (; pezzo != nullptr && fatti + n <= campioni; fatti += n) {
        if (!tutto(s, pezzo, n * Afe::kIngressi * sizeof(int16_t))) break;
        const int64_t a = esp_timer_get_time();
        afe.dai(pezzo);
        const int64_t b = esp_timer_get_time();
        Afe::Risultato r;
        const bool pronto = afe.prendi(r, 5);
        const int64_t c = esp_timer_get_time();
        dai += b - a;
        massimo = std::max(massimo, uint32_t(c - a));
        if (!pronto) continue;
        prendi += c - b;
        if (!rispondi(s, r)) break;
    }
    for (Afe::Risultato r; afe.prendi(r, 100);)
        if (!rispondi(s, r)) break;
    heap_caps_free(pezzo);
    afe.chiudi();
    const uint32_t fine = 0;
    char riga[200];
    const double durata = std::max(double(fatti) / 16000.0 * 1e6, 1.0);
    const int k = std::snprintf(riga, sizeof riga, "dai %.1f%% prendi %.1f%% massimo_us %lu pezzo %u interna %u psram %u\n", double(dai) * 100 / durata,
                                double(prendi) * 100 / durata, static_cast<unsigned long>(massimo), unsigned(n), unsigned(usa_interna), unsigned(usa_esterna));
    if (manda(s, &fine, sizeof fine)) manda(s, riga, size_t(k));
    ESP_LOGI(TAG, "elaborazione %u, %u microfoni: %s", firma[3] & 15, microfoni, riga);
}

void compito(void*) {
    const int porta = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(kPorta);
    a.sin_addr.s_addr = htonl(INADDR_ANY);
    if (porta < 0 || bind(porta, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0 || listen(porta, 1) != 0) {
        ESP_LOGE(TAG, "porta %u non aperta", kPorta);
        vTaskDelete(nullptr);
        return;
    }
    for (;;) {
        const int s = accept(porta, nullptr, nullptr);
        if (s < 0) {
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }
        servi(s);
        close(s);
    }
}

} // namespace

void prova_confronto_avvia() {
    ESP_LOGW(TAG, "confronto aperto a tutta la rete sulla porta %u", kPorta);
    // Stesso core del front-end vero: i tempi misurati sono quelli che contano.
    xTaskCreatePinnedToCore(compito, "voce_confronto", 8192, nullptr, 5, nullptr, CORE_AUDIO);
}

} // namespace voce
