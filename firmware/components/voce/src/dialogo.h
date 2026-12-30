// Macchina a stati del dialogo. Nessuna dipendenza dalla scheda: si prova tutta su PC.
#pragma once

#include <cstdint>

#include "suoni.h"

namespace voce {

enum class Fase : uint8_t {
    Ferma,     // avvio, configurazione o aggiornamento: comanda «sistema»
    SenzaRete, // assistente non collegato
    Muto,      // microfoni spenti dalla persona
    Riposo,    // aspetta la parola o il tasto
    Ascolto,   // manda la voce
    Pensa,     // aspetta la risposta
    Parla,     // suona la risposta
    Pausa,     // risposta finita: lascia spegnere l'eco della stanza, poi riascolta
    Errore,    // mostra l'errore per poco
};
const char* fase_nome(Fase f);

enum class Evento : uint8_t { Parola, Pensa, RispostaInizio, RispostaFine, RispostaFineRiascolta, Ferma, Errore, NonHoSentito };

// Che cosa ha fatto una pressione del tasto, vero o a distanza.
enum class Pressione : uint8_t { Ascolta, Annullato, Fermato, Muto, SenzaMicrofoni, Occupato, SenzaRete };

// Che cosa fa la macchina sul resto del firmware. Nessuna di queste può attendere.
class Comandi {
public:
    virtual bool inizia(const char* origine) = 0;
    virtual void fine_audio() = 0;
    virtual void annulla() = 0;
    virtual void prepara_risposta() = 0;
    virtual void fine_risposta() = 0;
    virtual void ferma_risposta() = 0;
    virtual void microfoni(bool accesi) = 0;
    virtual void suona(Suono s, bool sempre = false) = 0; // `sempre`: si sente anche a volume zero

protected:
    ~Comandi() = default;
};

struct Situazione {
    bool bloccato = false;       // «sistema» occupa la scheda
    bool pronto = false;         // assistente collegato
    bool microfoni = false;      // almeno uno vivo
    bool coda_vuota = true;      // niente da suonare in memoria
    bool risposta_finita = true; // le casse hanno suonato tutto
    bool musica_fuori = false;   // la musica va a una cassa Bluetooth
    bool toglie_eco = false;     // si può interrompere a voce mentre parla
};

class Dialogo {
public:
    // Tempi massimi, in millisecondi: più lunghi di quelli di Home Assistant, che così decide per primo.
    static constexpr uint32_t kAscolto = 20'000;
    static constexpr uint32_t kPensa = 180'000;
    static constexpr uint32_t kVuoto = 45'000;  // risposta iniziata ma niente audio
    static constexpr uint32_t kUltimi = 10'000; // dalla fine dell'audio al silenzio
    static constexpr uint32_t kPausa = 300;      // spegne la musica e l'eco della stanza
    static constexpr uint32_t kPausaFuori = 900; // di più se la musica esce dal Bluetooth, che la suona in ritardo
    static constexpr uint32_t kErrore = 2'000;

    explicit Dialogo(Comandi& comandi) : c_(comandi) {}

    void suoni(bool attivi) { suoni_ = attivi; }
    void evento(Evento e, uint32_t adesso);
    // Una sola logica per il tasto vero e per quelli a distanza; questi ultimi si sentono sempre.
    Pressione tasto(bool a_distanza, uint32_t adesso);
    // Vale subito in ogni fase: chiude l'ascolto, non la risposta né la musica. Ripeterlo uguale non fa niente.
    void muto(bool attivo, uint32_t adesso);
    void muto_all_avvio(bool attivo) { muto_ = attivo; } // come l'aveva lasciato la persona: senza suoni
    bool muto() const { return muto_; }
    void passo(const Situazione& s, uint32_t adesso);
    Fase fase() const { return fase_; }
    bool in_dialogo() const { return fase_ >= Fase::Ascolto && fase_ <= Fase::Pausa; }
    // Finché è vero la musica resta bassa. Dipende solo dalla fase: nessuna uscita può dimenticarla giù.
    bool conversazione() const { return in_dialogo() || fase_ == Fase::Errore; }
    // Si ascolta la risposta a una domanda, che può essere una conferma: niente di ciò che suona la scheda deve
    // poter rispondere al posto della persona. La musica va a zero prima ancora di aprire i microfoni.
    bool musica_zitta() const { return fase_ == Fase::Pausa || (fase_ == Fase::Ascolto && seguito_); }
    // Fasi in cui la parola di attivazione conta.
    bool aspetta_parola() const {
        return fase_ == Fase::Riposo || (s_.toglie_eco && !muto_ && fase_ >= Fase::Pensa && fase_ <= Fase::Pausa);
    }

private:
    void vai(Fase f, uint32_t adesso);
    void riposa(uint32_t adesso);
    void ascolta(const char* origine, uint32_t adesso, bool a_distanza = false);
    void riapri(uint32_t adesso);
    void interrompi(uint32_t adesso);
    void sbaglia(uint32_t adesso);
    bool passato(uint32_t limite, uint32_t adesso) const { return adesso - da_ >= limite; }

    Comandi& c_;
    Situazione s_;
    Fase fase_ = Fase::Ferma;
    uint32_t da_ = 0;
    bool suoni_ = true;
    bool muto_ = false;
    bool finita_ = false;    // arrivata la fine dell'audio
    bool riascolta_ = false;
    bool seguito_ = false;
};

} // namespace voce
