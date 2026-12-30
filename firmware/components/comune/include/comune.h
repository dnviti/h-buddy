// Contratto interno tra i moduli del firmware: vedi documenti/protocollo.md.
// I moduli si parlano solo con queste funzioni e con gli eventi EVENTI_ALTO.
#pragma once

#include <cstddef>
#include <cstdint>

#include "esp_err.h"
#include "esp_event.h"
#include "scheda.h" // piedini e nome della scheda: firmware/schede/<scheda>/

// Rete, web e servizi sul core 0; audio e parola di attivazione sul core 1.
constexpr int CORE_RETE = 0;
constexpr int CORE_AUDIO = 1;

// ------------------------------------------------------------------ stato
enum class Stato : uint8_t { Avvio, Configurazione, SenzaRete, Riposo, Ascolto, Pensa, Parla, Muto, Errore, Aggiornamento };

// Avvio, Configurazione e Aggiornamento li mette e li toglie solo «sistema»; gli altri li mette «voce».
Stato stato_attuale();
void stato_imposta(Stato nuovo); // da qualunque compito; manda EventoAlto::Stato se cambia
const char* stato_nome(Stato s); // minuscolo, per API e MQTT: "senza_rete"

// ----------------------------------------------------------------- eventi
ESP_EVENT_DECLARE_BASE(EVENTI_ALTO);
enum class EventoAlto : int32_t {
    Stato,         // dati: Stato
    TestoDomanda,  // dati: testo UTF-8 con lo zero finale
    TestoRisposta, // dati: testo UTF-8 con lo zero finale
    Errore,        // dati: DatiErrore
    Configurazione // la configurazione è cambiata; nessun dato
};
struct DatiErrore {
    char codice[24];
    char messaggio[104];
};
// Pubblica sul ciclo di eventi predefinito. Non aspetta: se la coda è piena l'evento si perde e torna false.
bool evento_manda(EventoAlto evento, const void* dati = nullptr, size_t lunghezza = 0);
bool evento_testo(EventoAlto evento, const char* testo); // oltre 1500 byte taglia, senza spezzare un carattere
bool evento_errore(const char* codice, const char* messaggio);

// ----------------------------------------------- «assistente»: chi chiama è «voce» (o «web» per il testo)
bool assistente_pronto();
bool assistente_inizia(const char* origine);         // "parola" | "tasto" | "web" | "seguito"
bool assistente_audio(const int16_t* pcm, size_t n); // 16 kHz mono, n campioni; mai bloccante
void assistente_fine_audio();
void assistente_annulla(); // non chiama voce_ferma() né voce_errore(); subito dopo si può ricominciare
bool assistente_testo(const char* domanda);

// ----------------------------------------------- «voce»: chi chiama è «assistente»
void voce_risposta_inizio(uint32_t frequenza);            // 16000
size_t voce_risposta_audio(const int16_t* pcm, size_t n); // campioni accettati; mai bloccante
size_t voce_risposta_spazio();                            // campioni che entrerebbero adesso: serve per «credito»
void voce_risposta_fine(bool riascolta);
void voce_pensa();
void voce_errore(const char* codice);
void voce_ferma();

