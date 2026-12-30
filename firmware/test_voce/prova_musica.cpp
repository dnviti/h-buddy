// Miscelatore a 48 kHz: filtro da 16 kHz, abbassamento e risalita da ogni uscita del dialogo, limite, uscita esterna.
#include <algorithm>
#include <cmath>
#include <functional>
#include <memory>
#include <vector>

#include "dialogo.h"
#include "miscelatore.h"
#include "prova.h"
#include "ricampiona.h"

using namespace voce;

namespace {

constexpr size_t kRiserva = 48 * 2 * 150; // 150 ms

double livello(const std::vector<int16_t>& v, size_t da, size_t a) {
    double e = 0;
    for (size_t i = da; i < a; ++i) e += double(v[i]) * v[i];
    return std::sqrt(e / double(a - da)) / 32767;
}

// Tono di musica senza fine: riempie la riserva a ogni blocco, come una rete veloce.
struct Musicista {
    double hz = 1000, ampiezza = 0.5;
    size_t posto = 0;
    void riempi(Musica& m) {
        std::vector<int16_t> v;
        for (size_t n = std::min<size_t>(m.spazio(), 960); n > 0; n = std::min<size_t>(m.spazio(), 960)) {
            v.resize(2 * n);
            for (size_t i = 0; i < n; ++i) v[2 * i] = v[2 * i + 1] = int16_t(32767 * ampiezza * std::sin(2 * M_PI * hz * double(posto + i) / 48000));
            VERO(m.scrivi(v.data(), n) == n);
            posto += n;
        }
    }
};

struct Sala final : Comandi {
    std::vector<int16_t> memoria = std::vector<int16_t>(kRiserva);
    std::unique_ptr<Miscelatore> m = std::make_unique<Miscelatore>();
    Musicista musicista;
    Dialogo d{*this};
    Situazione s;
    uint32_t t = 1000;
    std::vector<int16_t> uscita; // canale sinistro

    Sala() {
        s.pronto = s.microfoni = s.toglie_eco = true;
        d.suoni(false); // si misura solo la musica
        m->volume(100, 100);
        m->musica().livello_durante(0.1f);
        m->musica().apri(memoria.data(), memoria.size());
        avanti(300);
    }
    bool inizia(const char*) override { return true; }
    void fine_audio() override {}
    void annulla() override {}
    void prepara_risposta() override {}
    void fine_risposta() override {}
    void ferma_risposta() override {}
    void suona(Suono, bool) override {}
    void microfoni(bool) override {} // il suono d'errore coprirebbe la misura

