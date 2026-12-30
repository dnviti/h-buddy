#include <cstring>

#include "esp_log.h"
#include "esp_timer.h"
#include "interfaccia/generati/pagina.h"
#include "interno.h"
#include "sistema.h"
#include "web.h"

static const char* TAG = "web";

extern const uint8_t PAGINA_INIZIO[] asm("_binary_pagina_html_gz_start");
extern const uint8_t PAGINA_FINE[] asm("_binary_pagina_html_gz_end");

static bool stesso_host(const char* chiesto, const char* mio, bool con_local) {
    const size_t n = strlen(mio);
    if (!n || strncasecmp(chiesto, mio, n)) return false;
    chiesto += n;
    if (con_local && !strncasecmp(chiesto, ".local", 6)) chiesto += 6;
    if (*chiesto == '.') chiesto++;
    return !*chiesto || !strcmp(chiesto, ":80");
}

static bool host_mio(const char* host) {
    const DatiRete d = rete_dati();
    return stesso_host(host, d.ip, false) || stesso_host(host, d.nome_host, true) || (d.portale && stesso_host(host, "192.168.4.1", false));
}

bool host_giusto(httpd_req_t* r) {
    char host[72];
    return httpd_req_get_hdr_value_str(r, "Host", host, sizeof host) == ESP_OK && host_mio(host);
}

bool origine_giusta(httpd_req_t* r) {
    char origine[80];
    return httpd_req_get_hdr_value_str(r, "Origin", origine, sizeof origine) == ESP_OK && !strncmp(origine, "http://", 7) && host_mio(origine + 7);
}

static esp_err_t pagina(httpd_req_t* r) {
    char etag[40];
    httpd_resp_set_hdr(r, "ETag", PAGINA_ETAG);
    httpd_resp_set_hdr(r, "Cache-Control", "no-cache");
    if (httpd_req_get_hdr_value_str(r, "If-None-Match", etag, sizeof etag) == ESP_OK && !strcmp(etag, PAGINA_ETAG)) {
        httpd_resp_set_status(r, "304 Not Modified");
        return httpd_resp_send(r, nullptr, 0);
    }
    httpd_resp_set_type(r, PAGINA_TIPO);
    httpd_resp_set_hdr(r, "Content-Encoding", PAGINA_COMPRESSIONE);
    httpd_resp_set_hdr(r, "Content-Security-Policy", PAGINA_CSP);
    return httpd_resp_send(r, reinterpret_cast<const char*>(PAGINA_INIZIO), PAGINA_FINE - PAGINA_INIZIO);
}

static esp_err_t pagina_o_portale(httpd_req_t* r) {
    if (!strcmp(r->uri, "/") || !strncmp(r->uri, "/?", 2)) return pagina(r);
    if (strncmp(r->uri, "/api/", 5) && rete_dati().portale) return pagina(r);
    return rispondi_errore(r, "404 Not Found", "percorso", "Pagina inesistente.");
}

esp_err_t gestisci(httpd_req_t* r) {
    const Rotta& rotta = *static_cast<const Rotta*>(r->user_ctx);
    httpd_resp_set_hdr(r, "X-Content-Type-Options", "nosniff");
    if (!host_giusto(r)) {
        if (r->method == HTTP_GET && rete_dati().portale) { // il telefono sta provando se c'è internet
            httpd_resp_set_status(r, "302 Found");
            httpd_resp_set_hdr(r, "Location", "http://192.168.4.1/");
            httpd_resp_set_hdr(r, "Cache-Control", "no-store");
            return httpd_resp_send(r, nullptr, 0);
        }
        httpd_resp_set_hdr(r, "Connection", "close");
        rispondi_errore(r, "421 Misdirected Request", "host", "Apri la pagina con l'indirizzo o il nome di H-Buddy.");
        return ESP_FAIL;
    }
    if (!strncmp(r->uri, "/api/", 5)) httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    if (rotta.accesso == Accesso::Libero) return rotta.funzione(r);

    const bool libera = rotta.accesso == Accesso::Configurazione && !accesso_impostato();
    const Sessione* s = sessione_di(r);
    if (!s && !libera) {
        JsonDocument d;
        d["errore"] = "sessione";
        d["messaggio"] = "Serve l'accesso.";
        d["nome"] = con_config([](const Config& c) { return JsonString(c.nome); });
        rispondi_json(r, d, "401 Unauthorized");
        return r->content_len ? ESP_FAIL : ESP_OK; // ESP_FAIL chiude il collegamento: il corpo non è stato letto
    }
    if (r->method != HTTP_GET && !csrf_giusto(r, s)) {
        rispondi_errore(r, "403 Forbidden", "csrf", "Pagina scaduta: ricaricala.");
        return r->content_len ? ESP_FAIL : ESP_OK;
    }
    return rotta.funzione(r);
}

