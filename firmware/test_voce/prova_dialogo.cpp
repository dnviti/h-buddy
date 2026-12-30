// Tutte le transizioni del dialogo, e un giro casuale lungo: nessuno stato senza uscita.
#include <random>

#include "banco_dialogo.h"

namespace {

constexpr Evento kEventi[] = {Evento::Parola, Evento::Pensa, Evento::RispostaInizio, Evento::RispostaFine,
                              Evento::RispostaFineRiascolta, Evento::Ferma, Evento::NonHoSentito, Evento::Errore};

// Ogni fase per ogni evento: 81 casi scritti uno per uno.
void tabella() {
    using F = Fase;
    const F attesa[9][9] = {
        // Parola, Tasto, Pensa, Inizio, Fine, FineRiascolta, Ferma, NonHoSentito, Errore
        {F::Ferma, F::Ferma, F::Ferma, F::Ferma, F::Ferma, F::Ferma, F::Ferma, F::Ferma, F::Ferma},
        {F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete, F::SenzaRete},
        {F::Muto, F::Muto, F::Pensa, F::Parla, F::Muto, F::Muto, F::Muto, F::Muto, F::Errore},
        {F::Ascolto, F::Ascolto, F::Pensa, F::Parla, F::Riposo, F::Riposo, F::Riposo, F::Riposo, F::Errore},
        {F::Ascolto, F::Riposo, F::Pensa, F::Parla, F::Ascolto, F::Ascolto, F::Riposo, F::Riposo, F::Errore},
        {F::Pensa, F::Riposo, F::Pensa, F::Parla, F::Parla, F::Parla, F::Riposo, F::Riposo, F::Errore},
        {F::Parla, F::Riposo, F::Parla, F::Parla, F::Parla, F::Parla, F::Riposo, F::Riposo, F::Errore},
        {F::Pausa, F::Riposo, F::Pausa, F::Pausa, F::Pausa, F::Pausa, F::Riposo, F::Riposo, F::Errore},
        {F::Errore, F::Errore, F::Pensa, F::Parla, F::Errore, F::Errore, F::Errore, F::Errore, F::Errore},
    };
    for (size_t f = 0; f < 9; ++f)
        for (size_t i = 0; i < 9; ++i) {
            Banco b;
            b.porta(kFasi[f]);
            const bool dentro = b.d.in_dialogo();
            if (i == 1) b.premi();
            else b.e(kEventi[i == 0 ? 0 : i - 1]);
            VERO(b.d.fase() == attesa[f][i], "%s + evento %zu -> %s", fase_nome(kFasi[f]), i, fase_nome(b.d.fase()));
            // Chi esce dal dialogo chiude sempre il giro e la risposta.
            if (dentro && !b.d.in_dialogo()) VERO(b.c.fatto("annulla") && b.c.fatto("ferma"));
        }
}

// Rete persa, muto, microfoni morti e aggiornamento in ogni fase.
void cambi() {
    for (const Fase f : kFasi) {
        Banco b;
        b.porta(f);
        const bool dentro = b.d.in_dialogo();
        b.s.pronto = false;
        b.avanti(20);
        VERO(b.d.fase() == (f == Fase::Ferma ? f : f == Fase::Errore ? f : Fase::SenzaRete), "%s", fase_nome(f));
        if (dentro) VERO(!b.c.giro && b.c.fatto("suono3"));

        Banco m;
        m.porta(f);
        m.d.muto(true, m.t);
        m.avanti(400);
        const bool resta = f == Fase::Ferma || f == Fase::SenzaRete || f == Fase::Pensa || f == Fase::Parla || f == Fase::Errore;
        VERO(m.d.fase() == (resta ? f : Fase::Muto), "%s", fase_nome(f));

        Banco a;
        a.porta(f);
        a.s.bloccato = true;
        a.avanti(20);
        VERO(a.d.fase() == Fase::Ferma, "%s", fase_nome(f));
        VERO(!a.c.giro);
        a.s = Situazione{false, true, true, true, true};
        a.avanti(20);
        VERO(a.d.fase() == (f == Fase::Muto ? Fase::Muto : Fase::Riposo)); // il muto resta
    }
    Banco b;
    b.porta(Fase::Ascolto);
    b.s.microfoni = false;
    b.avanti(10);
    VERO(b.d.fase() == Fase::Errore);
    b.avanti(2100);
    VERO(b.d.fase() == Fase::Riposo);
    b.premi();
    VERO(b.d.fase() == Fase::Errore && !b.c.giro); // senza microfoni non si apre nessun giro
}

void tempi() {
    Banco b;
    b.porta(Fase::Ascolto);
    b.avanti(Dialogo::kAscolto + 10);
    VERO(b.d.fase() == Fase::Pensa && b.c.fatto("fine_audio"));
    b.avanti(Dialogo::kPensa + 10);
    VERO(b.d.fase() == Fase::Errore && b.c.fatto("annulla"));
    b.avanti(Dialogo::kErrore + 10);
    VERO(b.d.fase() == Fase::Riposo);

    Banco p; // la risposta si interrompe a metà
    p.porta(Fase::Parla);
    p.avanti(60'000); // finché c'è audio non scade
    VERO(p.d.fase() == Fase::Parla);
    p.s.coda_vuota = true;
    p.avanti(Dialogo::kVuoto - 100);
    VERO(p.d.fase() == Fase::Parla);
    p.avanti(200);
    VERO(p.d.fase() == Fase::Errore);

    Banco u; // le casse non finiscono mai
    u.porta(Fase::Parla);
    u.e(Evento::RispostaFine);
    u.avanti(Dialogo::kUltimi + 10);
    VERO(u.d.fase() == Fase::Riposo && u.c.fatto("ferma"));
}

void giri_completi() {
    Banco b;
    b.porta(Fase::Pausa);
    b.avanti(Dialogo::kPausa + 10);
    VERO(b.d.fase() == Fase::Ascolto && b.c.fatto("inizia:seguito"));

    Banco s; // la risposta arrivata tutta si finisce anche se cade la rete, ma non si riascolta
    s.porta(Fase::Parla);
    s.e(Evento::RispostaFineRiascolta);
    s.s.pronto = false;
    s.avanti(500);
    VERO(s.d.fase() == Fase::Parla);
    s.s.coda_vuota = s.s.risposta_finita = true;
    s.avanti(10);
    VERO(s.d.fase() == Fase::SenzaRete);

    Banco r; // l'assistente rifiuta
    r.c.riesce = false;
    r.premi();
    VERO(r.d.fase() == Fase::Errore);

    Banco w; // domanda scritta con i microfoni spenti: risponde e torna muto, senza riascoltare
    w.porta(Fase::Muto);
    w.e(Evento::Pensa);
    w.e(Evento::RispostaInizio);
    w.e(Evento::RispostaFineRiascolta);
    w.avanti(20);
    VERO(w.d.fase() == Fase::Muto && !w.c.fatto("inizia:seguito"));

    Banco z; // suoni spenti
    z.d.suoni(false);
    z.e(Evento::Parola);
    VERO(!z.c.fatto("suono1") && z.d.fase() == Fase::Ascolto);
}

// Il tasto in ogni fase: stesso esito da vicino e da lontano, e ciò che si sente.
void tasto() {
    using P = Pressione;
    const P attesi[9] = {P::Occupato, P::SenzaRete, P::Muto, P::Ascolta, P::Annullato, P::Fermato, P::Fermato, P::Fermato, P::Occupato};
    for (size_t f = 0; f < 9; ++f)
        for (const bool lontano : {false, true})
            for (const bool suoni : {false, true}) {
                Banco b;
                b.d.suoni(suoni);
                b.porta(kFasi[f]);
                const Fase prima = b.d.fase();
                const P esito = b.premi(lontano);
                VERO(esito == attesi[f], "%s: esito %d", fase_nome(kFasi[f]), int(esito));
                const char* segno = lontano ? "!" : "";
                if (esito == P::Ascolta) {
                    VERO(b.d.fase() == Fase::Ascolto && b.c.fatto("inizia:tasto") && b.d.conversazione());
                    VERO(b.c.fatto(std::string("suono1") + segno) == (suoni || lontano));
                } else if (esito == P::Annullato || esito == P::Fermato) {
                    VERO(b.d.fase() == Fase::Riposo && !b.c.giro && !b.c.coda);
                } else {
                    VERO(b.d.fase() == prima && !b.c.fatto("inizia:tasto"));
                    if (esito != P::Occupato) VERO(b.c.fatto(std::string("suono3") + segno));
                }
            }
    Banco s; // senza microfoni e con l'assistente che rifiuta
    s.s.microfoni = false;
    s.avanti(10);
    VERO(s.premi(true) == P::SenzaMicrofoni && s.d.fase() == Fase::Errore && !s.c.giro);
    Banco r;
    r.c.riesce = false;
    VERO(r.premi(true) == P::Occupato && r.d.fase() == Fase::Errore);
    Banco m; // il muto vince: arriva a metà di un ascolto avviato da lontano
    VERO(m.premi(true) == P::Ascolta);
    m.d.muto(true, m.t);
    VERO(m.d.fase() == Fase::Muto && !m.c.giro && m.premi(true) == P::Muto && m.d.fase() == Fase::Muto);
}

// Mentre si aspetta una conferma la scheda non suona musica, e aspetta di più se la musica esce dal Bluetooth.
void silenzio_nel_seguito() {
    for (const bool fuori : {false, true}) {
        Banco b;
        b.s.musica_fuori = fuori;
        b.porta(Fase::Parla);
        VERO(!b.d.musica_zitta());
        b.e(Evento::RispostaFineRiascolta);
        b.avanti(100);
        VERO(b.d.fase() == Fase::Parla && !b.c.fatto("inizia:seguito")); // le casse suonano ancora
        b.s.coda_vuota = b.s.risposta_finita = true;
        b.avanti(10);
        VERO(b.d.fase() == Fase::Pausa && b.d.musica_zitta());
        const uint32_t attesa = fuori ? Dialogo::kPausaFuori : Dialogo::kPausa;
        b.avanti(attesa - 20);
        VERO(b.d.fase() == Fase::Pausa && !b.c.giro);
        b.avanti(30);
        VERO(b.d.fase() == Fase::Ascolto && b.d.musica_zitta() && b.c.fatto("inizia:seguito"));
        b.e(Evento::Pensa);
        VERO(!b.d.musica_zitta() && b.d.conversazione());
    }
    for (const Fase f : kFasi) { // in ogni altra fase la musica bassa si sente ancora
        Banco b;
        b.porta(f);
        VERO(b.d.musica_zitta() == (f == Fase::Pausa), "%s", fase_nome(f));
    }
    Banco i; // interrotto a voce durante la pausa: è un giro nuovo, non una risposta alla domanda
    i.s.toglie_eco = true;
    i.porta(Fase::Pausa);
    i.e(Evento::Parola);
    VERO(i.d.fase() == Fase::Ascolto && !i.d.musica_zitta() && i.c.fatto("inizia:parola"));
}

// Con l'eco tolta si interrompe a voce: il giro vecchio si chiude, poi se ne apre uno nuovo.
void interruzione() {
    for (const Fase f : kFasi) {
        for (const bool eco : {false, true}) {
            Banco b;
            b.s.toglie_eco = eco;
            b.porta(f);
            const bool si = f == Fase::Riposo || (eco && (f == Fase::Pensa || f == Fase::Parla || f == Fase::Pausa));
            VERO(b.d.aspetta_parola() == si, "%s eco %d", fase_nome(f), eco);
            b.e(Evento::Parola);
            VERO(b.d.fase() == (si ? Fase::Ascolto : f), "%s eco %d", fase_nome(f), eco);
            if (si && f != Fase::Riposo) {
                VERO(b.c.fatti[0] == "annulla" && b.c.fatti[1] == "ferma" && b.c.fatti[2] == "inizia:parola");
                VERO(b.c.giro && !b.c.coda);
            }
        }
    }
    // Interrotto mentre risponde, poi un secondo giro completo.
    Banco b;
    b.s.toglie_eco = true;
    b.porta(Fase::Parla);
    b.e(Evento::Parola);
    b.e(Evento::Pensa);
    b.e(Evento::RispostaInizio);
    b.e(Evento::RispostaFine);
    b.s.coda_vuota = b.s.risposta_finita = true;
    b.avanti(20);
    VERO(b.d.fase() == Fase::Riposo);
    // Con i microfoni spenti a metà risposta non si interrompe più a voce.
    b.porta(Fase::Parla);
    b.d.muto(true, b.t);
    b.avanti(10);
    b.e(Evento::Parola);
    VERO(b.d.fase() == Fase::Parla);
}

// Eventi e guasti a caso per ore simulate; poi tutto torna normale e si deve arrivare a riposo da soli.
void a_caso() {
    std::mt19937 g(11);
    const auto dado = [&](int n) { return int(g() % unsigned(n)); };
    bool viste[9] = {};
    for (int giro = 0; giro < 300; ++giro) {
        Banco b;
        for (int i = 0; i < 2000; ++i) {
            if (dado(4) == 0) b.e(kEventi[dado(8)]);
            if (dado(20) == 0) b.premi(dado(2) == 0);
            if (dado(40) == 0) b.s.pronto = dado(4) != 0;
            if (dado(60) == 0) b.d.muto(dado(4) == 0, b.t);
            if (dado(80) == 0) b.s.microfoni = dado(4) != 0;
            if (dado(200) == 0) b.s.bloccato = dado(3) == 0;
            b.s.coda_vuota = dado(2) == 0;
            b.s.risposta_finita = b.s.coda_vuota && dado(2) == 0;
            b.c.riesce = dado(5) != 0;
            b.s.toglie_eco = giro % 2 == 0;
            b.d.passo(b.s, b.t += unsigned(dado(3000)));
            viste[int(b.d.fase())] = true;
            if (b.d.fase() == Fase::Riposo) VERO(!b.c.coda && !b.c.giro);
        }
        b.d.muto(false, b.t);
        b.s = Situazione{false, true, true, true, true};
        b.avanti(Dialogo::kPensa + Dialogo::kVuoto + Dialogo::kErrore);
        VERO(b.d.fase() == Fase::Riposo, "bloccato in %s", fase_nome(b.d.fase()));
    }
    for (const bool v : viste) VERO(v);
}

} // namespace

int main() {
    tabella();
    cambi();
    tempi();
    giri_completi();
    interruzione();
    tasto();
    silenzio_nel_seguito();
    a_caso();
    return riuscito();
}
