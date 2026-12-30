// Configurazione: una struttura, una tabella che descrive ogni campo (JSON, memoria NVS e controlli usano la stessa).
// config.cpp non dipende dalla scheda: si prova sul PC, vedi test/.
#pragma once

#include <ArduinoJson.h>

#include <cstdint>

struct Config {
    char nome[33];
    // rete
    char ssid[33];
    char wifi_password[65];
    char nome_host[33];
    bool ip_fisso;
    char ip[16], maschera[16], gateway[16], dns[16];
    // assistente
    char assistente_indirizzo[97];
    // mqtt
    bool mqtt_attivo;
    char mqtt_indirizzo[65];
    uint16_t mqtt_porta;
    char mqtt_utente[33];
    char mqtt_password[65];
    char mqtt_prefisso[33];
    // audio
    uint8_t volume, volume_massimo, guadagno_db;
    bool suoni;
    uint8_t musica_durante_dialogo;
    bool muto; // si cambia con muto_imposta(), non dalla pagina delle impostazioni
    char elaborazione[12];
    bool interrompibile;
    uint8_t microfoni_usati;
    bool clock_microfoni_ridotto;
    char uscita_musica[10];
    // parola
    bool parola_attiva;
    uint8_t sensibilita;
    char modello[24];
    // luce
    bool luce_attiva;
    uint8_t luminosita;
    bool notte;
    char notte_da[6], notte_a[6];
    uint8_t notte_luminosita;
    // tasto
    char tasto_corto[8];
    bool tasto_ripristino;
    bool tocco;
    uint8_t tocco_soglia;
    // accesso
    uint16_t durata_min;
    bool operator==(const Config&) const = default;
};

enum class Tipo : uint8_t { SiNo, Numero8, Numero16, Testo };
enum class Regola : uint8_t { Nessuna, Obbligatorio, Host, Ip, Https, Ora, Scelta, WifiPassword, Prefisso };

struct Campo {
    const char* sezione;
    const char* nome;
    const char* chiave; // NVS, massimo 15 caratteri: non cambiarla mai, si perderebbe il valore salvato
    Tipo tipo;
    Regola regola;
    bool segreto;
    uint16_t posizione;
    uint16_t minimo;  // per i numeri
    uint16_t massimo; // per i numeri; per i testi la grandezza del campo, zero finale compreso
    const char* scelte; // "a|b|c"
};

extern const Campo CAMPI[];
extern const size_t CAMPI_QUANTI;

void config_predefinita(Config& c, const uint8_t mac[6]);
// Vero se `valore` è il nome che i firmware fino alla 0.3 davano da soli (chiavi «nome» e «nome_host»): solo quello si rinomina.
bool nome_predefinito_vecchio(const char* chiave, const char* valore, const uint8_t mac[6]);
// Segreti solo come {"impostata":true|false}. Non scrive accesso.password né parola.modelli: li aggiunge «web».
void config_in_json(const Config& c, JsonObject uscita);
// Applica a `c` i campi presenti. Errori in `errori` come "sezione.campo": testo; in tal caso `c` va buttata.
// Le chiavi accesso.password e accesso.password_attuale sono saltate: le tratta chi chiama.
bool config_applica(Config& c, JsonObjectConst modifiche, JsonObject errori);
bool testo_ip_valido(const char* t);
// Vero se `minuti` (0-1439) cade tra "HH:MM" e "HH:MM", anche a cavallo della mezzanotte.
bool nella_fascia(int minuti, const char* da, const char* a);
