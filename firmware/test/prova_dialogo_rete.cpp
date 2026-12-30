// Il dialogo con Home Assistant, con rete, voce e orologio finti.
#include <cstring>
#include <deque>
#include <string>
#include <vector>

#include "comune.h"
#include "interno.h"
#include "prova.h"

static int64_t s_ora = 1000000;
int64_t esp_timer_get_time() { return s_ora; }
void ora_avanti(int64_t us) { s_ora += us; }
std::atomic<uint32_t> g_giro{0}, g_occupato{0};

// ---- rete finta: ricorda ciò che parte
static std::vector<std::string> s_mandati;
static size_t s_audio_mandato = 0;
static bool s_rete_su = true;
bool Collegamento::manda_json(const JsonDocument& d) {
    std::string t;
    serializeJson(d, t);
    s_mandati.push_back(t);
    return s_rete_su;
}
bool Collegamento::manda_audio(const int16_t*, size_t n) { return s_audio_mandato += n, s_rete_su; }

// ---- microfono finto
static size_t s_microfono = 0;
static bool s_chiuso = false;
size_t uscita_prendi(uint32_t, int16_t*, size_t massimo) {
    const size_t n = s_microfono >= massimo || s_chiuso ? std::min(massimo, s_microfono) : 0;
    s_microfono -= n;
    return n;
}
bool uscita_finita(uint32_t) { return s_chiuso && !s_microfono; }

// ---- voce finta: accetta poco alla volta e controlla che i campioni arrivino interi e in ordine
static std::string s_voce;
static size_t s_spazio = 0;
static int16_t s_atteso = 0;
static bool s_in_ordine = true;
void voce_risposta_inizio(uint32_t) { s_voce += "inizio ", s_atteso = 0; }
size_t voce_risposta_audio(const int16_t* pcm, size_t n) {
    n = std::min(n, s_spazio);
    for (size_t i = 0; i < n; i++) s_in_ordine &= pcm[i] == s_atteso++;
    s_spazio -= n;
    return n;
}
size_t voce_risposta_spazio() { return s_spazio; }
void voce_risposta_fine(bool r) { s_voce += r ? "fine+ " : "fine "; }
void voce_pensa() { s_voce += "pensa "; }
void voce_errore(const char* c) { s_voce += std::string("errore:") + c + " "; }
bool evento_testo(EventoAlto, const char*) { return true; }
bool evento_errore(const char*, const char*) { return true; }

static bool arriva(Dialogo& d, const char* json) {
    JsonDocument j;
    deserializeJson(j, json);
    return d.messaggio(j);
}
static Richiesta richiesta(Richiesta::Tipo t, uint32_t giro) {
    Richiesta r{};
    r.tipo = t;
    r.giro = giro;
    if (t == Richiesta::Inizia) strcpy(r.origine, "tasto");
    return r;
}
static uint32_t prenota() { return g_occupato = ++g_giro; }
static bool mandato(const char* pezzo) {
    for (const auto& m : s_mandati)
        if (m.find(pezzo) != m.npos) return true;
    return false;
}
static void da_capo() { s_mandati.clear(), s_voce.clear(), s_audio_mandato = s_microfono = 0, s_chiuso = false, s_in_ordine = true; }

