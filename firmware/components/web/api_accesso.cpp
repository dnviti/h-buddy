#include "interno.h"
#include "sistema.h"

static esp_err_t bloccato(httpd_req_t* r, int attesa_s) {
    JsonDocument d;
    d["errore"] = "attesa";
    d["messaggio"] = "Troppi tentativi: aspetta un po'.";
    d["attesa_s"] = attesa_s;
    return rispondi_json(r, d, "429 Too Many Requests");
}

esp_err_t api_accesso(httpd_req_t* r) {
    JsonDocument richiesta, d;
    if (!leggi_corpo(r, richiesta)) return ESP_OK;
    if (!accesso_impostato()) return rispondi_errore(r, "409 Conflict", "configurazione", "Prima scegli una password nella configurazione iniziale.");
    if (const int attesa = tentativi_attesa_s(r)) return bloccato(r, attesa);
    const char* password = richiesta["password"] | "";
    if (strlen(password) > 64 || !accesso_verifica(password)) {
        const int restano = tentativi_sbagliato(r);
        if (!restano) return bloccato(r, tentativi_attesa_s(r));
        d["errore"] = "password";
        d["messaggio"] = "Password sbagliata.";
        d["tentativi_rimasti"] = restano;
        return rispondi_json(r, d, "401 Unauthorized");
    }
    tentativi_azzera(r);
    d["csrf"] = sessione_apri(r)->csrf;
    return rispondi_json(r, d);
}

esp_err_t api_uscita(httpd_req_t* r) {
    sessione_chiudi(r);
    httpd_resp_set_hdr(r, "Set-Cookie", "alto=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0");
    JsonDocument d;
    d.to<JsonObject>();
    return rispondi_json(r, d);
}
