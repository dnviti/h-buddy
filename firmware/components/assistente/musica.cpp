// Musica: Home Assistant manda PCM 48 kHz stereo su una connessione a parte. Il compito nasce con il primo brano e muore
// quando non c'è più niente da suonare: a musica spenta non occupa memoria.
#include <algorithm>
#include <cstring>

#include "comune.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "interno.h"
#include "sistema.h"

static const char* TAG = "musica";

namespace {
constexpr size_t PEZZO = 2048;
constexpr int64_t OGNI = 5 * 1000000LL;
struct Brano {
    char id[48], gettone[72], titolo[124], artista[124];
    uint32_t frequenza;
    uint8_t canali;
};
enum class Fase : uint8_t { Ferma, Carica, Suona, Pausa, Finita, Errore };
constexpr const char* NOMI[] = {"ferma", "carica", "suona", "pausa", "finita", "errore"};

SemaphoreHandle_t s_blocco;
Brano s_brano;          // l'ultimo chiesto, protetto da s_blocco
uint32_t s_numero = 0;  // cambia a ogni «suona», protetto da s_blocco
bool s_compito = false; // protetto da s_blocco
std::atomic<uint32_t> s_attuale{0}; // numero del brano da suonare; 0 = nessuno
std::atomic<Fase> s_fase{Fase::Ferma};
std::atomic<bool> s_da_dire{false}, s_in_pausa{false};

void fase(Fase f) {
    if (s_fase.exchange(f) != f) s_da_dire = true;
}

// Consegna alle casse finché c'è posto. Falso se nel frattempo il brano è cambiato o fermato.
bool consegna(const int16_t* pcm, size_t coppie, uint32_t numero) {
    while (coppie) {
        if (s_attuale != numero) return false;
        esp_task_wdt_reset();
        const size_t n = voce_musica_audio(pcm, coppie);
        pcm += 2 * n;
        coppie -= n;
        if (coppie) vTaskDelay(pdMS_TO_TICKS(10));
    }
    return true;
}

// Torna vero se il corpo è finito regolarmente.
bool scarica(esp_http_client_handle_t h, uint8_t* pezzo, uint32_t numero) {
    size_t avanzo = 0; // byte di una coppia arrivata a metà
    while (s_attuale == numero) {
        esp_task_wdt_reset();
        if (s_in_pausa) { // non leggere basta a fermare chi manda: ci pensa TCP
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        const int n = esp_http_client_read(h, reinterpret_cast<char*>(pezzo + avanzo), PEZZO - avanzo);
        if (n == -ESP_ERR_HTTP_EAGAIN) continue;
        if (n < 0) return false;
        if (n == 0) return esp_http_client_is_complete_data_received(h);
        const size_t pieni = avanzo + n;
        if (!consegna(reinterpret_cast<const int16_t*>(pezzo), pieni / 4, numero)) return false;
        avanzo = pieni % 4;
        memmove(pezzo, pezzo + pieni - avanzo, avanzo);
        if (s_fase == Fase::Carica) fase(Fase::Suona);
    }
    return false;
}

bool suona(const Brano& b, uint32_t numero, uint8_t* pezzo) {
    char indirizzo[232];
    con_config([&](const Config& c) {
        return snprintf(indirizzo, sizeof indirizzo, "%s/api/conoscenza_casa/altoparlante/musica/%.47s", c.assistente_indirizzo, b.id);
    });
    esp_http_client_config_t c{};
    c.url = indirizzo;
    c.crt_bundle_attach = esp_crt_bundle_attach;
    c.timeout_ms = 8000;
    c.buffer_size = 1024;
    c.disable_auto_redirect = true; // il gettone non deve finire altrove
    esp_http_client_handle_t h = esp_http_client_init(&c);
    if (!h) return false;
    esp_http_client_set_header(h, "X-Gettone", b.gettone);
    esp_task_wdt_delete(nullptr);
    const bool aperto = esp_http_client_open(h, 0) == ESP_OK && esp_http_client_fetch_headers(h) >= 0;
    esp_task_wdt_add(nullptr);
    const int esito = aperto ? esp_http_client_get_status_code(h) : 0;
    bool ok = esito == 200 && voce_musica_inizio(b.frequenza, b.canali);
    if (ok) {
        if (s_in_pausa) voce_musica_pausa(true);
        ok = scarica(h, pezzo, numero);
    } else ESP_LOGW(TAG, "non parte: http %d", esito);
    esp_http_client_close(h);
    esp_http_client_cleanup(h);
    if (s_attuale != numero) return true; // sostituito o fermato: non è un errore
    if (!ok) {
        voce_musica_ferma();
        return false;
    }
    voce_musica_fine();
    while (s_attuale == numero && voce_musica_misure().attiva) {
        esp_task_wdt_reset();
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    return true;
}

void compito(void*) {
    esp_task_wdt_add(nullptr);
    auto* pezzo = static_cast<uint8_t*>(malloc(PEZZO));
    static Brano b; // un solo compito alla volta
    uint32_t fatto = 0;
    for (;;) {
        uint32_t numero;
        {
            Blocco x(s_blocco);
            numero = s_attuale;
            if (!pezzo || !numero || numero == fatto) {
                s_compito = false;
                break;
            }
            b = s_brano;
        }
        fase(Fase::Carica);
        const bool ok = suona(b, numero, pezzo);
        fatto = numero;
        if (s_attuale == numero) fase(ok ? Fase::Finita : Fase::Errore);
    }
    free(pezzo);
    esp_task_wdt_delete(nullptr);
    vTaskDelete(nullptr);
}

void copia(char* dove, size_t n, JsonVariantConst v) { strlcpy(dove, v | "", n); }

void nuovo_brano(JsonDocument& d) {
    voce_musica_ferma();
    Blocco x(s_blocco);
    copia(s_brano.id, sizeof s_brano.id, d["id"]);
    copia(s_brano.gettone, sizeof s_brano.gettone, d["gettone"]);
    copia(s_brano.titolo, sizeof s_brano.titolo, d["titolo"]);
    copia(s_brano.artista, sizeof s_brano.artista, d["artista"]);
    s_brano.frequenza = d["frequenza"] | 48000u;
    s_brano.canali = d["canali"] | 2;
    s_in_pausa = false;
    if (!++s_numero) s_numero = 1;
    s_attuale = s_numero;
    if (s_compito) return;
    s_compito = xTaskCreatePinnedToCore(compito, "musica", 6144, nullptr, 5, nullptr, CORE_RETE) == pdPASS;
    if (!s_compito) fase(Fase::Errore);
}

bool in_corso() { return s_fase == Fase::Carica || s_fase == Fase::Suona || s_fase == Fase::Pausa; }
} // namespace

void musica_prepara() { s_blocco = xSemaphoreCreateMutex(); }

void musica_ferma() {
    s_attuale = 0;
    voce_musica_ferma();
    if (in_corso()) fase(Fase::Ferma);
}

void musica_pausa(bool in_pausa) {
    if (!in_corso()) return;
    s_in_pausa = in_pausa;
    voce_musica_pausa(in_pausa);
    if (s_fase != Fase::Carica) fase(in_pausa ? Fase::Pausa : Fase::Suona);
}

void musica_messaggio(JsonDocument& d) {
    const char* azione = d["azione"] | "";
    if (!strcmp(azione, "suona")) nuovo_brano(d);
    else if (!strcmp(azione, "pausa")) musica_pausa(true);
    else if (!strcmp(azione, "riprendi")) musica_pausa(false);
    else if (!strcmp(azione, "ferma")) musica_ferma();
}

void musica_ridici() { s_da_dire = s_fase != Fase::Ferma; }

bool musica_stato_json(JsonDocument& d) {
    static int64_t ultima = 0;
    const int64_t adesso = esp_timer_get_time();
    if (!s_da_dire.exchange(false) && !(s_fase == Fase::Suona && adesso - ultima > OGNI)) return false;
    ultima = adesso;
    d["tipo"] = "musica_stato";
    Blocco x(s_blocco);
    d["id"] = s_brano.id;
    // Per Home Assistant «ferma» non esiste: l'ha chiesto lui o la persona, e per lui il brano è finito.
    d["stato"] = NOMI[static_cast<int>(s_fase == Fase::Ferma ? Fase::Finita : s_fase.load())];
    d["posizione_ms"] = voce_musica_misure().posizione_ms;
    return true;
}

DatiMusica musica_dati() {
    DatiMusica m{};
    m.stato = NOMI[static_cast<int>(s_fase.load())];
    m.abbassata = voce_musica_misure().abbassata;
    if (!s_blocco) return m;
    Blocco x(s_blocco);
    strcpy(m.titolo, s_brano.titolo);
    strcpy(m.artista, s_brano.artista);
    return m;
}