static const Rotta ROTTE[] = {
    {"/api/accesso", HTTP_POST, Accesso::Libero, api_accesso},
    {"/api/uscita", HTTP_POST, Accesso::Sessione, api_uscita},
    {"/api/stato", HTTP_GET, Accesso::Configurazione, api_stato},
    {"/api/config", HTTP_GET, Accesso::Configurazione, api_config_leggi},
    {"/api/config", HTTP_PATCH, Accesso::Configurazione, api_config_cambia},
    {"/api/reti", HTTP_GET, Accesso::Configurazione, api_reti},
    {"/api/assistente/abbina", HTTP_POST, Accesso::Sessione, api_abbina},
    {"/api/assistente/abbina", HTTP_DELETE, Accesso::Sessione, api_dimentica},
    {"/api/chiedi", HTTP_POST, Accesso::Sessione, api_chiedi},
    {"/api/comando", HTTP_POST, Accesso::Sessione, api_comando},
    {"/api/aggiorna", HTTP_POST, Accesso::Sessione, api_aggiorna},
    {"/api/aggiorna/modelli", HTTP_POST, Accesso::Sessione, api_aggiorna_modelli},
    {"/api/registro", HTTP_GET, Accesso::Sessione, api_registro},
    {"/api/diagnosi", HTTP_GET, Accesso::Sessione, api_diagnosi},
#if CONFIG_ALTO_BLUETOOTH
    {"/api/bluetooth", HTTP_GET, Accesso::Sessione, api_bluetooth_cerca},
    {"/api/bluetooth", HTTP_POST, Accesso::Sessione, api_bluetooth_abbina},
    {"/api/bluetooth", HTTP_DELETE, Accesso::Sessione, api_bluetooth_dimentica},
#endif
    {"/*", HTTP_GET, Accesso::Libero, pagina_o_portale},
};

esp_err_t web_avvia() {
    httpd_config_t c = HTTPD_DEFAULT_CONFIG();
    c.core_id = CORE_RETE;
    c.stack_size = 7168;
    c.max_uri_handlers = sizeof ROTTE / sizeof *ROTTE + 1;
    c.max_resp_headers = 10;
    c.lru_purge_enable = true;
    c.uri_match_fn = httpd_uri_match_wildcard;
    httpd_handle_t server;
    esp_err_t e = httpd_start(&server, &c);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "server non avviato: %s", esp_err_to_name(e));
        return e;
    }
    httpd_uri_t vivo{};
    vivo.uri = "/api/vivo";
    vivo.method = HTTP_GET;
    vivo.handler = vivo_messaggio;
    vivo.is_websocket = true;
    vivo.ws_pre_handshake_cb = vivo_prima;
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &vivo));
    for (const Rotta& rotta : ROTTE) {
        httpd_uri_t u{};
        u.uri = rotta.percorso;
        u.method = rotta.metodo;
        u.handler = gestisci;
        u.user_ctx = const_cast<Rotta*>(&rotta);
        ESP_ERROR_CHECK(httpd_register_uri_handler(server, &u));
    }
    vivo_avvia(server);

    // Battito: se il compito del server si ferma davvero, «salute» riavvia la scheda.
    static esp_timer_handle_t battito;
    esp_timer_create_args_t t{};
    t.name = "battito";
    t.arg = server;
    t.callback = [](void* s) { httpd_queue_work(s, [](void*) { salute_web_pronto(); }, nullptr); };
    ESP_ERROR_CHECK(esp_timer_create(&t, &battito));
    return esp_timer_start_periodic(battito, 5000000);
}
