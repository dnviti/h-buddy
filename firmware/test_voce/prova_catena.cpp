// Ritardo fra i microfoni, somma, microfoni guasti, guadagno e limite.
#include <algorithm>
#include <cmath>
#include <functional>
#include <memory>
#include <random>
#include <vector>

#include "catena.h"
#include "prova.h"

using namespace voce;

static std::mt19937 caso(7);

// Rumore a banda di voce (300-5000 Hz) come somma di seni: si può leggere a qualsiasi istante, anche frazionario.
struct Sorgente {
    std::vector<double> f, fase, a;
    Sorgente() {
        std::uniform_real_distribution<double> u(0, 1);
        for (int i = 0; i < 300; ++i) {
            const double hz = 300 * std::pow(5000.0 / 300, u(caso));
            f.push_back(2 * M_PI * hz / 16000);
            fase.push_back(2 * M_PI * u(caso));
            a.push_back(std::sqrt(500 / hz) / 12);
        }
    }
    double operator()(double t) const {
        double s = 0;
        for (size_t i = 0; i < f.size(); ++i) s += a[i] * std::sin(f[i] * t + fase[i]);
        return s;
    }
};

static int32_t intero(double x) { return int32_t(std::clamp(x, -1.0, 1.0) * 8388607) * 256; } // 24 bit in alto

using Segnale = std::function<int32_t(int canale, long i)>;

struct Uscite {
    std::vector<int16_t> parola, invio;
    MisureCatena misure;
};

static Uscite passa(Catena& c, const Segnale& s, int blocchi, long da = 0) {
    Uscite u;
    std::vector<int32_t> stereo(2 * kBlocco);
    int16_t a[kBlocco], b[kBlocco];
    for (int k = 0; k < blocchi; ++k) {
        for (size_t i = 0; i < kBlocco; ++i)
            for (int ch = 0; ch < 2; ++ch) stereo[2 * i + ch] = s(ch, da + k * long(kBlocco) + long(i));
        c.elabora(stereo.data(), a, b);
        u.parola.insert(u.parola.end(), a, a + kBlocco);
        u.invio.insert(u.invio.end(), b, b + kBlocco);
    }
    u.misure = c.misure();
    return u;
}

static double efficace_db(const std::vector<int16_t>& v, size_t da) {
    double e = 0;
    for (size_t i = da; i < v.size(); ++i) e += double(v[i]) * v[i];
    return 10 * std::log10(e / double(v.size() - da) / (32768.0 * 32768.0) + 1e-12);
}

static std::unique_ptr<Catena> nuova(float db = 24) {
    auto c = std::make_unique<Catena>();
    c->azzera();
    c->guadagno_db(db);
    return c;
}

static void ritardi() {
    std::normal_distribution<double> rumore(0, 1);
    double peggiore = 0;
    for (const double rapporto_db : {40.0, 20.0, 12.0}) {
        for (const double gradi : {-80.0, -50.0, -20.0, 0.0, 10.0, 35.0, 80.0}) {
            const Sorgente voce;
            const double r = std::sin(gradi * M_PI / 180) * double(kRitardoMassimo);
            const double n = 0.05 * std::pow(10, -rapporto_db / 20);
            auto c = nuova();
            const auto u = passa(*c, [&](int ch, long i) {
                const double accesa = i > 8000 && (i / 1600) % 2 ? 0.05 : 0.0; // sillabe: serve l'attacco
                // Positivo = destra: il sinistro sente dopo.
                return intero(accesa * voce(double(i) - (ch == 0 ? r : 0)) + n * rumore(caso));
            }, 150);
            VERO(u.misure.direzione, "%g gradi, %g dB", gradi, rapporto_db);
            const double trovato = std::sin(double(u.misure.gradi) * M_PI / 180) * double(kRitardoMassimo);
            peggiore = std::max(peggiore, std::fabs(trovato - r));
            VERO(std::fabs(trovato - r) < 0.35, "%g gradi, %g dB: ritardo %.2f invece di %.2f", gradi, rapporto_db, trovato, r);
        }
    }
    std::printf("   ritardo: errore massimo %.2f campioni\n", peggiore);
}