static void giro_completo() {
    da_capo();
    Collegamento c;
    Dialogo d(c);
    VERO(d.richiesta(richiesta(Richiesta::Inizia, prenota())));
    VERO(s_mandati.back() == R"({"tipo":"inizia","giro":1,"origine":"tasto"})");
    s_microfono = 1500;
    d.giro(s_ora);
    VERO(s_audio_mandato == 1280); // l'avanzo aspetta
    s_chiuso = true;
    d.giro(s_ora);
    VERO(s_audio_mandato == 1500 && mandato("fine_audio"));
    arriva(d, R"({"tipo":"pensa","giro":1})");
    s_spazio = 8000;
    arriva(d, R"({"tipo":"parla","giro":1,"testo":"ciao","frequenza":16000})");
    d.giro(s_ora);
    VERO(s_mandati.back() == R"({"tipo":"credito","giro":1,"byte":16000})");
    // Pezzi di lunghezza dispari, come può spezzarli TLS, e una cassa che si riempie a metà.
    std::vector<int16_t> pcm(3000);
    for (size_t i = 0; i < pcm.size(); i++) pcm[i] = i;
    s_spazio = 100;
    const auto* b = reinterpret_cast<const uint8_t*>(pcm.data());
    for (size_t p = 0; p < 6000;) {
        const size_t n = std::min<size_t>(777, 6000 - p);
        d.audio(b + p, n);
        p += n;
        for (int i = 0; d.trattiene(); i++) {
            VERO(i < 100);
            s_spazio = 50;
            d.giro(s_ora);
        }
    }
    VERO(s_in_ordine && s_atteso == 3000);
    arriva(d, R"({"tipo":"finito","giro":1,"riascolta":true})");
    VERO(s_voce == "pensa inizio fine+ " && g_occupato == 0);
}

static void interruzione() { // annulla e subito un giro nuovo, con le risposte vecchie ancora in viaggio
    da_capo();
    Collegamento c;
    Dialogo d(c);
    const uint32_t vecchio = prenota();
    d.richiesta(richiesta(Richiesta::Inizia, vecchio));
    g_occupato = 0; // assistente_annulla()
    const uint32_t nuovo = prenota();
    char m[96];
    snprintf(m, sizeof m, R"({"tipo":"errore","giro":%u,"codice":"x"})", vecchio);
    arriva(d, m);
    VERO(s_voce.empty()); // un errore vecchio non deve disturbare il giro nuovo
    d.richiesta(richiesta(Richiesta::Annulla, vecchio));
    VERO(mandato("annulla") && g_occupato == nuovo);
    d.richiesta(richiesta(Richiesta::Inizia, nuovo));
    d.richiesta(richiesta(Richiesta::Annulla, vecchio)); // in ritardo: ignorato
    VERO(d.in_ascolto() && g_occupato == nuovo);
    snprintf(m, sizeof m, R"({"tipo":"basta","giro":%u})", vecchio);
    arriva(d, m);
    VERO(d.in_ascolto());
    d.audio(reinterpret_cast<const uint8_t*>("abcd"), 4); // coda della risposta vecchia
    VERO(!d.trattiene());
}

static void guasti() {
    da_capo();
    Collegamento c;
    Dialogo d(c);
    d.richiesta(richiesta(Richiesta::Inizia, prenota()));
    d.caduto();
    VERO(s_voce == "errore:rete " && g_occupato == 0);
    da_capo();
    d.caduto(); // a dialogo chiuso non si dice niente
    VERO(s_voce.empty());

    d.richiesta(richiesta(Richiesta::Inizia, prenota()));
    arriva(d, R"({"tipo":"basta"})"); // senza giro
    arriva(d, R"({"tipo":7,"giro":"x"})");
    VERO(d.in_ascolto());
    s_ora += 120 * 1000000LL;
    d.giro(s_ora);
    VERO(s_voce == "errore:tempo " && g_occupato == 0 && mandato("annulla"));

    da_capo();
    const uint32_t g = prenota();
    d.richiesta(richiesta(Richiesta::Inizia, g));
    char m[96];
    snprintf(m, sizeof m, R"({"tipo":"parla","giro":%u,"frequenza":24000})", g);
    arriva(d, m);
    VERO(s_voce == "errore:formato " && g_occupato == 0);
    s_rete_su = false;
    VERO(!d.richiesta(richiesta(Richiesta::Inizia, prenota()))); // rete caduta: chi chiama deve saperlo
    s_rete_su = true;
}

void prova_dialogo_rete() {
    giro_completo();
    interruzione();
    guasti();
}
