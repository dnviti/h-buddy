#include <cstring>
#include <memory>

#include "interno.h"

size_t ScrittoreAPezzi::write(const uint8_t* dati, size_t n) {
    for (size_t resto = n; resto && esito_ == ESP_OK;) {
        const size_t k = resto < sizeof pezzo_ - n_ ? resto : sizeof pezzo_ - n_;
        memcpy(pezzo_ + n_, dati, k);
        n_ += k;
        dati += k;
        resto -= k;
        if (n_ == sizeof pezzo_) {
            esito_ = httpd_resp_send_chunk(r_, pezzo_, n_);
            n_ = 0;
        }
    }
    return esito_ == ESP_OK ? n : 0;
}

esp_err_t ScrittoreAPezzi::chiudi() {
    if (n_ && esito_ == ESP_OK) esito_ = httpd_resp_send_chunk(r_, pezzo_, n_);
    return esito_ == ESP_OK ? httpd_resp_send_chunk(r_, nullptr, 0) : esito_;
}

esp_err_t rispondi_json(httpd_req_t* r, const JsonDocument& d, const char* esito) {
    httpd_resp_set_status(r, esito);
    httpd_resp_set_type(r, "application/json");
    if (d.overflowed()) {
        httpd_resp_set_status(r, "503 Service Unavailable");
        return httpd_resp_sendstr(r, R"({"errore":"memoria","messaggio":"Memoria insufficiente: riprova."})");
    }
    ScrittoreAPezzi s(r);
    serializeJson(d, s);
    return s.chiudi();
}

esp_err_t rispondi_errore(httpd_req_t* r, const char* esito, const char* codice, const char* messaggio) {
    JsonDocument d;
    d["errore"] = codice;
    d["messaggio"] = messaggio;
    return rispondi_json(r, d, esito);
}

bool leggi_corpo(httpd_req_t* r, JsonDocument& d) {
    constexpr size_t MASSIMO = 4096;
    if (r->content_len == 0 || r->content_len > MASSIMO) {
        // Corpo non letto: si chiude, altrimenti verrebbe preso per la richiesta seguente.
        httpd_resp_set_hdr(r, "Connection", "close");
        rispondi_errore(r, r->content_len ? "413 Content Too Large" : "400 Bad Request", "corpo", "Richiesta vuota o troppo lunga.");
        httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
        return false;
    }
    std::unique_ptr<char, decltype(&free)> testo(static_cast<char*>(malloc(r->content_len)), free);
    if (!testo) {
        rispondi_errore(r, "503 Service Unavailable", "memoria", "Memoria insufficiente: riprova.");
        return false;
    }
    size_t letti = 0;
    while (letti < r->content_len) {
        const int n = httpd_req_recv(r, testo.get() + letti, r->content_len - letti);
        if (n <= 0) {
            httpd_resp_send_err(r, HTTPD_408_REQ_TIMEOUT, nullptr);
            httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
            return false;
        }
        letti += n;
    }
    if (deserializeJson(d, testo.get(), letti, DeserializationOption::NestingLimit(4)) || !d.is<JsonObject>()) {
        rispondi_errore(r, "400 Bad Request", "json", "Richiesta non leggibile.");
        return false;
    }
    return true;
}
