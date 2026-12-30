// MQTT facoltativo. Da qui non passano mai i testi delle domande e delle risposte.
#include <atomic>
#include <cstdlib>
#include <cstring>

#include "esp_log.h"
#include "esp_mac.h"
#include "esp_timer.h"
#include "mqtt_client.h"
#include "mqtt_scoperta.h"
#include "sistema.h"
#include "tasto_premi.h"

static const char* TAG = "mqtt";

namespace {
constexpr int64_t OGNI = 30 * 1000000LL;
struct Impostazioni {
    bool attivo;
    char indirizzo[65], utente[33], password[65], prefisso[33];
    uint16_t porta;
    char nome[33];
    bool operator==(const Impostazioni&) const = default;
} s_in_uso;
esp_mqtt_client_handle_t s_cliente;
bool s_muto_detto = false; // l'ultimo pubblicato
char s_id[24], s_base[48], s_lwt[64];
std::atomic<bool> s_collegato{false}, s_da_annunciare{false}, s_da_pubblicare{false}, s_config_nuova{false}, s_attivo{false};
std::atomic<const char*> s_errore{""};

void copia(Impostazioni& i) {
    i = Impostazioni{};
    con_config([&](const Config& c) {
        i.attivo = c.mqtt_attivo;
        strcpy(i.indirizzo, c.mqtt_indirizzo);
        strcpy(i.utente, c.mqtt_utente);
        strcpy(i.password, c.mqtt_password);
        strcpy(i.prefisso, c.mqtt_prefisso);
        i.porta = c.mqtt_porta;
        strcpy(i.nome, c.nome);
        return 0;
    });
}

void comando(const char* argomento, const char* valore) {
    if (!strcmp(argomento, "microfoni")) { // solo i due valori giusti: un messaggio storto non deve accendere i microfoni
        if (!strcmp(valore, "ON")) muto_imposta(false, "mqtt");
        else if (!strcmp(valore, "OFF")) muto_imposta(true, "mqtt");
        s_da_pubblicare = true; // anche se non è cambiato niente: l'interruttore deve tornare al vero
        return;
    }
    Config c = con_config([](const Config& x) { return x; });
    if (!strcmp(argomento, "volume")) {
        char* fine;
        const long v = strtol(valore, &fine, 10);
        if (fine == valore || v < 0 || v > 100) return;
        c.volume = v;
    } else if (!strcmp(argomento, "luce")) c.luce_attiva = !strcmp(valore, "ON");
    else {
        if (!strcmp(argomento, "riavvia")) riavvia_tra(500, "richiesta");
        return;
    }
    config_salva(c);
}

void tasto(const char* valore) {
    if (strcmp(valore, "PRESS")) return;
    char t[64];
    snprintf(t, sizeof t, "%s/tasto/esito", s_base);
    esp_mqtt_client_enqueue(s_cliente, t, esito_nome(tasto_premi(OrigineTasto::Mqtt)), 0, 0, 0, true);
}

void messaggio(const esp_mqtt_event_t& e) {
    // I messaggi conservati dal server si ignorano: sono ordini vecchi. Arrivano interi: il più lungo è di pochi byte.
    char argomento[80], valore[16];
    if (e.retain || e.current_data_offset || e.data_len != e.total_data_len) return;
    if (e.topic_len >= static_cast<int>(sizeof argomento) || e.data_len >= static_cast<int>(sizeof valore)) return;
    memcpy(argomento, e.topic, e.topic_len);
    argomento[e.topic_len] = 0;
    memcpy(valore, e.data, e.data_len);
    valore[e.data_len] = 0;
    const size_t n = strlen(s_base);
    if (strncmp(argomento, s_base, n) || argomento[n] != '/') return;
    char* nome = argomento + n + 1;
    char* fine = strchr(nome, '/');
    if (!fine) return;
    *fine++ = 0;
    if (!strcmp(nome, "tasto") && !strcmp(fine, "comando")) tasto(valore);
    else if (!strcmp(fine, "imposta")) comando(nome, valore);
}

void su_evento(void*, esp_event_base_t, int32_t id, void* dati) {
    const auto& e = *static_cast<esp_mqtt_event_t*>(dati);
    switch (id) {
    case MQTT_EVENT_CONNECTED: {
        char t[64];
        snprintf(t, sizeof t, "%s/+/imposta", s_base);
        esp_mqtt_client_subscribe(s_cliente, t, 0);
        snprintf(t, sizeof t, "%s/tasto/comando", s_base);
        esp_mqtt_client_subscribe(s_cliente, t, 0);
        esp_mqtt_client_publish(s_cliente, s_lwt, "online", 0, 1, 1);
        s_errore = "";
        s_collegato = s_da_annunciare = s_da_pubblicare = true;
        ESP_LOGI(TAG, "collegato");
        break;
    }
    case MQTT_EVENT_DISCONNECTED:
        s_collegato = false;
        if (!*s_errore.load()) s_errore = "Server non raggiungibile.";
        break;
    case MQTT_EVENT_ERROR:
        if (e.error_handle->error_type == MQTT_ERROR_TYPE_CONNECTION_REFUSED) s_errore = "Utente o password rifiutati.";
        else s_errore = "Server non raggiungibile.";
        break;
    case MQTT_EVENT_DATA: messaggio(e); break;
    default: break;
    }
}

void ferma() {
    if (!s_cliente) return;
    if (s_collegato) esp_mqtt_client_publish(s_cliente, s_lwt, "offline", 0, 0, 1);
    esp_mqtt_client_stop(s_cliente);
    esp_mqtt_client_destroy(s_cliente);
    s_cliente = nullptr;
    s_collegato = false;
}

void avvia(const Impostazioni& i) {
    s_errore = "";
    if (!i.attivo) return;
    esp_mqtt_client_config_t c{};
    c.broker.address.hostname = i.indirizzo;
    c.broker.address.port = i.porta;
    c.broker.address.transport = MQTT_TRANSPORT_OVER_TCP;
    c.credentials.client_id = s_id;
    if (i.utente[0]) c.credentials.username = i.utente;
    if (i.password[0]) c.credentials.authentication.password = i.password;
    c.session.last_will.topic = s_lwt;
    c.session.last_will.msg = "offline";
    c.session.last_will.qos = 1;
    c.session.last_will.retain = 1;
    c.session.keepalive = 60;
    c.network.reconnect_timeout_ms = 15000;
    c.network.timeout_ms = 4000;
    c.task.stack_size = 5120;
    c.buffer.size = 512;
    c.buffer.out_size = 1024;
    c.outbox.limit = 8192;
    s_cliente = esp_mqtt_client_init(&c);
    if (!s_cliente) {
        s_errore = "Memoria insufficiente.";
        return;
    }
    esp_mqtt_client_register_event(s_cliente, MQTT_EVENT_ANY, su_evento, nullptr);
    esp_mqtt_client_start(s_cliente);
}

void manda(const char* argomento, const JsonDocument& d, bool conserva) {
    const size_t n = measureJson(d) + 1;
    auto* t = static_cast<char*>(malloc(n));
    if (!t) return;
    serializeJson(d, t, n);
    esp_mqtt_client_enqueue(s_cliente, argomento, t, n - 1, 0, conserva, true);
    free(t);
}

void annuncia() {
    JsonDocument d;
    mqtt_annuncio(d.to<JsonObject>(), s_id, s_base);
    char t[96];
    snprintf(t, sizeof t, "%s/device/%s/config", s_in_uso.prefisso, s_id);
    manda(t, d, true);
}

void pubblica() {
    const Misure m = misure();
    JsonDocument d;
    d["stato"] = stato_nome(stato_attuale());
    con_config([&](const Config& c) {
        d["volume"] = c.volume;
        d["luce"] = c.luce_attiva ? "ON" : "OFF";
        return 0;
    });
    d["microfoni"] = s_muto_detto ? "OFF" : "ON";
    d["segnale"] = rete_dati().rssi;
    d["memoria"] = m.libera / 1024;
    d["temperatura"] = static_cast<int>(m.temperatura_c);
    d["versione"] = sistema_versione();
    d["aggiornamento"] = ota_in_prova() ? "in prova" : ota_annullato() ? "annullato" : "confermato";
    char t[64];
    snprintf(t, sizeof t, "%s/stato", s_base);
    manda(t, d, true);
}
} // namespace

