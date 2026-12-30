#pragma once

#include <ArduinoJson.h>

#include <atomic>

#include "assistente.h"
#include "esp_transport.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "logica.h"

// ---- richieste degli altri moduli, eseguite dal compito di rete
struct Richiesta {
    enum Tipo : uint8_t { Inizia, FineAudio, Annulla, Testo, Abbina, Dimentica, Configurazione } tipo;
    uint32_t giro;
    union {
        char origine[12];
        char* testo; // Testo: da liberare
        char codice[8];
    };
};

// ---- chiave dell'abbinamento (chiave.cpp)
bool chiave_leggi(char uscita[48]);
esp_err_t chiave_scrivi(const char* chiave);
void chiave_cancella();

// ---- WebSocket su TLS (collegamento.cpp). Tutto dal solo compito di rete.
class Collegamento {
public:
    bool apri(const Indirizzo& a, const char*& errore);
    void chiudi();
    bool aperto() const { return ws_ != nullptr; }
    bool manda_json(const JsonDocument& d);
    bool manda_audio(const int16_t* pcm, size_t campioni);
    bool manda_ping();
    enum class Arrivo : uint8_t { Niente, Testo, Audio, Pong, Chiuso };
    // Aspetta al massimo attesa_ms. Testo: messaggio intero in testo(). Audio: pezzo in audio(), anche parziale.
    Arrivo leggi(int attesa_ms);
    char* testo() { return tampone_; }
    size_t lunghezza() const { return n_; }
    int codice_chiusura() const { return codice_; }

private:
    static constexpr size_t TAMPONE = 2304;
    bool manda(int opcode, const char* dati, size_t n);
    esp_transport_handle_t ssl_ = nullptr, ws_ = nullptr;
    char* tampone_ = nullptr;
    size_t n_ = 0, parziale_ = 0, frame_ = 0; // byte del messaggio e del pezzo in arrivo
    int codice_ = 0;
};

// ---- dialogo (dialogo_rete.cpp)
class Dialogo {
public:
    explicit Dialogo(Collegamento& c) : c_(c) {}
    // Restituiscono falso se il collegamento è caduto.
    bool richiesta(const Richiesta& r);
    bool messaggio(JsonDocument& d);
    void audio(const uint8_t* dati, size_t n);
    bool giro(int64_t adesso); // audio in partenza, credito, scadenze
    void caduto();             // la connessione non c'è più
    bool trattiene() const { return sospesi_n_ > 1; } // risposta non ancora accettata dalle casse: non leggere altro
    bool in_ascolto() const { return fase_ == Fase::Ascolto; }

private:
    enum class Fase : uint8_t { Libero, Ascolto, Attesa, Risposta };
    void libera();
    void svuota_sospesi();
    Collegamento& c_;
    Fase fase_ = Fase::Libero;
    uint32_t giro_ = 0;
    bool fine_mandata_ = false;
    int64_t scade_ = 0;
    Credito credito_;
    alignas(2) uint8_t sospesi_[2304]; // un pezzo arrivato e non ancora accettato, più il byte dispari
    size_t sospesi_n_ = 0;
};

// ---- microfono -> rete (uscita.cpp)
bool uscita_prepara();
void uscita_apri(uint32_t giro); // svuota e accetta l'audio di questo giro
size_t uscita_prendi(uint32_t giro, int16_t* pcm, size_t massimo);
bool uscita_finita(uint32_t giro); // vero se «voce» ha chiuso e non resta nulla da mandare
extern std::atomic<uint32_t> g_giro;     // ultimo giro chiesto
extern std::atomic<uint32_t> g_occupato; // giro che tiene il dialogo, 0 = libero
inline void dialogo_libera(uint32_t giro) { g_occupato.compare_exchange_strong(giro, 0); } // non tocca un giro più nuovo

// ---- musica (musica.cpp)
void musica_prepara();
void musica_messaggio(JsonDocument& d);
bool musica_stato_json(JsonDocument& d); // vero se c'è uno stato da mandare a Home Assistant
void musica_ridici();                    // dopo un ricollegamento