// La somma deve lasciare la voce intera e abbassare di circa 3 dB il rumore indipendente dei due microfoni.
static void somma() {
    const Sorgente voce;
    std::normal_distribution<double> g(0, 0.02);
    for (const double r : {0.0, 1.5, -2.6}) {
        Ritardo rit;
        std::vector<float> s(160), d(160), y(160);
        double e_voce = 0, e_errore = 0;
        for (int k = 0; k < 300; ++k) {
            for (int i = 0; i < 160; ++i) {
                const double t = k * 160 + i;
                s[size_t(i)] = float(0.05 * voce(t - (r < 0 ? -r : 0)));
                d[size_t(i)] = float(0.05 * voce(t - (r > 0 ? r : 0)));
            }
            rit.elabora(s.data(), d.data(), y.data(), 160, true);
            if (k < 100) continue;
            for (int i = 0; i < 160; ++i) {
                const double giusto = 0.05 * voce(k * 160 + i - 1 - std::fabs(r));
                e_voce += giusto * giusto;
                const double errore = double(y[size_t(i)]) - giusto;
                e_errore += errore * errore;
            }
        }
        const double db = 10 * std::log10(e_errore / e_voce);
        VERO(db < -15, "r=%g errore %.1f dB", r, db);
    }
}

static void microfoni_guasti() {
    std::normal_distribution<double> g(0, 1e-4);
    const auto vivo = [&](int, long) { return intero(g(caso)); };
    struct Caso {
        const char* nome;
        Segnale s;
        bool sinistro, destro;
    };
    long finto = 0;
    const std::vector<Caso> casi = {
        {"tutti e due", vivo, true, true},
        {"nessuno, zeri", [](int, long) { return 0; }, false, false},
        {"filo fisso alto", [](int, long) { return -1; }, false, false},
        {"solo sinistro", [&](int c, long i) { return c == 0 ? vivo(c, i) : 0; }, true, false},
        {"solo destro", [&](int c, long i) { return c == 1 ? vivo(c, i) : -256; }, false, true},
        {"stesso canale", [&](int c, long i) { return c == 0 ? int32_t(finto = vivo(c, i)) : int32_t(finto); }, true, false},
        {"sempre al limite", [](int, long i) { return i % 2 ? INT32_MAX : INT32_MIN; }, false, false},
    };
    for (const auto& k : casi) {
        auto c = nuova();
        const auto u = passa(*c, k.s, 60);
        VERO(u.misure.vivi[0] == k.sinistro && u.misure.vivi[1] == k.destro, "%s", k.nome);
        if (!k.sinistro && !k.destro) VERO(efficace_db(u.parola, 0) < -100 && efficace_db(u.invio, 0) < -100, "%s", k.nome);
    }
    // Un microfono che si stacca e poi torna.
    auto c = nuova();
    passa(*c, vivo, 60);
    VERO(!passa(*c, casi[3].s, 60).misure.vivi[1]);
    VERO(passa(*c, vivo, 60).misure.vivi[1]);
}

static void livelli() {
    const Sorgente voce;
    // Continua forte del microfono: sparisce.
    auto c = nuova();
    auto u = passa(*c, [&](int ch, long i) { return intero(0.03 + 1e-4 * voce(double(i) + ch * 9999)); }, 200);
    double media = 0;
    for (size_t i = 16000; i < u.parola.size(); ++i) media += u.parola[i];
    VERO(std::fabs(media / double(u.parola.size() - 16000)) < 3, "continua %g", media);

    // Voce da lontano e da vicino: esce quasi allo stesso livello, senza superare il tetto.
    for (const double db : {-46.0, -36.0, -26.0, -16.0}) {
        c = nuova(30);
        const double a = std::pow(10, db / 20) / 0.55;
        u = passa(*c, [&](int, long i) { return intero((i / 8000) % 2 ? a * voce(double(i)) : 1e-5 * (i % 7)); }, 600);
        const double uscita = efficace_db(u.invio, 64000);
        const auto picco = *std::max_element(u.invio.begin(), u.invio.end(), [](int16_t x, int16_t y) { return std::abs(x) < std::abs(y); });
        VERO(uscita > -27 && uscita < -15, "ingresso %g, uscita %.1f", db, uscita);
        VERO(std::abs(picco) < 29500, "picco %d", picco);
    }
}

int main() {
    ritardi();
    somma();
    microfoni_guasti();
    livelli();
    return riuscito();
}
