// Il tasto, vero e virtuale: limite di frequenza, stati in cui la voce non c'è, luce, nomi degli esiti.
#include "prova.h"
#include "tasto_logica.h"
#include "tasto_premi.h"

void ora_avanti(int64_t us); // prova_dialogo_rete.cpp

static Stato s_stato = Stato::Riposo;
static EsitoTasto s_risposta = EsitoTasto::Ascolta;
static int s_chiamate, s_a_distanza, s_luce, s_rifiuti;
Stato stato_attuale() { return s_stato; }
EsitoTasto voce_tasto(bool a_distanza) { return s_chiamate++, s_a_distanza += a_distanza, s_risposta; }
void luce_ascolto_da_lontano() { s_luce++; }
void luce_rifiuto_muto() { s_rifiuti++; }

static std::string premi(OrigineTasto o, EsitoTasto risposta = EsitoTasto::Ascolta) {
    s_risposta = risposta;
    s_chiamate = s_a_distanza = s_luce = s_rifiuti = 0;
    return esito_nome(tasto_premi(o));
}

using Azione = TastoLogica::Azione;
// Tiene premuto per `ms` e poi lascia, un passo ogni 20 ms. Torna le azioni in ordine: B breve, M muto, R ripristino.
static std::string tieni(int ms, bool ripristino = true, bool tocco = false, bool premuto_all_avvio = false) {
    TastoLogica t;
    std::string fatte;
    bool pronto_prima = false;
    for (int x = premuto_all_avvio ? 1000 : 0; x < 1000 + ms + 500; x += 20) {
        const bool giu = x >= 1000 && x < 1000 + ms;
        const Azione a = t.passo(x * 1000LL, giu && !tocco, giu && tocco, ripristino);
        if (a != Azione::Niente) fatte += "?BMR"[static_cast<int>(a)];
        // La luce promette il muto solo se lasciando in quel momento il muto cambia davvero.
        const bool pronto = t.muto_pronto(ripristino);
        if (pronto) VERO(!t.avviso_s(ripristino));
        if (a == Azione::Muto) VERO(pronto_prima);
        pronto_prima = pronto;
    }
    return fatte;
}

static void tempi() {
    VERO(tieni(20) == "" && tieni(100) == "B" && tieni(2900) == "B");
    VERO(tieni(3100) == "M" && tieni(5900) == "M");
    for (const int ms : {6000, 6100, 8000, 9900}) VERO(tieni(ms) == ""); // ha rinunciato al ripristino: il muto non cambia
    VERO(tieni(10100) == "R" && tieni(30000) == "R");                    // una volta sola, e niente al rilascio
    VERO(tieni(8000, false) == "M" && tieni(30000, false) == "M");       // ripristino disattivato
    VERO(tieni(100, true, true) == "B" && tieni(4000, true, true) == "" && tieni(30000, true, true) == ""); // piastra sensibile
    for (const int ms : {100, 4000, 30000}) VERO(tieni(ms, true, false, true) == "");                       // premuto già all'accensione
    // Un contatto che rimbalza a metà della pressione non la spezza.
    TastoLogica t;
    int muti = 0, altre = 0;
    for (int x = 0; x < 6000; x += 10) {
        const Azione a = t.passo(x * 1000LL, x >= 500 && x < 4500 && x % 700 > 20, false, true);
        muti += a == Azione::Muto;
        altre += a != Azione::Muto && a != Azione::Niente;
    }
    VERO(muti == 1 && altre == 0);
}

void prova_tasto() {
    tempi();
    const struct { EsitoTasto esito; const char* nome; } ESITI[] = {
        {EsitoTasto::Ascolta, "ascolta"}, {EsitoTasto::Annullato, "annullato"}, {EsitoTasto::Fermato, "fermato"}, {EsitoTasto::Muto, "muto"},
        {EsitoTasto::SenzaMicrofoni, "senza_microfoni"}, {EsitoTasto::Occupato, "occupato"}, {EsitoTasto::SenzaRete, "senza_rete"}};
    for (const OrigineTasto o : {OrigineTasto::Tasto, OrigineTasto::Web, OrigineTasto::Ha, OrigineTasto::Mqtt}) {
        const bool virtuale = o != OrigineTasto::Tasto;
        for (const auto& k : ESITI) {
            ora_avanti(500000);
            VERO(premi(o, k.esito) == k.nome);
            VERO(s_chiamate == 1 && s_a_distanza == virtuale);
            VERO(s_luce == (virtuale && k.esito == EsitoTasto::Ascolta)); // si accende solo se ascolta davvero
            VERO(s_rifiuti == (k.esito == EsitoTasto::Muto));
        }
        for (const Stato s : {Stato::Avvio, Stato::Configurazione, Stato::Aggiornamento}) {
            s_stato = s;
            ora_avanti(500000);
            VERO(premi(o) == "occupato" && s_chiamate == 0);
        }
        s_stato = Stato::Riposo;
    }
    // Una pressione virtuale ogni 500 ms, contando tutti i canali insieme; il tasto vero non ha limite.
    ora_avanti(500000);
    VERO(premi(OrigineTasto::Web) == "ascolta");
    ora_avanti(499999);
    VERO(premi(OrigineTasto::Mqtt) == "occupato" && s_chiamate == 0);
    VERO(premi(OrigineTasto::Tasto, EsitoTasto::Annullato) == "annullato");
    ora_avanti(1); // la pressione rifiutata non allunga l'attesa
    VERO(premi(OrigineTasto::Ha) == "ascolta");
}
