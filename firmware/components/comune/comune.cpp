#include "comune.h"

#include <atomic>
#include <cstdlib>
#include <cstring>

ESP_EVENT_DEFINE_BASE(EVENTI_ALTO);

static std::atomic<Stato> s_stato{Stato::Avvio};

Stato stato_attuale() { return s_stato.load(std::memory_order_relaxed); }

void stato_imposta(Stato nuovo) {
    if (s_stato.exchange(nuovo) != nuovo) evento_manda(EventoAlto::Stato, &nuovo, sizeof nuovo);
}

const char* stato_nome(Stato s) {
    static constexpr const char* NOMI[] = {"avvio", "configurazione", "senza_rete", "riposo", "ascolto",
                                           "pensa", "parla",          "muto",       "errore", "aggiornamento"};
    return NOMI[static_cast<uint8_t>(s)];
}

bool evento_manda(EventoAlto evento, const void* dati, size_t lunghezza) {
    return esp_event_post(EVENTI_ALTO, static_cast<int32_t>(evento), dati, lunghezza, 0) == ESP_OK;
}

bool evento_testo(EventoAlto evento, const char* testo) {
    constexpr size_t MASSIMO = 1500;
    size_t n = strlen(testo);
    if (n <= MASSIMO) return evento_manda(evento, testo, n + 1);
    n = MASSIMO;
    while (n > 0 && (static_cast<uint8_t>(testo[n]) & 0xC0) == 0x80) n--; // non spezza un carattere UTF-8
    char* taglio = static_cast<char*>(malloc(n + 1));
    if (!taglio) return false;
    memcpy(taglio, testo, n);
    taglio[n] = 0;
    const bool ok = evento_manda(evento, taglio, n + 1);
    free(taglio);
    return ok;
}

bool evento_errore(const char* codice, const char* messaggio) {
    DatiErrore d{};
    strlcpy(d.codice, codice, sizeof d.codice);
    strlcpy(d.messaggio, messaggio, sizeof d.messaggio);
    return evento_manda(EventoAlto::Errore, &d, sizeof d);
}
