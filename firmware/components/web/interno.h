// Pezzi comuni del server web. Tutte le funzioni girano nel compito del server, tranne dove scritto.
#pragma once

#include <ArduinoJson.h>

#include "esp_http_server.h"

// ---- accesso richiesto da una rotta
enum class Accesso : uint8_t {
    Libero,
    Sessione,      // serve la sessione; sulle scritture anche il token
    Configurazione // come Sessione, ma finché non c'è una password risponde a tutti
};
struct Rotta {
    const char* percorso;
    httpd_method_t metodo;
    Accesso accesso;
    esp_err_t (*funzione)(httpd_req_t* r);
};
esp_err_t gestisci(httpd_req_t* r); // user_ctx = Rotta

// ---- sessioni (sessioni.cpp)
struct Sessione {
    char cookie[33];
    char csrf[33];
    int64_t scade_us; // 0 = libera
};
Sessione* sessione_di(httpd_req_t* r); // nullptr se manca o è scaduta; altrimenti la prolunga
const Sessione* sessione_apri(httpd_req_t* r); // aggiunge anche il cookie alla risposta
void sessione_chiudi(httpd_req_t* r);
void sessioni_chiudi_tutte();
bool sessione_attiva(const char* cookie);
const char* csrf_configurazione();
bool csrf_giusto(httpd_req_t* r, const Sessione* s);
// Tentativi di password, contati per indirizzo di chi chiama.
int tentativi_attesa_s(httpd_req_t* r); // 0 = può provare
int tentativi_sbagliato(httpd_req_t* r); // quanti ne restano prima del blocco
void tentativi_azzera(httpd_req_t* r);

// ---- risposte (risposte.cpp)
esp_err_t rispondi_json(httpd_req_t* r, const JsonDocument& d, const char* esito = "200 OK");
esp_err_t rispondi_errore(httpd_req_t* r, const char* esito, const char* codice, const char* messaggio);
// Legge il corpo come oggetto JSON. Se torna false ha già risposto.
bool leggi_corpo(httpd_req_t* r, JsonDocument& d);
class ScrittoreAPezzi { // adatto a serializeJson: manda a pezzi, senza tenere tutta la risposta in memoria
public:
    explicit ScrittoreAPezzi(httpd_req_t* r) : r_(r) {}
    size_t write(uint8_t c) { return write(&c, 1); }
    size_t write(const uint8_t* dati, size_t n);
    esp_err_t chiudi();

private:
    httpd_req_t* r_;
    size_t n_ = 0;
    esp_err_t esito_ = ESP_OK;
    char pezzo_[512];
};

// ---- rotte
esp_err_t api_accesso(httpd_req_t* r);
esp_err_t api_uscita(httpd_req_t* r);
esp_err_t api_stato(httpd_req_t* r);
esp_err_t api_registro(httpd_req_t* r);
esp_err_t api_diagnosi(httpd_req_t* r);
esp_err_t api_config_leggi(httpd_req_t* r);
esp_err_t api_config_cambia(httpd_req_t* r);
esp_err_t api_reti(httpd_req_t* r);
esp_err_t api_abbina(httpd_req_t* r);
esp_err_t api_dimentica(httpd_req_t* r);
esp_err_t api_chiedi(httpd_req_t* r);
esp_err_t api_comando(httpd_req_t* r);
esp_err_t api_aggiorna(httpd_req_t* r);         // firmware
esp_err_t api_aggiorna_modelli(httpd_req_t* r); // modelli vocali
esp_err_t api_bluetooth_cerca(httpd_req_t* r); // solo con CONFIG_ALTO_BLUETOOTH
esp_err_t api_bluetooth_abbina(httpd_req_t* r);
esp_err_t api_bluetooth_dimentica(httpd_req_t* r);

// ---- dal vivo (vivo.cpp)
esp_err_t vivo_prima(httpd_req_t* r); // controllo prima di accettare il WebSocket
esp_err_t vivo_messaggio(httpd_req_t* r);
void vivo_avvia(httpd_handle_t server);

// ---- controllo del nome chiamato (server.cpp): ferma il DNS rebinding
bool host_giusto(httpd_req_t* r);
bool origine_giusta(httpd_req_t* r);
