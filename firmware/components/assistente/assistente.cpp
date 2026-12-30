// Compito di rete dell'assistente: è l'unico che tocca il WebSocket. Gli altri moduli lasciano richieste in una coda
// e l'audio in un serbatoio, quindi non aspettano mai la rete.
#include <algorithm>
#include <cstring>

#include "comune.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "interno.h"
#include "sistema.h"
#include "tasto_premi.h"

static const char* TAG = "assistente";

std::atomic<uint32_t> g_giro{0};
std::atomic<uint32_t> g_occupato{0};

namespace {
constexpr int64_t S = 1000000;
constexpr int64_t PING_OGNI = 20 * S, SENZA_PONG = 50 * S;
constexpr int CODICE_DURA_S = 300;

QueueHandle_t s_coda;
SemaphoreHandle_t s_blocco; // protegge i dati per la pagina
std::atomic<bool> s_pronto{false}, s_abbinato{false};
std::atomic<int> s_ritardo_ms{-1};
char s_errore[80];

void errore_imposta(const char* testo) {
    Blocco b(s_blocco);
    strlcpy(s_errore, testo, sizeof s_errore);
}

// ------------------------------------------------ solo del compito di rete
Collegamento s_rete;
Dialogo s_dialogo(s_rete);
char s_codice[8];
int64_t s_codice_scade = 0, s_riprova = 0, s_ping = 0, s_ping_mandato = 0, s_sentito = 0, s_aperto_da = 0;
int s_falliti = 0;
bool s_negato = false; // la chiave non vale più: si aspetta un nuovo abbinamento
char s_indirizzo[97];
int s_volume_noto = -1; // l'ultimo che Home Assistant conosce
int s_muto_noto = -1;

// Senza indirizzo l'assistente non è configurato: non prova a collegarsi e lo dice.
const char* errore_a_riposo() { return s_indirizzo[0] ? "" : "Manca l'indirizzo di Home Assistant."; }

void metti_identita(JsonDocument& d) {
    d["id"] = sistema_mac().testo;
    d["versione"] = sistema_versione();
}

bool presentati() {
    JsonDocument d;
    char chiave[48];
    if (s_codice[0]) {
        d["tipo"] = "abbina";
        d["codice"] = s_codice;
    } else {
        if (!chiave_leggi(chiave)) return false;
        d["tipo"] = "entra";
        d["chiave"] = chiave;
        d["protocollo"] = 1;
    }
    metti_identita(d);
    return s_rete.manda_json(d);
}

void stacca(int64_t adesso, int64_t attesa) {
    s_pronto = false;
    s_ritardo_ms = -1;
    s_dialogo.caduto();
    s_rete.chiudi();
    s_riprova = adesso + attesa;
}

void caduta(int64_t adesso) {
    int64_t attesa = attesa_riconnessione_ms(++s_falliti, esp_random()) * 1000LL;
    const int codice = s_rete.codice_chiusura();
    switch (static_cast<Chiusura>(codice)) {
    case Chiusura::Negato:
        s_negato = true;
        errore_imposta("Accesso negato: abbina di nuovo H-Buddy.");
        break;
    case Chiusura::Codice:
        s_codice[0] = 0;
        errore_imposta("Codice scaduto o rifiutato: chiedine uno nuovo.");
        break;
    case Chiusura::Sostituito: attesa = std::max(attesa, 300 * S); errore_imposta("Un'altra scheda usa lo stesso abbinamento."); break;
    case Chiusura::Troppi: attesa = std::max(attesa, 120 * S); errore_imposta("Home Assistant chiede di aspettare."); break;
    default: errore_imposta("Collegamento caduto: riprovo."); break;
    }
    ESP_LOGW(TAG, "collegamento chiuso (codice %d), riprovo tra %d s", codice, static_cast<int>(attesa / S));
    stacca(adesso, attesa);
}

void collega(int64_t adesso) {
    if (!orologio_pronto()) { // senza data il certificato non si può verificare
        errore_imposta("Aspetto l'ora esatta da internet.");
        s_riprova = adesso + 2 * S;
        return;
    }
    Indirizzo a;
    const char* errore = "Indirizzo di Home Assistant non valido.";
    esp_task_wdt_delete(nullptr); // nome, collegamento e certificato possono durare più del limite
    const bool ok = leggi_indirizzo(s_indirizzo, a) && s_rete.apri(a, errore) && presentati();
    esp_task_wdt_add(nullptr);
    adesso = esp_timer_get_time();
    if (!ok) {
        errore_imposta(errore);
        stacca(adesso, attesa_riconnessione_ms(++s_falliti, esp_random()) * 1000LL);
        return;
    }
    s_aperto_da = s_sentito = s_ping = adesso;
    s_ping_mandato = 0;
}

void riceve_chiave(JsonDocument& d) {
    const char* chiave = d["chiave"] | "";
    const size_t n = strlen(chiave);
    if (!s_codice[0] || n < 40 || n > 46 || chiave_scrivi(chiave) != ESP_OK) {
        ESP_LOGE(TAG, "abbinamento non riuscito");
        return;
    }
    s_codice[0] = 0;
    s_negato = false;
    s_abbinato = true;
    ESP_LOGI(TAG, "abbinato a Home Assistant");
    presentati();
}

void volume_da_ha(int percento) {
    if (percento < 0 || percento > 100) return;
    s_volume_noto = percento;
    Config c = con_config([](const Config& x) { return x; });
    c.volume = percento;
    config_salva(c);
}

bool riceve_testo() {
    JsonDocument d;
    if (deserializeJson(d, s_rete.testo(), s_rete.lunghezza()) || !d.is<JsonObject>()) {
        ESP_LOGW(TAG, "messaggio non leggibile");
        return true;
    }
    const char* tipo = d["tipo"] | "";
    if (!strcmp(tipo, "abbinato")) riceve_chiave(d);
    else if (!strcmp(tipo, "pronto")) {
        s_pronto = true;
        s_falliti = 0;
        errore_imposta("");
        s_volume_noto = s_muto_noto = -1; // Home Assistant vuole volume e muto a ogni ingresso
        musica_ridici();
        ESP_LOGI(TAG, "assistente pronto");
    } else if (!strcmp(tipo, "errore") && (d["giro"] | 0u) == 0) errore_imposta(d["messaggio"] | "Errore di Home Assistant.");
    else if (!strcmp(tipo, "musica")) musica_messaggio(d);
    else if (!strcmp(tipo, "volume")) volume_da_ha(d["percento"] | -1);
    else if (!strcmp(tipo, "muto")) {
        if (d["attivo"].is<bool>()) muto_imposta(d["attivo"], "ha");
        s_muto_noto = -1; // risponde sempre con lo stato vero
    } else if (!strcmp(tipo, "tasto")) {
        d.clear();
        d["tipo"] = "tasto_esito";
        d["esito"] = esito_nome(tasto_premi(OrigineTasto::Ha));
        return s_rete.manda_json(d);
    }
    else return s_dialogo.messaggio(d);
    return true;
}

// Musica e volume verso Home Assistant.
bool aggiorna_ha() {
    if (!s_pronto) return true;
    const int volume = con_config([](const Config& c) { return static_cast<int>(c.volume); });
    if (volume != s_volume_noto) {
        s_volume_noto = volume;
        JsonDocument d;
        d["tipo"] = "volume";
        d["percento"] = volume;
        if (!s_rete.manda_json(d)) return false;
    }
    const int muto = voce_misure().muto;
    if (muto != s_muto_noto) {
        s_muto_noto = muto;
        JsonDocument d;
        d["tipo"] = "muto_stato";
        d["attivo"] = muto != 0;
        if (!s_rete.manda_json(d)) return false;
    }
    JsonDocument d;
    return !musica_stato_json(d) || s_rete.manda_json(d);
}

void cambia_indirizzo(int64_t adesso) {
    char nuovo[97];
    con_config([&](const Config& c) { return strlcpy(nuovo, c.assistente_indirizzo, sizeof nuovo); });
    if (!strcmp(nuovo, s_indirizzo)) return;
    strcpy(s_indirizzo, nuovo);
    errore_imposta(errore_a_riposo());
    s_falliti = 0;
    stacca(adesso, 0);
}

bool esegui(const Richiesta& r, int64_t adesso) {
    switch (r.tipo) {
    case Richiesta::Abbina:
        strcpy(s_codice, r.codice);
        s_codice_scade = adesso + CODICE_DURA_S * S;
        s_falliti = 0;
        errore_imposta("");
        stacca(adesso, 0);
        return true;
    case Richiesta::Dimentica:
        s_codice[0] = 0;
        s_negato = s_abbinato = false;
        errore_imposta(errore_a_riposo());
        stacca(adesso, 0);
        return true;
    case Richiesta::Configurazione: cambia_indirizzo(adesso); return true;
    case Richiesta::Inizia:
    case Richiesta::Testo: {
        const bool parte = s_pronto;
        const bool ok = !parte || s_dialogo.richiesta(r);
        if (!parte) {
            voce_errore("rete");
            dialogo_libera(r.giro);
        }
        if (r.tipo == Richiesta::Testo) free(r.testo);
        return ok;
    }
    default: return !s_pronto || s_dialogo.richiesta(r);
    }
}

bool ascolta_rete(int64_t adesso) {
    if (s_dialogo.trattiene()) { // le casse sono piene: TCP rallenta chi manda
        vTaskDelay(pdMS_TO_TICKS(10));
        return true;
    }
    switch (s_rete.leggi(s_dialogo.in_ascolto() ? 10 : 40)) {
    case Collegamento::Arrivo::Chiuso: return false;
    case Collegamento::Arrivo::Niente: return true;
    case Collegamento::Arrivo::Audio: s_dialogo.audio(reinterpret_cast<const uint8_t*>(s_rete.testo()), s_rete.lunghezza()); break;
    case Collegamento::Arrivo::Pong:
        if (s_ping_mandato) s_ritardo_ms = static_cast<int>((esp_timer_get_time() - s_ping_mandato) / 1000);
        break;
    case Collegamento::Arrivo::Testo:
        if (!riceve_testo()) return false;
        break;
    }
    s_sentito = adesso;
    return true;
}

bool tieni_vivo(int64_t adesso) {
    if (adesso - s_sentito > SENZA_PONG) {
        ESP_LOGW(TAG, "nessuna risposta da Home Assistant");
        return false;
    }
    if (!s_pronto && !s_codice[0] && adesso - s_aperto_da > 20 * S) return false; // «pronto» mai arrivato
    if (adesso - s_ping < PING_OGNI) return true;
    s_ping = s_ping_mandato = adesso;
    return s_rete.manda_ping();
}

void compito(void*) {
    esp_task_wdt_add(nullptr);
    s_abbinato = [] {
        char chiave[48];
        return chiave_leggi(chiave);
    }();
    for (;;) {
        esp_task_wdt_reset();
        int64_t adesso = esp_timer_get_time();
        bool vivo = true;
        Richiesta r;
        while (vivo && xQueueReceive(s_coda, &r, s_rete.aperto() ? 0 : pdMS_TO_TICKS(200)) == pdTRUE) vivo = esegui(r, adesso);
        if (s_codice[0] && adesso > s_codice_scade) {
            s_codice[0] = 0;
            errore_imposta("Codice scaduto: chiedine uno nuovo.");
            stacca(adesso, 0);
        }
        if (s_rete.aperto()) {
            vivo = vivo && s_dialogo.giro(adesso) && ascolta_rete(adesso) && aggiorna_ha() && tieni_vivo(adesso);
            if (!vivo) caduta(esp_timer_get_time());
        } else if ((s_codice[0] || (s_abbinato && !s_negato)) && s_indirizzo[0] && adesso >= s_riprova && rete_dati().collegata &&
                   stato_attuale() != Stato::Aggiornamento) collega(adesso);
    }
}

bool accoda(Richiesta& r) { return s_coda && xQueueSend(s_coda, &r, 0) == pdTRUE; }

uint32_t nuovo_giro() { // prenota il dialogo; 0 se non si può
    static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
    uint32_t giro = 0;
    portENTER_CRITICAL(&mux);
    if (s_pronto && !g_occupato) g_occupato = giro = ++g_giro;
    portEXIT_CRITICAL(&mux);
    if (giro) uscita_apri(giro);
    return giro;
}
} // namespace