// ----------------------------------------------- «voce»: chi chiama è «sistema», «web» o «main»
struct ConfigVoce {
    uint8_t volume;         // 0-100
    uint8_t volume_massimo; // 0-100
    uint8_t guadagno_db;    // 0-36
    bool suoni;             // suono di inizio e fine ascolto
    bool parola_attiva;
    uint8_t sensibilita; // 0-100
    char modello[24];
    uint8_t musica_durante_dialogo; // 0-100: guadagno della musica finché la conversazione è aperta
    uint8_t volume_musica;          // 0-100, rispetto al volume generale
    uint8_t elaborazione;           // 0 automatica, 1 voce lontana, 2 voci separate; solo se SCHEDA_ECO, dal riavvio della voce
    uint8_t microfoni_usati;        // 2, 3 o 4: quanti usarne se la scheda ne ha di più; solo se SCHEDA_ECO, dal riavvio della voce
    bool clock_microfoni_ridotto;   // 2,048 MHz invece di 3,072: rimedio per fili lunghi; solo se SCHEDA_ECO, subito fuori dal dialogo
    bool interrompibile;            // si può interrompere la risposta parlando; solo se SCHEDA_ECO
    bool muto;                      // vale solo all'avvio: con vero il clock dei microfoni non parte. Dopo c'è voce_muto()
};
struct ModelloParola {
    const char* id;
    const char* nome;
};
struct MisureVoce {
    uint8_t quanti_microfoni; // montati; valgono i primi `quanti_microfoni` degli elenchi
    bool microfoni[4]; // dà segnale
    bool usati[4];     // entra nell'elaborazione, secondo microfoni_usati
    float livello_db[4]; // -90..0
    float direzione_gradi;
    bool direzione_valida;
    bool muto; // vero solo a clock dei microfoni fermo
    float fiducia_parola;
    uint32_t scartati;
    uint8_t carico[2];   // % di ogni core
    uint8_t tempo_reale; // 0 bene, 1 al limite, 2 non regge: si perdono blocchi audio
};
esp_err_t voce_avvia(const ConfigVoce& c);
void voce_configura(const ConfigVoce& c); // a caldo, da qualunque compito
// Pressione breve: la chiama solo tasto_premi(). In riposo ascolta; in ascolto annulla; mentre pensa o parla ferma.
// a_distanza (web, ha, mqtt): il suono di inizio parte sempre, anche con «suoni» spento o volume a zero.
// Aspetta la decisione del compito della voce, al massimo 300 ms (poi Occupato): intanto la voce può chiamare
// assistente_inizia() e assistente_annulla(), quindi non chiamarla tenendo un blocco che serve a quelle due.
enum class EsitoTasto : uint8_t { Ascolta, Annullato, Fermato, Muto, SenzaMicrofoni, Occupato, SenzaRete };
EsitoTasto voce_tasto(bool a_distanza);
void voce_aggiornamento(bool in_corso);   // OTA: libera audio e modello, poi ripristina
void voce_volume(uint8_t percento);
// Muto da programma, senza attese: da subito l'audio si butta, poi si chiude un ascolto in corso e si ferma il clock dei microfoni.
// Risposta e musica continuano. Se lo stato cambia fa lei il suono. La chiama solo muto_imposta(); la conferma è MisureVoce.muto.
void voce_muto(bool attivo);
void voce_prova_suono(const char* nome);
MisureVoce voce_misure(); // da qualunque compito, senza attese
const ModelloParola* voce_modelli(size_t* quanti);
// Prova del montaggio, solo dal banco: suona circa 2 s dalle casse e misura che cosa arriva a ogni microfono. Aspetta la fine.
// Falso se non si può fare: scheda senza eco, muto, conversazione in corso, audio chiuso.
struct MisuraEco {
    bool valida;               // misurati tutti i microfoni; uno non sentito ha NAN nei due valori
    float ritardo_ms[4];       // dal segnale digitale: pochi ms, simili fra loro; negativo = allineamento sbagliato
    float attenuazione_db[4];  // quanto il microfono sente meno del segnale digitale; non è l'eco tolta
};
bool voce_prova_eco(MisuraEco& m);

// ----------------------------------------------- musica: «assistente» la riceve, «voce» la miscela e la abbassa
struct MisureMusica {
    bool attiva, in_pausa, abbassata;
    uint32_t posizione_ms;
    uint32_t vuoti; // volte in cui la riserva è finita
};
bool voce_musica_inizio(uint32_t frequenza, uint8_t canali);     // 48000, 2
size_t voce_musica_audio(const int16_t* pcm, size_t coppie);    // coppie sinistra-destra accettate; mai bloccante
size_t voce_musica_spazio();                                    // coppie che entrerebbero adesso
void voce_musica_fine();                                        // finisce la riserva e poi si chiude
void voce_musica_pausa(bool in_pausa);
void voce_musica_ferma();
MisureMusica voce_musica_misure();
void voce_musica_uscita(bool esterna);                          // vera: la musica non va alle casse
size_t voce_musica_preleva(int16_t* stereo48k, size_t coppie);  // per l'uscita esterna: già con volume e abbassamento; il resto è silenzio
