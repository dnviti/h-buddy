// WebSocket della pagina: misure ogni 100 ms solo se qualcuno guarda, più domanda, risposta ed errori.
#include <atomic>
#include <cstring>

#include "esp_timer.h"
#include "interno.h"
#include "lwip/sockets.h"
#include "sistema.h"

namespace {
constexpr int MASSIMO = 3;
struct Ospite {
    int fd = -1;
    char cookie[33];
};
Ospite s_ospiti[MASSIMO]; // solo nel compito del server
httpd_handle_t s_server;
esp_timer_handle_t s_ritmo;
std::atomic<bool> s_in_coda{false}, s_qualcuno{false};

bool puo_ricevere(int fd) { // un telefono addormentato non deve fermare il server
    fd_set scrittura;
    FD_ZERO(&scrittura);
    FD_SET(fd, &scrittura);
    timeval subito{};
    return select(fd + 1, nullptr, &scrittura, nullptr, &subito) == 1;
}

void manda_a_tutti(const char* testo, size_t n) {
    httpd_ws_frame_t f{};
    f.type = HTTPD_WS_TYPE_TEXT;
    f.final = true;
    f.payload = reinterpret_cast<uint8_t*>(const_cast<char*>(testo));
    f.len = n;
    bool qualcuno = false;
    for (Ospite& o : s_ospiti) {
        if (o.fd < 0) continue;
        if (httpd_ws_get_fd_info(s_server, o.fd) != HTTPD_WS_CLIENT_WEBSOCKET) {
            o.fd = -1;
            continue;
        }
        if (!sessione_attiva(o.cookie)) {
            httpd_sess_trigger_close(s_server, o.fd);
            o.fd = -1;
            continue;
        }
        qualcuno = true;
        if (puo_ricevere(o.fd) && httpd_ws_send_frame_async(s_server, o.fd, &f) != ESP_OK) httpd_sess_trigger_close(s_server, o.fd);
    }
    if (!qualcuno) {
        s_qualcuno = false;
        esp_timer_stop(s_ritmo);
    }
}

void manda_misure(void*) {
    s_in_coda = false;
    const MisureVoce v = voce_misure();
    char direzione[16] = "null", microfoni[32] = "", livelli[40] = "";
    if (v.direzione_valida) snprintf(direzione, sizeof direzione, "%.1f", v.direzione_gradi);
    for (int i = 0, a = 0, b = 0; i < v.quanti_microfoni && i < 4; i++) {
        a += snprintf(microfoni + a, sizeof microfoni - a, "%s%s", i ? "," : "", v.microfoni[i] ? "true" : "false");
        b += snprintf(livelli + b, sizeof livelli - b, "%s%.1f", i ? "," : "", v.livello_db[i]);
    }
    char t[256];
    const int n = snprintf(t, sizeof t,
                           "{\"tipo\":\"misure\",\"stato\":\"%s\",\"microfoni\":[%s],\"livelli\":[%s],\"direzione\":%s,\"muto\":%s,\"fiducia\":%.2f}",
                           stato_nome(stato_attuale()), microfoni, livelli, direzione, v.muto ? "true" : "false", v.fiducia_parola);
    if (n > 0 && n < static_cast<int>(sizeof t)) manda_a_tutti(t, n);
}

void ritmo(void*) {
    if (!s_in_coda.exchange(true) && httpd_queue_work(s_server, manda_misure, nullptr) != ESP_OK) s_in_coda = false;
}

void su_evento(void*, esp_event_base_t, int32_t id, void* dati) {
    if (!s_qualcuno) return;
    JsonDocument d;
    switch (static_cast<EventoAlto>(id)) {
    case EventoAlto::TestoDomanda:
    case EventoAlto::TestoRisposta:
        d["tipo"] = static_cast<EventoAlto>(id) == EventoAlto::TestoDomanda ? "testo_domanda" : "testo_risposta";
        d["testo"] = static_cast<const char*>(dati);
        break;
    case EventoAlto::Errore:
        d["tipo"] = "errore";
        d["codice"] = static_cast<const DatiErrore*>(dati)->codice;
        d["messaggio"] = static_cast<const DatiErrore*>(dati)->messaggio;
        break;
    default: return;
    }
    const size_t n = measureJson(d) + 1;
    auto* testo = static_cast<char*>(malloc(n));
    if (!testo) return;
    serializeJson(d, testo, n);
    const auto manda = [](void* arg) {
        auto* t = static_cast<char*>(arg);
        manda_a_tutti(t, strlen(t));
        free(t);
    };
    if (httpd_queue_work(s_server, manda, testo) != ESP_OK) free(testo);
}
} // namespace

esp_err_t vivo_prima(httpd_req_t* r) {
    if (!host_giusto(r) || !origine_giusta(r)) {
        rispondi_errore(r, "403 Forbidden", "origine", "Collegamento non permesso.");
        return ESP_FAIL;
    }
    const Sessione* s = sessione_di(r);
    if (!s) {
        rispondi_errore(r, "401 Unauthorized", "sessione", "Serve l'accesso.");
        return ESP_FAIL;
    }
    for (Ospite& o : s_ospiti)
        if (o.fd >= 0 && httpd_ws_get_fd_info(s_server, o.fd) != HTTPD_WS_CLIENT_WEBSOCKET) o.fd = -1;
    for (Ospite& o : s_ospiti) {
        if (o.fd >= 0) continue;
        o.fd = httpd_req_to_sockfd(r);
        strcpy(o.cookie, s->cookie);
        s_qualcuno = true;
        if (!esp_timer_is_active(s_ritmo)) esp_timer_start_periodic(s_ritmo, 100000);
        return ESP_OK;
    }
    rispondi_errore(r, "503 Service Unavailable", "troppi", "Troppe pagine aperte.");
    return ESP_FAIL;
}

esp_err_t vivo_messaggio(httpd_req_t* r) {
    if (r->method == HTTP_GET) return ESP_OK;
    // La pagina non manda comandi da qui: si legge e si butta, con un limite.
    uint8_t cestino[128];
    httpd_ws_frame_t f{};
    f.payload = cestino;
    const esp_err_t e = httpd_ws_recv_frame(r, &f, 0);
    if (e != ESP_OK || f.len > sizeof cestino) return ESP_FAIL;
    return f.len ? httpd_ws_recv_frame(r, &f, sizeof cestino) : ESP_OK;
}

void vivo_avvia(httpd_handle_t server) {
    s_server = server;
    esp_timer_create_args_t t{};
    t.name = "vivo";
    t.callback = ritmo;
    ESP_ERROR_CHECK(esp_timer_create(&t, &s_ritmo));
    ESP_ERROR_CHECK(esp_event_handler_register(EVENTI_ALTO, ESP_EVENT_ANY_ID, su_evento, nullptr));
}
