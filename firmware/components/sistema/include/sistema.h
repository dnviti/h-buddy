// Servizi della scheda usati da «web», «assistente» e «main».
#pragma once

#include <cstddef>
#include <cstdint>

#include "comune.h"
#include "config.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

// ---- blocco a durata di vita
class Blocco {
public:
    explicit Blocco(SemaphoreHandle_t m) : m_(m) { xSemaphoreTake(m_, portMAX_DELAY); }
    ~Blocco() { xSemaphoreGive(m_); }
    Blocco(const Blocco&) = delete;
    Blocco& operator=(const Blocco&) = delete;

private:
    SemaphoreHandle_t m_;
};

// ---- configurazione (config_nvs.cpp)
extern SemaphoreHandle_t g_blocco_config;
extern Config g_config; // solo dentro con_config()
template <class F> auto con_config(F f) {
    Blocco b(g_blocco_config);
    return f(static_cast<const Config&>(g_config));
}
esp_err_t config_carica();
esp_err_t config_salva(const Config& nuova); // scrive solo ciò che cambia e manda EventoAlto::Configurazione
ConfigVoce config_voce();
esp_err_t config_cancella(); // ripristino di fabbrica: password e abbinamento compresi

// ---- password della pagina (accesso.cpp)
bool accesso_impostato();
bool accesso_verifica(const char* password); // lento apposta: PBKDF2
esp_err_t accesso_imposta(const char* password);

// ---- identità (sistema.cpp): il MAC identifica la scheda, non la autentica
struct Mac {
    char testo[18]; // "aa:bb:cc:dd:ee:ff"
};
Mac sistema_mac();

// ---- rete (rete.cpp, portale.cpp, reti_viste.cpp)
struct DatiRete {
    bool collegata;
    bool portale; // punto di accesso acceso
    char ssid[33];
    char ip[16];
    int8_t rssi;
    char mac[18];
    char nome_host[33];
    const char* errore; // nullptr, "password", "non_trovata", "indirizzo"
};
esp_err_t rete_avvia();
void rete_ciclo(); // dal compito «sistema»
DatiRete rete_dati();
void rete_metti_json_reti(JsonObject uscita); // avvia anche una ricerca, se quella che c'è è vecchia

// ---- orologio
void orologio_avvia();
bool orologio_pronto();

// ---- avvii, salute, recupero (salute.cpp)
void salute_avvio(); // per primo: conta i riavvii e decide il recupero
bool in_recupero();
const char* riavvio_motivo();
uint32_t riavvio_numero();
void riavvia_tra(uint32_t ms, const char* motivo); // "richiesta" | "aggiornamento" | "ripristino"
void salute_ciclo();
void salute_web_pronto();    // battito del server web, ogni pochi secondi
void salute_moduli_pronti(); // tutti i moduli avviati: serve a confermare un firmware nuovo
struct Misure {
    uint32_t libera, minima, blocco;
    int8_t cpu[2]; // -1 se non misurata
    float temperatura_c;
};
Misure misure();

// ---- aggiornamento (ota.cpp)
esp_err_t ota_inizia(size_t grandezza, const char** messaggio);
esp_err_t ota_scrivi(const uint8_t* dati, size_t n, const char** messaggio);
esp_err_t ota_finisci(const char** messaggio); // poi la scheda riparte da sola
void ota_annulla();
bool ota_in_prova();
bool ota_annullato(); // l'ultimo firmware caricato non è quello in uso

// ---- modelli vocali (modelli.cpp): stesse regole
bool modelli_aggiornabili();
esp_err_t modelli_inizia(size_t grandezza, const char** messaggio);
esp_err_t modelli_scrivi(const uint8_t* dati, size_t n, const char** messaggio);
esp_err_t modelli_finisci(const char** messaggio);
void modelli_annulla();

// ---- registro circolare, sopravvive ai riavvii senza corrente (registro.cpp)
void registro_avvia();
// Chiama `riga` per ogni riga, dalla più vecchia; il testo vale solo durante la chiamata.
void registro_leggi(void (*riga)(void* arg, const char* testo, size_t n), void* arg);

// ---- diagnosi
void diagnosi_in_json(JsonObject uscita); // senza segreti

// ---- muto dei microfoni (muto.cpp): resta dopo un riavvio. Vero solo se è fatto e salvato; lo stato è voce_misure().muto
bool muto_imposta(bool attivo, const char* origine);

// ---- luce, tasto, mqtt
void luce_avvia();
void luce_ciclo();
void luce_identifica();
void luce_prova(uint8_t r, uint8_t g, uint8_t b, uint32_t ms); // colore fisso, per il banco di prova
void tasto_avvia();
void tasto_ciclo();
void mqtt_avvia();
void mqtt_ciclo();
struct DatiMqtt {
    bool attivo, collegato;
    char errore[48]; // vuoto se tutto va bene
};
DatiMqtt mqtt_dati();

// ---- avvio di tutto
void sistema_avvia();
const char* sistema_versione();
