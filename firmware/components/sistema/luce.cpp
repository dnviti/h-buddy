// Una o più WS2812, tutte dello stesso colore, comandate dalla periferica RMT: i tempi li fa l'hardware, non la CPU.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <ctime>

#include "esp_log.h"
#include "esp_timer.h"
#include "led_strip.h"
#include "luce.h"
#include "sistema.h"
#include "soc/soc_caps.h"

namespace {
struct Colore {
    uint8_t r, g, b;
    bool operator==(const Colore&) const = default;
};
led_strip_handle_t s_striscia;
Colore s_mostrato{1, 1, 1};
std::atomic<int64_t> s_identifica_fino{0};
std::atomic<int> s_avviso_ripristino{0};
std::atomic<bool> s_muto_pronto{false};
std::atomic<int64_t> s_rifiuto_fino{0};
std::atomic<uint32_t> s_prova{0}; // 0x01rrggbb, 0 = nessuna
std::atomic<int64_t> s_prova_fino{0};
std::atomic<int64_t> s_da_lontano{0}; // quando è stato chiesto l'ascolto a distanza; 0 = no

float respiro(int64_t adesso, int periodo_ms) {
    const float fase = static_cast<float>(adesso / 1000 % periodo_ms) / periodo_ms;
    return 0.55f - 0.45f * cosf(2 * static_cast<float>(M_PI) * fase);
}
bool lampo(int64_t adesso, int periodo_ms) { return adesso / 1000 % periodo_ms < periodo_ms / 2; }

constexpr Colore ROSSO_MUTO{255, 0, 0};
constexpr float FORZA_MUTO = 0.2f; // tenue, ma sempre visibile: anche con la luce spenta o di notte

Colore colore(Stato s, int64_t t, float& forza) {
    forza = 1;
    switch (s) {
    case Stato::Avvio: forza = 0.3f; return {255, 255, 255};
    case Stato::Configurazione: forza = respiro(t, 2000); return {0, 80, 255};
    case Stato::SenzaRete: forza = 0.4f * respiro(t, 4000); return {255, 90, 0};
    case Stato::Riposo: return {0, 0, 0};
    case Stato::Ascolto: return {0, 100, 255};
    case Stato::Pensa: forza = respiro(t, 1200); return {150, 0, 255};
    case Stato::Parla: return {0, 255, 80};
    case Stato::Muto: return ROSSO_MUTO;
    case Stato::Errore: return {255, 0, 0};
    case Stato::Aggiornamento: forza = respiro(t, 700); return {255, 255, 255};
    }
    return {0, 0, 0};
}

float luminosita() {
    int minuti = -1;
    if (orologio_pronto()) {
        const time_t ora = time(nullptr);
        tm locale;
        localtime_r(&ora, &locale);
        minuti = locale.tm_hour * 60 + locale.tm_min;
    }
    return con_config([&](const Config& c) {
        if (!c.luce_attiva) return 0.0f;
        const bool notte = c.notte && minuti >= 0 && nella_fascia(minuti, c.notte_da, c.notte_a);
        return (notte ? c.notte_luminosita : c.luminosita) / 100.0f;
    });
}
} // namespace

void luce_avvia() {
    led_strip_config_t striscia{};
    striscia.strip_gpio_num = piedini::LUCE;
    striscia.max_leds = SCHEDA_LUCI;
    striscia.led_model = LED_MODEL_WS2812;
    striscia.color_component_format = LED_STRIP_COLOR_COMPONENT_FMT_GRB;
    led_strip_rmt_config_t rmt{};
    rmt.resolution_hz = 10 * 1000 * 1000;
#if SOC_RMT_SUPPORT_DMA
    rmt.flags.with_dma = SCHEDA_LUCI > 1; // un anello non sta nella memoria della periferica: così il Wi-Fi non lo disturba
#endif
    const esp_err_t e = led_strip_new_rmt_device(&striscia, &rmt, &s_striscia);
    if (e != ESP_OK) ESP_LOGE("luce", "non avviata: %s", esp_err_to_name(e));
}

void luce_identifica() { s_identifica_fino = esp_timer_get_time() + 5000000; }
void luce_prova(uint8_t r, uint8_t g, uint8_t b, uint32_t ms) {
    s_prova = 1u << 24 | r << 16 | g << 8 | b;
    s_prova_fino = esp_timer_get_time() + ms * 1000LL;
}
void luce_ascolto_da_lontano() { s_da_lontano = esp_timer_get_time(); }
void luce_tasto_tenuto(bool muto_pronto, int secondi_ripristino) {
    s_muto_pronto = muto_pronto;
    s_avviso_ripristino = secondi_ripristino;
}
void luce_rifiuto_muto() { s_rifiuto_fino = esp_timer_get_time() + 1500000; }

void luce_ciclo() {
    if (!s_striscia) return;
    const int64_t adesso = esp_timer_get_time();
    float forza;
    Colore c = colore(stato_attuale(), adesso, forza);
    float quanta = luminosita();
    if (s_da_lontano) {
        const Stato s = stato_attuale();
        const bool dialogo = s == Stato::Ascolto || s == Stato::Pensa || s == Stato::Parla;
        if (dialogo) quanta = std::max(quanta, 0.5f);
        else if (adesso - s_da_lontano > 2000000) s_da_lontano = 0;
    }
    forza *= quanta;
    const bool muto = voce_misure().muto;
    const Stato stato = stato_attuale();
    if (muto && stato != Stato::Avvio && stato != Stato::Configurazione && stato != Stato::Aggiornamento) {
        c = ROSSO_MUTO;
        forza = FORZA_MUTO;
    }
    if (s_avviso_ripristino > 0) { // si vede anche a luce spenta: sta per cancellare tutto
        c = lampo(adesso, 100 * s_avviso_ripristino + 100) ? Colore{255, 0, 0} : Colore{0, 0, 0};
        forza = 0.6f;
    } else if (s_muto_pronto) { // «lascia adesso»: rosso se si spengono i microfoni, verde se si riaccendono
        c = muto ? Colore{0, 255, 0} : Colore{255, 0, 0};
        forza = 0.6f;
    } else if (adesso < s_rifiuto_fino) {
        c = lampo(adesso, 300) ? Colore{255, 0, 0} : Colore{0, 0, 0};
        forza = 0.6f;
    } else if (adesso < s_prova_fino) {
        const uint32_t p = s_prova;
        c = {static_cast<uint8_t>(p >> 16), static_cast<uint8_t>(p >> 8), static_cast<uint8_t>(p)};
        forza = 0.6f;
    } else if (adesso < s_identifica_fino) {
        c = lampo(adesso, 400) ? Colore{255, 255, 255} : Colore{0, 0, 0};
        forza = 0.6f;
    }
    forza *= forza; // l'occhio vede in modo non lineare
    const float somma = (c.r + c.g + c.b) * forza, massima = 7.65f * SCHEDA_LUCE_MASSIMA; // 765 = bianco pieno
    if (somma > massima) forza *= massima / somma;
    const Colore finale{static_cast<uint8_t>(c.r * forza), static_cast<uint8_t>(c.g * forza), static_cast<uint8_t>(c.b * forza)};
    if (finale == s_mostrato) return;
    s_mostrato = finale;
    for (int i = 0; i < SCHEDA_LUCI; i++) led_strip_set_pixel(s_striscia, i, finale.r, finale.g, finale.b);
    led_strip_refresh(s_striscia);
}
