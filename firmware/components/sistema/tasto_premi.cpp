#include "tasto_premi.h"

#include <atomic>

#include "esp_log.h"
#include "esp_timer.h"
#include "luce.h"

namespace {
constexpr int64_t PAUSA_VIRTUALE = 500000;
std::atomic<int64_t> s_ultima_virtuale{-PAUSA_VIRTUALE};
constexpr const char* ORIGINI[] = {"tasto", "web", "ha", "mqtt"};
constexpr const char* ESITI[] = {"ascolta", "annullato", "fermato", "muto", "senza_microfoni", "occupato", "senza_rete"};

bool troppo_presto() {
    const int64_t adesso = esp_timer_get_time();
    int64_t prima = s_ultima_virtuale;
    return adesso - prima < PAUSA_VIRTUALE || !s_ultima_virtuale.compare_exchange_strong(prima, adesso);
}

bool scheda_occupata() { // in questi stati la voce non è avviata o è stata fermata
    const Stato s = stato_attuale();
    return s == Stato::Avvio || s == Stato::Configurazione || s == Stato::Aggiornamento;
}
} // namespace

const char* esito_nome(EsitoTasto e) { return ESITI[static_cast<int>(e)]; }

EsitoTasto tasto_premi(OrigineTasto origine) {
    const bool virtuale = origine != OrigineTasto::Tasto;
    const EsitoTasto e = (virtuale && troppo_presto()) || scheda_occupata() ? EsitoTasto::Occupato : voce_tasto(virtuale);
    ESP_LOGI("tasto", "da %s: %s", ORIGINI[static_cast<int>(origine)], esito_nome(e));
    if (e == EsitoTasto::Ascolta && virtuale) luce_ascolto_da_lontano();
    if (e == EsitoTasto::Muto) luce_rifiuto_muto();
    // Chi preme dalla pagina, da Home Assistant o da MQTT riceve l'esito; per il tasto vero lo si scrive nella pagina.
    if (e == EsitoTasto::SenzaMicrofoni && !virtuale) evento_errore("senza_microfoni", "Nessun microfono collegato: scrivi la domanda nella pagina.");
    return e;
}
