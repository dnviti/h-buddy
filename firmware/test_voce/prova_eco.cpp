// Riferimento dell'eco allineato anche quando si perdono blocchi, misura del ritardo, taglio in blocchi.
#include <cmath>
#include <deque>
#include <random>
#include <string>
#include <vector>

#include "affettatore.h"
#include "allineatore.h"
#include "parole.h"
#include "conta_blocchi.h"
#include "prova.h"
#include "prova_eco.h"
#include "tempo_reale.h"

using namespace voce;

namespace {

int16_t valore(uint32_t blocco, size_t i) { return int16_t((blocco * 131 + i * 7) % 30000 + 1); }

// Casse e microfoni come nel firmware: code DMA di 4 blocchi, compiti che ogni tanto arrivano tardi. Il microfono
// sente ciò che le casse suonano davvero: il riferimento deve essere identico, blocco per blocco.
void con_ritardi() {
    std::mt19937 g(4);
    for (const int intoppi : {0, 30, 8}) { // 0 = mai, n = una volta su n
        Allineatore a;
        constexpr uint32_t kCoda = 4;
        std::deque<std::array<int16_t, kBlocco>> casse(kCoda), aria;
        uint32_t scritti = 0, saltati = 0, letti = 0, persi = 0;
        int casse_ferme = 0, ascolto_fermo = 0;
        long confrontati = 0;
        for (uint32_t t = 0; t < 20000; ++t) {
            // L'hardware: suona un blocco, o silenzio se nessuno ha scritto in tempo.
            std::array<int16_t, kBlocco> ora{};
            if (!casse.empty()) {
                ora = casse.front();
                casse.pop_front();
            }
            aria.push_back(ora);
            if (aria.size() > 6) { // la coda dei microfoni trabocca: si perde il più vecchio
                aria.pop_front();
                ++persi;
            }
            if (intoppi != 0 && casse_ferme == 0 && g() % unsigned(intoppi) == 0) casse_ferme = int(g() % 9);
            if (intoppi != 0 && ascolto_fermo == 0 && g() % unsigned(intoppi) == 0) ascolto_fermo = int(g() % 12);
            if (casse_ferme > 0) {
                --casse_ferme;
            } else {
                while (casse.size() < kCoda) {
                    // Il blocco scritto ora suona dopo quelli già in coda.
                    const uint32_t quando = t + 1 + uint32_t(casse.size());
                    saltati = quando - scritti;
                    std::array<int16_t, kBlocco> b;
                    for (size_t i = 0; i < kBlocco; ++i) b[i] = valore(scritti, i);
                    a.suona(quando, b.data());
                    casse.push_back(b);
                    ++scritti;
                }
            }
            if (ascolto_fermo > 0) {
                --ascolto_fermo;
                continue;
            }
            while (!aria.empty()) {
                const uint32_t quando = letti++ + persi;
                std::array<int16_t, kBlocco> rif;
                a.preleva(quando, rif.data());
                VERO(rif == aria.front(), "blocco %u, saltati %u, persi %u", quando, saltati, persi);
                aria.pop_front();
                ++confrontati;
            }
        }
        std::printf("   allineati %ld blocchi, %u persi dai microfoni\n", confrontati, persi);
    }
}

void ritardo_misurato() {
    std::mt19937 g(5);
    std::normal_distribution<double> n(0, 1);
    std::vector<double> x(16000);
    double prima = 0;
    for (double& v : x) v = prima = 0.9 * prima + n(g); // spettro simile alla musica
    for (const int vero : {0, 3, 47, 200, 640}) {
        std::vector<int16_t> r(x.size()), m(x.size());
        for (size_t i = 0; i < x.size(); ++i) {
            r[i] = int16_t(2000 * x[i]);
            const double diretto = i >= size_t(vero) ? x[i - size_t(vero)] : 0;
            const double parete = i >= size_t(vero + 90) ? x[i - size_t(vero + 90)] : 0;
            m[i] = int16_t(800 * (-diretto + 0.4 * parete + n(g))); // cassa in controfase, eco e rumore
        }
        const auto t = misura_ritardo(r.data(), m.data(), r.size(), 800);
        VERO(t.campioni == vero && t.fiducia > 0.4f, "%d invece di %d (%.2f)", t.campioni, vero, double(t.fiducia));
    }
    std::vector<int16_t> zeri(2000);
    VERO(misura_ritardo(zeri.data(), zeri.data(), zeri.size(), 100).fiducia == 0);
}

// Come dal banco: quattro microfoni con ritardo e livello noti, uno staccato, e il riferimento.
void eco_dal_banco() {
    std::mt19937 g(9);
    std::normal_distribution<double> rumore(0, 1);
    constexpr size_t kCinque = 5, kN = Registratore::kCampioni;
    const int ritardi[4] = {5, 12, -7, 0};
    const double livelli[4] = {0.5, 0.1, 0.25, 0.0};
    std::vector<double> x(kN + 400);
    for (double& v : x) v = 700 * rumore(g);
    std::vector<int16_t> memoria(kCinque * kN), blocco(kCinque * kBlocco);
    Registratore r;
    r.blocco(blocco.data()); // non richiesto: non tocca niente
    VERO(!r.pronto());
    r.inizia(memoria.data(), kCinque);
    for (size_t b = 0; b < kN / kBlocco; ++b) {
        VERO(!r.pronto());
        for (size_t i = 0; i < kBlocco; ++i) {
            const int t = int(b * kBlocco + i) + 200;
            for (size_t c = 0; c < 4; ++c) blocco[kCinque * i + c] = int16_t(-livelli[c] * x[size_t(t - ritardi[c])] + 20 * rumore(g));
            blocco[kCinque * i + 4] = int16_t(x[size_t(t)]);
        }
        r.blocco(blocco.data());
    }
    VERO(r.pronto());
    for (size_t c = 0; c < 4; ++c) {
        const EcoMicrofono e = misura_eco(&memoria[4 * kN], &memoria[c * kN], kN);
        VERO(e.sentita == (c != 3), "microfono %zu", c);
        if (!e.sentita) continue;
        VERO(std::fabs(double(e.ritardo_ms) - ritardi[c] / 16.0) < 0.001, "%zu: %g ms", c, double(e.ritardo_ms));
        VERO(std::fabs(double(e.attenuazione_db) + 20 * std::log10(livelli[c])) < 0.5, "%zu: %g dB", c, double(e.attenuazione_db));
    }
    r.inizia(memoria.data(), kCinque);
    r.smetti();
    for (size_t b = 0; b < 100; ++b) r.blocco(blocco.data());
    VERO(!r.pronto());
}

void fette() {
    for (const size_t pezzo : {size_t(1), size_t(100), size_t(160), size_t(512)}) {
        Affettatore<512> f;
        std::vector<int16_t> x[kVie];
        size_t mandati = 0, letti = 0;
        while (mandati < 20000) {
            const int16_t* p[kVie];
            for (size_t c = 0; c < kVie; ++c) {
                x[c].resize(pezzo);
                for (size_t i = 0; i < pezzo; ++i) x[c][i] = int16_t((mandati + i) * (c + 1));
                p[c] = x[c].data();
            }
            VERO(f.aggiungi(p, kVie, pezzo));
            mandati += pezzo;
            std::array<const int16_t*, kVie> b;
            while (f.prossimo(b)) {
                bool giusti = true;
                for (size_t c = 0; c < kVie; ++c)
                    for (size_t i = 0; i < kBlocco; ++i) giusti &= b[c][i] == int16_t((letti + i) * (c + 1));
                VERO(giusti, "pezzi da %zu", pezzo);
                letti += kBlocco;
            }
            VERO(mandati - letti < kBlocco);
        }
    }
}

// Avvisi del controllore: qualcuno in ritardo, alcuni persi durante le scritture in flash, orologi diversi di 30 parti per milione.
void conta() {
    std::mt19937 g(4);
    const auto dado = [&g](uint32_t n) { return g() % n; };
    for (const double periodo : {10000.0, 10000.3, 9999.7}) {
        ContaBlocchi c;
        c.parti(1'000'000);
        int64_t contati = 0, sbagliati = 0, persi = 0;
        double chiusa = 0; // fino a quando gli avvisi aspettano
        int64_t ultimo = 0;
        for (int64_t k = 1; k <= 2'000'000; ++k) { // più di cinque ore
            const double vero = 1e6 + periodo * double(k), pronto = std::max(vero, chiusa);
            if (dado(2000) == 0) chiusa = vero + 100 + dado(60'000);
            if (std::max(vero + periodo, chiusa) == pronto) { // il prossimo arriva insieme: di due resta un avviso solo
                ++persi;
                continue;
            }
            contati += c.avviso(int64_t(pronto) + dado(20));
            if (contati != k) ++sbagliati;
            ultimo = k;
        }
        VERO(contati == ultimo && persi > 1000, "contati %lld su %lld, persi %lld", (long long)contati, (long long)ultimo, (long long)persi);
        VERO(sbagliati < 50, "%lld", (long long)sbagliati); // un attimo prima della correzione
    }
}

void tempo_reale() {
    const auto passa = [](TempoReale& t, int n, Finestra f) {
        while (n-- > 0) t.aggiorna(f);
        return t.ritmo();
    };
    const Finestra bene{{60, 70}, 0, 0, 0.9f}, pieno{{40, 90}, 0, 0, 0.8f}, perde{{70, 80}, 3, 0, 0.8f}, buchi{{50, 50}, 0, 1, 0.8f}, coda{{50, 50}, 0, 0, 0.05f};
    for (const Finestra& f : {perde, buchi, coda}) {
        TempoReale t;
        VERO(passa(t, 10, bene) == Ritmo::Bene);
        VERO(passa(t, 1, f) == Ritmo::Bene); // un intoppo solo non allarma
        VERO(passa(t, 1, bene) == Ritmo::Bene && passa(t, 1, f) == Ritmo::Bene);
        VERO(passa(t, 1, f) == Ritmo::NonRegge);
        VERO(passa(t, 5, bene) == Ritmo::NonRegge && passa(t, 1, bene) == Ritmo::Bene);
    }
    TempoReale t;
    VERO(passa(t, 2, pieno) == Ritmo::AlLimite && passa(t, 2, perde) == Ritmo::NonRegge && passa(t, 6, pieno) == Ritmo::AlLimite);
}

template <typename T>
std::vector<T> leggi_file(const std::string& nome) {
    FILE* f = std::fopen(nome.c_str(), "rb");
    VERO(f != nullptr, "%s", nome.c_str());
    std::fseek(f, 0, SEEK_END);
    std::vector<T> v(size_t(std::ftell(f)) / sizeof(T));
    std::rewind(f);
    VERO(std::fread(v.data(), sizeof(T), v.size(), f) == v.size());
    std::fclose(f);
    return v;
}

// Quattro voci separate: la parola è in una sola, e deve essere quella a scattare.
void voce_giusta() {
    const std::string base = "../components/voce/";
    const auto modello = leggi_file<uint8_t>(base + "modelli/okay_nabu.tflite"), umana = leggi_file<uint8_t>(base + "modelli/voce_umana.tflite");
    const auto campione = leggi_file<int16_t>(base + "prova/okay_nabu.pcm");
    constexpr size_t kPerCanale = 48 * 1024;
    alignas(16) static uint8_t memoria[kCanali * kPerCanale];
    static Parole parole;
    std::mt19937 g(8);
    for (size_t chi = 0; chi < kCanali; ++chi) {
        VERO(parole.apri({"p", "p", modello.data(), 217, 5}, {"v", "v", umana.data(), 128, 5}, memoria, kPerCanale, kCanali));
        std::vector<int16_t> x[kCanali];
        int scatti = 0;
        for (size_t t = 0; t + kBlocco <= 24000 + campione.size(); t += kBlocco) {
            std::array<const int16_t*, kCanali> p;
            for (size_t c = 0; c < kCanali; ++c) {
                x[c].assign(kBlocco, 0);
                for (size_t i = 0; i < kBlocco; ++i) {
                    const int voce = t + i >= 24000 ? campione[t + i - 24000] : 0;
                    // Negli altri canali resta un residuo a -20 dB: la separazione vera non è perfetta.
                    x[c][i] = int16_t((c == chi ? voce : voce / 10) + int(g() % 40) - 20);
                }
                p[c] = x[c].data();
            }
            const auto e = parole.elabora(p);
            if (!e.scatta) continue;
            ++scatti;
            VERO(e.canale == chi, "%zu invece di %zu", e.canale, chi);
            parole.azzera();
        }
        VERO(scatti == 1, "%d", scatti);
    }
}

} // namespace

int main() {
    con_ritardi();
    ritardo_misurato();
    fette();
    eco_dal_banco();
    conta();
    tempo_reale();
    voce_giusta();
    return riuscito();
}