    void avanti(uint32_t ms) {
        int16_t x[2 * kBloccoUscita];
        for (uint32_t i = 0; i < ms; i += 10) {
            d.passo(s, t += 10);
            m->musica().abbassa(d.conversazione());
            m->musica().zitta(d.musica_zitta());
            musicista.riempi(m->musica());
            m->genera(x, nullptr);
            for (size_t k = 0; k < kBloccoUscita; ++k) uscita.push_back(x[2 * k]);
        }
    }
    void e(Evento x) { d.evento(x, t); }
    void premi() { d.tasto(false, t); }
    double ora() const { return livello(uscita, uscita.size() - 4800, uscita.size()); } // ultimi 100 ms
    int scalino() const {
        int massimo = 0;
        for (size_t i = 1; i < uscita.size(); ++i) massimo = std::max(massimo, std::abs(uscita[i] - uscita[i - 1]));
        return massimo;
    }
};

void ogni_uscita() {
    struct Uscita {
        const char* nome;
        std::function<void(Sala&)> f;
    };
    const auto parla = [](Sala& x) {
        x.e(Evento::Pensa);
        x.e(Evento::RispostaInizio);
        x.s.coda_vuota = x.s.risposta_finita = false;
        x.avanti(1000);
    };
    const auto finisci = [](Sala& x) { x.s.coda_vuota = x.s.risposta_finita = true; };
    const std::vector<Uscita> uscite = {
        {"risposta finita", [&](Sala& x) { parla(x); x.e(Evento::RispostaFine); finisci(x); }},
        {"riascolto e silenzio", [&](Sala& x) {
             parla(x);
             x.e(Evento::RispostaFineRiascolta);
             finisci(x);
             x.avanti(1000);
             VERO(x.d.fase() == Fase::Ascolto && x.ora() == 0); // può essere una conferma: silenzio vero
             x.e(Evento::NonHoSentito);
         }},
        {"interrotto a voce, poi annullato", [&](Sala& x) { parla(x); x.e(Evento::Parola); x.avanti(500); VERO(x.ora() < 0.04); x.premi(); }},
        {"tasto in ascolto", [](Sala& x) { x.premi(); }},
        {"tasto mentre pensa", [](Sala& x) { x.e(Evento::Pensa); x.avanti(200); x.premi(); }},
        {"tasto mentre parla", [&](Sala& x) { parla(x); x.premi(); }},
        {"ferma dalla pagina", [&](Sala& x) { parla(x); x.e(Evento::Ferma); }},
        {"errore in ascolto", [](Sala& x) { x.e(Evento::Errore); }},
        {"errore mentre pensa", [](Sala& x) { x.e(Evento::Pensa); x.e(Evento::Errore); }},
        {"errore mentre parla", [&](Sala& x) { parla(x); x.e(Evento::Errore); }},
        {"rete caduta in ascolto", [](Sala& x) { x.s.pronto = false; }},
        {"rete caduta mentre pensa", [](Sala& x) { x.e(Evento::Pensa); x.s.pronto = false; }},
        {"rete caduta mentre parla", [&](Sala& x) { parla(x); x.s.pronto = false; }},
        {"microfoni spenti in ascolto", [](Sala& x) { x.d.muto(true, x.t); }},
        {"microfoni guasti in ascolto", [](Sala& x) { x.s.microfoni = false; }},
        {"aggiornamento", [](Sala& x) { x.s.bloccato = true; }},
        {"nessuno risponde", [](Sala& x) { x.avanti(Dialogo::kAscolto + Dialogo::kPensa + 100); }},
        {"risposta a metà", [&](Sala& x) { parla(x); x.s.coda_vuota = true; x.avanti(Dialogo::kVuoto + 100); }},
        {"casse che non finiscono", [&](Sala& x) { parla(x); x.e(Evento::RispostaFine); x.avanti(Dialogo::kUltimi + 100); }},
    };
    for (const Uscita& u : uscite) {
        Sala x;
        const double piena = x.ora();
        VERO(piena > 0.28, "%g", piena);
        const uint32_t posizione = x.m->musica().posizione_ms(), da = x.t;
        x.e(Evento::Parola);
        x.avanti(160);
        x.avanti(100);
        VERO(std::fabs(x.ora() / piena - 0.1) < 0.005, "%s: %g", u.nome, x.ora() / piena);
        u.f(x);
        x.avanti(Dialogo::kErrore + 900);
        VERO(!x.d.conversazione(), "%s", u.nome);
        VERO(std::fabs(x.ora() / piena - 1) < 0.01, "%s: risale a %g", u.nome, x.ora() / piena);
        // La musica non si è fermata, non ha perso pezzi e nessuna rampa ha fatto scatti (tono da solo: 1908).
        VERO(x.m->musica().posizione_ms() - posizione == x.t - da && x.m->musica().vuoti() == 0, "%s", u.nome);
        VERO(x.scalino() < 1960, "%s: scalino %d", u.nome, x.scalino());
    }
    std::printf("   la musica risale da %zu uscite su %zu\n", uscite.size(), uscite.size());
}

void tempi_rampa() {
    Sala x;
    const double piena = x.ora();
    x.e(Evento::Parola);
    const size_t giu = x.uscita.size();
    x.avanti(400);
    x.premi();
    const size_t su = x.uscita.size();
    x.avanti(1200);
    const auto quando = [&](size_t da, auto cond) {
        for (size_t i = da; i + 480 <= x.uscita.size(); i += 480)
            if (cond(livello(x.uscita, i, i + 480) / piena)) return double(i + 480 - da) / 48;
        return 1e9;
    };
    const double scende = quando(giu, [](double r) { return r < 0.105; }), sale = quando(su, [](double r) { return r > 0.99; });
    VERO(scende >= 140 && scende <= 170 && sale >= 700 && sale <= 830, "%g %g", scende, sale);
    std::printf("   scende in %.0f ms, risale in %.0f ms\n", scende, sale);
}

void pausa_e_fine() {
    Sala x;
    x.m->musica().pausa(true);
    x.avanti(200);
    VERO(x.ora() == 0);
    const uint32_t fermo = x.m->musica().posizione_ms();
    x.e(Evento::Parola); // un dialogo durante la pausa non la fa ripartire
    x.avanti(500);
    x.premi();
    x.avanti(1000);
    VERO(x.ora() == 0 && x.m->musica().posizione_ms() == fermo && x.m->musica().in_pausa());
    x.m->musica().pausa(false);
    x.avanti(300);
    VERO(x.ora() > 0.28 && x.m->musica().vuoti() == 0 && x.scalino() < 1960);
    x.m->musica().fine();
    x.avanti(400);
    VERO(x.m->musica().finita() && x.ora() == 0);
    x.m->musica().chiudi();
    x.m->musica().apri(x.memoria.data(), x.memoria.size());
    x.avanti(300);
    x.m->musica().ferma();
    x.avanti(20);
    VERO(x.m->musica().finita());
}

// Voce e musica insieme al massimo: la somma resta sotto il tetto e la voce non si perde.
void somma() {
    Sala x;
    x.musicista.ampiezza = 1.0;
    x.m->musica().livello_durante(1.0f); // il caso peggiore: niente abbassamento
    std::vector<int16_t> memoria(16000), voce(16000);
    for (size_t i = 0; i < voce.size(); ++i) voce[i] = int16_t(32000 * std::sin(0.15 * double(i)));
    x.m->voce().apri(memoria.data(), memoria.size());
    x.m->voce().scrivi(voce.data(), voce.size());
    x.avanti(900);
    int picco = 0;
    for (const int16_t v : x.uscita) picco = std::max(picco, std::abs(int(v)));
    VERO(picco > 25000 && picco < 29500, "%d", picco);
}

void ricampionamento() {
    const auto risposta = [](double hz) { // ampiezza a 48 kHz di un tono a 16 kHz, e quella dell'immagine a 16000-hz
        Sali sali;
        float x[160], y[480];
        double c = 0, s = 0, ci = 0, si = 0;
        for (int b = 0; b < 100; ++b) {
            for (int i = 0; i < 160; ++i) x[i] = float(std::sin(2 * M_PI * hz * (b * 160 + i) / 16000));
            sali(x, y, 160);
            if (b < 10) continue;
            for (int i = 0; i < 480; ++i) {
                const double n = (b * 480 + i) / 48000.0;
                c += double(y[i]) * std::cos(2 * M_PI * hz * n), s += double(y[i]) * std::sin(2 * M_PI * hz * n);
                ci += double(y[i]) * std::cos(2 * M_PI * (16000 - hz) * n), si += double(y[i]) * std::sin(2 * M_PI * (16000 - hz) * n);
            }
        }
        const double k = 2.0 / (90 * 480);
        return std::pair(20 * std::log10(std::hypot(c, s) * k), 20 * std::log10(std::hypot(ci, si) * k + 1e-9));
    };
    for (const double hz : {200.0, 1000.0, 3000.0, 5000.0}) {
        const auto [passa, immagine] = risposta(hz);
        VERO(std::fabs(passa) < 0.3 && immagine < -60, "%g Hz: %.2f dB, immagine %.1f", hz, passa, immagine);
    }
    std::printf("   da 16 a 48 kHz: a 6 kHz %.1f dB, immagine %.1f dB\n", risposta(6000).first, risposta(6000).second);

    // Andata e ritorno: il riferimento per l'eco è la voce suonata, ritardata.
    Sali sali;
    Scendi scendi;
    double errore = 0, segnale = 0;
    std::vector<float> prima;
    for (int b = 0; b < 50; ++b) {
        float x[160], y[480], z[160];
        for (int i = 0; i < 160; ++i) x[i] = float(std::sin(0.3 * (b * 160 + i)) + 0.5 * std::sin(0.071 * (b * 160 + i)));
        prima.insert(prima.end(), x, x + 160);
        sali(x, y, 160);
        scendi(y, z, 160);
        for (int i = 0; b > 2 && i < 160; ++i) {
            // Ritardo totale 47 campioni a 48 kHz = 15 e 2/3 a 16 kHz.
            const double n = b * 160 + i - 47.0 / 3;
            const double giusto = std::sin(0.3 * n) + 0.5 * std::sin(0.071 * n);
            errore += (double(z[i]) - giusto) * (double(z[i]) - giusto);
            segnale += giusto * giusto;
        }
    }
    VERO(10 * std::log10(errore / segnale) < -35, "%.1f", 10 * std::log10(errore / segnale));
}

// Un ascolto avviato da lontano si sente anche a volume zero; gli altri suoni no.
void avviso_a_volume_zero() {
    for (const bool sempre : {false, true}) {
        Miscelatore m;
        m.volume(0, 100);
        std::vector<int16_t> x(2 * kBloccoUscita), tutto;
        m.suona(Suono::Ascolto, sempre);
        for (int i = 0; i < 40; ++i) {
            m.genera(x.data(), nullptr);
            tutto.insert(tutto.end(), x.begin(), x.end());
        }
        VERO((livello(tutto, 0, 9600) > 0.003) == sempre, "%g", livello(tutto, 0, 9600));
        VERO(livello(tutto, tutto.size() - 9600, tutto.size()) == 0);
    }
}

// Toni del banco: cassa giusta anche con l'uscita in mono, durata e volume fissi.
void toni() {
    for (const uint8_t volume : {0, 100})
        for (const bool mono : {false, true})
            for (const Suono s : {Suono::TonoSinistra, Suono::TonoDestra, Suono::TonoEntrambe}) {
                Miscelatore m;
                m.volume(volume, 100);
                m.mono(mono);
                std::vector<int16_t> x(2 * kBloccoUscita), sinistra, destra;
                for (int i = 0; i < 20; ++i) m.genera(x.data(), nullptr);
                m.suona_fisso(s);
                for (int i = 0; i < 320; ++i) {
                    m.genera(x.data(), nullptr);
                    for (size_t k = 0; k < kBloccoUscita; ++k) sinistra.push_back(x[2 * k]), destra.push_back(x[2 * k + 1]);
                }
                const double a = livello(sinistra, 48000, 96000), b = livello(destra, 48000, 96000);
                const double atteso = 0.35 / std::sqrt(2) * double(guadagno_da_volume(60)) * 0.89;
                VERO(std::fabs(a / atteso - (s == Suono::TonoDestra ? 0 : 1)) < 0.03, "sinistra %g, atteso %g", a, atteso);
                VERO(std::fabs(b / atteso - (s == Suono::TonoSinistra ? 0 : 1)) < 0.03, "destra %g, atteso %g", b, atteso);
                VERO(livello(sinistra, 48 * 3100, sinistra.size()) == 0 && livello(destra, 48 * 3100, destra.size()) == 0);
            }
}

// Microfoni a 16 kHz invece che a 48: stesso ritardo del riferimento, entro un quinto di campione e mai in anticipo.
void clock_ridotto() {
    Scendi scendi;
    Ritarda ritarda;
    std::vector<int16_t> a, b;
    std::array<float, kBloccoUscita> x;
    std::array<float, kBlocco> radi, y;
    size_t t = 0;
    for (int k = 0; k < 50; ++k) {
        for (float& v : x) v = float(8000 * std::sin(2 * M_PI * 1000 * double(t++) / 48000));
        for (size_t i = 0; i < kBlocco; ++i) radi[i] = x[3 * i];
        scendi(x.data(), y.data(), kBlocco);
        a.insert(a.end(), y.begin(), y.end());
        ritarda(radi.data(), y.data(), kBlocco);
        b.insert(b.end(), y.begin(), y.end());
    }
    const auto fase = [](const std::vector<int16_t>& v) {
        double s = 0, c = 0;
        for (size_t i = 1600; i < v.size(); ++i) s += v[i] * std::sin(2 * M_PI * double(i) / 16), c += v[i] * std::cos(2 * M_PI * double(i) / 16);
        return std::atan2(c, s) * 16 / (2 * M_PI);
    };
    const double dopo = std::remainder(fase(a) - fase(b), 16);
    VERO(dopo > 0 && dopo < 0.2, "%g campioni", dopo);
}

void uscita_esterna() {
    Sala x;
    x.m->musica_fuori(true);
    x.avanti(200);
    VERO(x.ora() == 0); // le casse tacciono, la musica aspetta chi la preleva
    const uint32_t p = x.m->musica().posizione_ms();
    std::vector<int16_t> fuori;
    int16_t b[2 * kBloccoUscita];
    const auto preleva = [&](int n) {
        fuori.clear();
        while (n-- > 0) {
            x.musicista.riempi(x.m->musica());
            x.m->preleva_musica(b);
            for (size_t i = 0; i < kBloccoUscita; ++i) fuori.push_back(b[2 * i]);
        }
        return livello(fuori, fuori.size() - 480, fuori.size());
    };
    const double piena = preleva(30);
    VERO(x.m->musica().posizione_ms() == p + 300 && piena > 0.28);
    x.m->musica().abbassa(true);
    VERO(std::fabs(preleva(20) / piena - 0.1) < 0.005);
}

} // namespace

int main() {
    ogni_uscita();
    tempi_rampa();
    pausa_e_fine();
    somma();
    ricampionamento();
    uscita_esterna();
    avviso_a_volume_zero();
    toni();
    clock_ridotto();
    return riuscito();
}
