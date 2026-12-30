#include <cstring>

#include "assistente.h"
#include "interno.h"
#include "sistema.h"
#include "tasto_premi.h"

static esp_err_t fatto(httpd_req_t* r, const char* esito = "200 OK") {
    JsonDocument d;
    d.to<JsonObject>();
    return rispondi_json(r, d, esito);
}

esp_err_t api_abbina(httpd_req_t* r) {
    char codice[7];
    int scade = 0;
    if (!con_config([](const Config& c) { return c.assistente_indirizzo[0]; }))
        return rispondi_errore(r, "409 Conflict", "assistente", "Prima scrivi l'indirizzo di Home Assistant.");
    if (assistente_abbina(codice, &scade) != ESP_OK)
        return rispondi_errore(r, "409 Conflict", "assistente", "H-Buddy non raggiunge Home Assistant: controlla rete e indirizzo.");
    JsonDocument d;
    d["codice"] = codice;
    d["scade_s"] = scade;
    return rispondi_json(r, d);
}

esp_err_t api_dimentica(httpd_req_t* r) {
    assistente_dimentica();
    return fatto(r);
}

esp_err_t api_chiedi(httpd_req_t* r) {
    JsonDocument d;
    if (!leggi_corpo(r, d)) return ESP_OK;
    const char* testo = d["testo"] | "";
    size_t caratteri = 0;
    for (const char* p = testo; *p; p++) caratteri += (static_cast<uint8_t>(*p) & 0xC0) != 0x80;
    if (caratteri == 0 || caratteri > 500) return rispondi_errore(r, "400 Bad Request", "testo", "Scrivi una domanda, al massimo 500 caratteri.");
    if (!assistente_pronto()) return rispondi_errore(r, "409 Conflict", "assistente", "L'assistente non è collegato.");
    if (!assistente_testo(testo)) return rispondi_errore(r, "409 Conflict", "occupato", "Sta già rispondendo: aspetta o premi ferma.");
    return fatto(r, "202 Accepted");
}

static esp_err_t ripristina(httpd_req_t* r, const char* password) {
    if (tentativi_attesa_s(r)) return rispondi_errore(r, "429 Too Many Requests", "attesa", "Troppi tentativi: aspetta un po'.");
    if (!accesso_verifica(password)) {
        tentativi_sbagliato(r);
        return rispondi_errore(r, "400 Bad Request", "password", "Password sbagliata.");
    }
    if (config_cancella() != ESP_OK) return rispondi_errore(r, "500 Internal Server Error", "memoria", "Non sono riuscito a cancellare.");
    riavvia_tra(1000, "ripristino");
    return fatto(r);
}

esp_err_t api_comando(httpd_req_t* r) {
    JsonDocument d;
    if (!leggi_corpo(r, d)) return ESP_OK;
    const char* azione = d["azione"] | "";
    if (!strcmp(azione, "volume")) {
        const int valore = d["valore"] | -1;
        if (valore < 0 || valore > 100) return rispondi_errore(r, "400 Bad Request", "valore", "Il volume va da 0 a 100.");
        Config c = con_config([](const Config& x) { return x; });
        c.volume = valore;
        if (config_salva(c) != ESP_OK) return rispondi_errore(r, "500 Internal Server Error", "salvataggio", "Non sono riuscito a salvare.");
    } else if (!strcmp(azione, "muto")) {
        if (!d["attivo"].is<bool>()) return rispondi_errore(r, "400 Bad Request", "attivo", "Serve sì o no.");
        const bool attivo = d["attivo"];
        if (!muto_imposta(attivo, "web"))
            return rispondi_errore(r, "503 Service Unavailable", "muto", attivo ? "Non ho la conferma che i microfoni siano spenti: riprova o stacca il cavo." : "Non sono riuscito a riaccendere i microfoni: riprova.");
        d.clear();
        d["muto"] = voce_misure().muto;
        return rispondi_json(r, d);
    } else if (!strcmp(azione, "tasto")) {
        d.clear();
        d["esito"] = esito_nome(tasto_premi(OrigineTasto::Web));
        return rispondi_json(r, d);
    } else if (!strcmp(azione, "ferma")) voce_ferma();
    else if (!strcmp(azione, "prova_suono")) voce_prova_suono("prova");
    else if (!strcmp(azione, "identifica")) {
        luce_identifica();
        voce_prova_suono("identifica");
    } else if (!strcmp(azione, "musica_pausa")) musica_pausa(true);
    else if (!strcmp(azione, "musica_riprendi")) musica_pausa(false);
    else if (!strcmp(azione, "musica_ferma")) musica_ferma();
    else if (!strcmp(azione, "riavvia")) riavvia_tra(1000, "richiesta");
    else if (!strcmp(azione, "ripristina")) return ripristina(r, d["password"] | "");
    else return rispondi_errore(r, "400 Bad Request", "azione", "Comando sconosciuto.");
    return fatto(r);
}
