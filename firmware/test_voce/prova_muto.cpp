// Il muto da programma in ogni fase del dialogo.
#include "banco_dialogo.h"

// Muto e ritorno in ogni fase, con risposta che continua, suoni sempre e un solo effetto per cambio.
int main() {
    for (const Fase f : kFasi)
        for (const bool suoni : {false, true}) {
            Banco b;
            b.d.suoni(suoni);
            b.porta(f);
            const bool giro = b.c.giro, coda = b.c.coda;
            if (f != Fase::Muto) {
                b.d.muto(true, b.t); // senza aspettare un passo
                const bool resta = f == Fase::Ferma || f == Fase::SenzaRete || f == Fase::Pensa || f == Fase::Parla || f == Fase::Errore;
                VERO(b.d.muto() && !b.c.ascoltano && b.d.fase() == (resta ? f : Fase::Muto), "%s", fase_nome(f));
                VERO(b.c.fatti.front() == "spegni" && b.c.fatti.back() == "suono4!"); // prima spenti, poi lo dice
                VERO(b.c.fatto("annulla") == (f == Fase::Ascolto) && b.c.fatto("ferma") == (f == Fase::Ascolto), "%s", fase_nome(f));
                if (resta) VERO(b.c.giro == giro && b.c.coda == coda); // la risposta continua
            }
            b.c.fatti.clear();
            b.d.muto(true, b.t);
            VERO(b.c.fatti.empty()); // ripetuto non fa niente
            VERO(!b.d.aspetta_parola());
            b.e(Evento::Parola);
            VERO(!b.c.fatto("inizia:parola"));
            const Fase prima = b.d.fase();
            b.d.muto(false, b.t);
            VERO(!b.d.muto() && b.c.ascoltano && b.c.fatti.front() == "accendi" && b.c.fatti.back() == "suono5!");
            VERO(b.d.fase() == (prima == Fase::Muto ? Fase::Riposo : prima), "%s", fase_nome(prima));
            VERO(!b.c.fatto("inizia:parola") && !b.c.fatto("inizia:tasto") && !b.c.fatto("inizia:seguito")); // riaccesi, non in ascolto
        }
    Banco a; // spenti prima di staccare la corrente
    Dialogo d(a.c);
    a.c.fatti.clear();
    d.muto_all_avvio(true);
    d.passo(a.s, a.t);
    VERO(d.fase() == Fase::Muto && a.c.fatti.empty() && d.tasto(true, a.t) == Pressione::Muto && !a.c.fatto("inizia:tasto"));
    Banco r; // spenti mentre parla: finisce la risposta e non riascolta, anche se era una domanda
    r.porta(Fase::Parla);
    r.d.muto(true, r.t);
    r.e(Evento::RispostaFineRiascolta);
    r.avanti(100);
    VERO(r.d.fase() == Fase::Parla);
    r.s.coda_vuota = r.s.risposta_finita = true;
    r.avanti(2000);
    VERO(r.d.fase() == Fase::Muto && !r.c.fatto("inizia:seguito"));
    Banco p; // durante la risposta il tasto la ferma anche a microfoni spenti
    p.porta(Fase::Parla);
    p.d.muto(true, p.t);
    VERO(p.premi() == Pressione::Fermato && p.d.fase() == Fase::Muto && !p.c.coda);
    Banco g; // senza microfoni vivi da spenti: nessun errore
    g.porta(Fase::Muto);
    g.s.microfoni = false;
    g.avanti(5000);
    VERO(g.d.fase() == Fase::Muto && g.c.fatti.empty() && g.premi() == Pressione::Muto);
    return riuscito();
}