void mqtt_avvia() {
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    snprintf(s_id, sizeof s_id, "alto-%02x%02x%02x%02x%02x%02x", m[0], m[1], m[2], m[3], m[4], m[5]);
    snprintf(s_base, sizeof s_base, "h-buddy/%s", s_id + strlen("alto-"));
    snprintf(s_lwt, sizeof s_lwt, "%s/disponibile", s_base);
    s_config_nuova = true;
    ESP_ERROR_CHECK(esp_event_handler_register(
        EVENTI_ALTO, ESP_EVENT_ANY_ID,
        [](void*, esp_event_base_t, int32_t id, void*) {
            if (id == static_cast<int32_t>(EventoAlto::Configurazione)) s_config_nuova = true;
            if (id == static_cast<int32_t>(EventoAlto::Stato)) s_da_pubblicare = true;
        },
        nullptr));
}

void mqtt_ciclo() {
    static int64_t ultima = 0;
    if (!s_id[0]) return; // in recupero non è avviato
    if (s_config_nuova && rete_dati().collegata) {
        s_config_nuova = false;
        Impostazioni nuove;
        copia(nuove);
        if (!(nuove == s_in_uso)) {
            ferma();
            s_in_uso = nuove; // il client tiene i puntatori a questi testi
            s_attivo = nuove.attivo;
            avvia(s_in_uso);
        }
        s_da_pubblicare = true;
    }
    if (!s_collegato) return;
    if (s_da_annunciare.exchange(false)) annuncia();
    if (const bool muto = voce_misure().muto; muto != s_muto_detto) {
        s_muto_detto = muto;
        s_da_pubblicare = true;
    }
    const int64_t adesso = esp_timer_get_time();
    if (s_da_pubblicare.exchange(false) || adesso - ultima > OGNI) {
        ultima = adesso;
        pubblica();
    }
}

DatiMqtt mqtt_dati() {
    DatiMqtt d{s_attivo, s_collegato, {}};
    strlcpy(d.errore, s_errore.load(), sizeof d.errore);
    return d;
}