bool assistente_pronto() { return s_pronto; }

bool assistente_inizia(const char* origine) {
    Richiesta r{};
    r.tipo = Richiesta::Inizia;
    r.giro = nuovo_giro();
    if (!r.giro) return false;
    strlcpy(r.origine, origine, sizeof r.origine);
    if (accoda(r)) return true;
    dialogo_libera(r.giro);
    return false;
}

void assistente_annulla() {
    Richiesta r{};
    r.tipo = Richiesta::Annulla;
    r.giro = g_occupato.exchange(0); // da qui si può ricominciare: le richieste restano in ordine
    if (r.giro) accoda(r);
}

bool assistente_testo(const char* domanda) {
    Richiesta r{};
    r.tipo = Richiesta::Testo;
    r.testo = strdup(domanda);
    if (!r.testo) return false;
    r.giro = nuovo_giro();
    if (r.giro && accoda(r)) return true;
    if (r.giro) dialogo_libera(r.giro);
    free(r.testo);
    return false;
}

DatiAssistente assistente_dati() {
    DatiAssistente d{s_pronto, s_abbinato, s_ritardo_ms, {}};
    if (!s_blocco) return d;
    Blocco b(s_blocco);
    strcpy(d.errore, s_errore);
    return d;
}

esp_err_t assistente_abbina(char codice[7], int* scade_s) {
    if (!s_coda || !rete_dati().collegata) return ESP_ERR_INVALID_STATE;
    uint32_t n;
    do n = esp_random();
    while (n >= 4294000000u); // così ogni codice ha la stessa probabilità
    snprintf(codice, 7, "%06u", static_cast<unsigned>(n % 1000000));
    Richiesta r{};
    r.tipo = Richiesta::Abbina;
    strcpy(r.codice, codice);
    *scade_s = CODICE_DURA_S;
    return accoda(r) ? ESP_OK : ESP_ERR_TIMEOUT;
}

void assistente_dimentica() {
    chiave_cancella();
    Richiesta r{};
    r.tipo = Richiesta::Dimentica;
    accoda(r);
}

void assistente_avvia() {
    s_blocco = xSemaphoreCreateMutex();
    musica_prepara();
    s_coda = xQueueCreate(6, sizeof(Richiesta));
    if (!uscita_prepara()) ESP_LOGE(TAG, "memoria insufficiente");
    con_config([](const Config& c) { return strlcpy(s_indirizzo, c.assistente_indirizzo, sizeof s_indirizzo); });
    errore_imposta(errore_a_riposo());
    ESP_ERROR_CHECK(esp_event_handler_register(
        EVENTI_ALTO, static_cast<int32_t>(EventoAlto::Configurazione),
        [](void*, esp_event_base_t, int32_t, void*) {
            Richiesta r{};
            r.tipo = Richiesta::Configurazione;
            accoda(r);
        },
        nullptr));
    xTaskCreatePinnedToCore(compito, "assistente", 7168, nullptr, 5, nullptr, CORE_RETE);
}
