// Coda sotto carico, rete a singhiozzo, volume senza scalini, sfumature, limite, suoni.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <memory>
#include <random>
#include <thread>
#include <vector>

#include "prova.h"
#include "miscelatore.h"

using namespace voce;

namespace {

constexpr size_t kMemoria = 18000;

struct Banco {
    std::vector<int16_t> memoria = std::vector<int16_t>(kMemoria);
    std::unique_ptr<Miscelatore> m = std::make_unique<Miscelatore>();
    Riproduttore* r = &m->voce();
    std::vector<int16_t> sinistra, destra;
    void blocchi(int n) {
        int16_t s[2 * kBloccoUscita];
        while (n-- > 0) {
            m->genera(s, nullptr);
            for (size_t i = 0; i < kBloccoUscita; ++i) {
                sinistra.push_back(s[2 * i]);
                destra.push_back(s[2 * i + 1]);
            }
        }
    }
    int scalino(size_t da = 0) const {
        int x = 0;
        for (size_t i = std::max<size_t>(da, 1); i < sinistra.size(); ++i) x = std::max(x, std::abs(sinistra[i] - sinistra[i - 1]));
        return x;
    }
    int picco(size_t da, size_t a) const {
        int x = 0;
        for (size_t i = da; i < a; ++i) x = std::max({x, std::abs(int(sinistra[i])), std::abs(int(destra[i]))});
        return x;
    }
};

std::vector<int16_t> tono(double hz, double ampiezza, size_t n) {
    std::vector<int16_t> v(n);
    for (size_t i = 0; i < n; ++i) v[i] = int16_t(ampiezza * 32767 * std::sin(2 * M_PI * hz * double(i) / 16000));
    return v;
}

// Due compiti veri, pezzi di grandezza casuale: nessun campione perso, doppio o fuori posto.
void coda_sotto_carico() {
    Serbatoio coda;
    std::vector<int16_t> memoria(997);
    coda.collega(memoria.data(), memoria.size());
    constexpr uint32_t kTotale = 5'000'000;
    std::thread scrive([&] {
        std::mt19937 g(1);
        std::vector<int16_t> pezzo;
        for (uint32_t n = 0; n < kTotale;) {
            pezzo.resize(std::min<size_t>(1 + g() % 700, kTotale - n));
            for (size_t i = 0; i < pezzo.size(); ++i) pezzo[i] = int16_t(n + i);
            n += uint32_t(coda.scrivi(pezzo.data(), pezzo.size()));
        }
    });
    std::mt19937 g(2);
    std::vector<int16_t> letto(400);
    uint32_t n = 0;
    bool giusti = true;
    while (n < kTotale) {
        const size_t k = coda.leggi(letto.data(), 1 + g() % 400);
        for (size_t i = 0; i < k; ++i) giusti &= letto[i] == int16_t(n + i);
        n += uint32_t(k);
    }
    scrive.join();
    VERO(giusti && coda.pieni() == 0);
    coda.scollega();
    const int16_t uno = 1;
    VERO(coda.scrivi(&uno, 1) == 0 && coda.liberi() == 0);
}

// La rete consegna a scatti di 40 ms con ritardi casuali; oltre la scorta non ci devono essere vuoti.
void rete(double ritardo_massimo_ms, bool vuoti_ammessi) {
    Banco b;
    b.m->volume(100, 100);
    b.r->apri(b.memoria.data(), kMemoria);
    const auto voce = tono(400, 0.3, 16000 * 20);
    std::mt19937 g(3);
    std::uniform_real_distribution<double> u(0, ritardo_massimo_ms);
    size_t mandati = 0;
    double prossimo = 0;
    int t = 0;
    for (; !b.r->finito() && t < 10000; ++t) {
        // Il mittente rispetta lo spazio libero e recupera dopo ogni ritardo.
        if (t * 10 >= prossimo && mandati < voce.size()) {
            const size_t k = std::min<size_t>({b.r->spazio(), 640 * 8, voce.size() - mandati});
            VERO(b.r->scrivi(&voce[mandati], k) == k);
            mandati += k;
            prossimo = t * 10 + u(g);
            if (mandati == voce.size()) b.r->fine();
        }
        b.blocchi(1);
    }
    VERO(b.r->finito());
    b.blocchi(20);
    VERO((b.r->vuoti() > 0) == vuoti_ammessi, "vuoti %u con ritardi fino a %g ms", b.r->vuoti(), ritardo_massimo_ms);
    size_t suonati = 0;
    for (size_t i = 0; i + kBloccoUscita <= b.sinistra.size(); i += kBloccoUscita) suonati += b.picco(i, i + kBloccoUscita) > 0 ? kBlocco : 0;
    VERO(suonati >= voce.size() - 2 * kBlocco && suonati <= voce.size() + 20 * kBlocco, // il passa-alto si spegne in 0,1 s
         "%zu", suonati);
    // Un tono a 400 Hz e 0,3 cambia al massimo di 458 per campione: di più sarebbe uno scatto.
    VERO(b.scalino() < 500, "scalino %d", b.scalino());
    std::printf("   rete con ritardi fino a %.0f ms: %u vuoti, durata %.1f s per 20 s di voce\n", ritardo_massimo_ms, b.r->vuoti(), t / 100.0);
}

void volume() {
    double prima = 0;
    for (int v = 1; v <= 100; ++v) {
        const double g = double(guadagno_da_volume(uint8_t(v)));
        VERO(g > prima);
        if (v > 1) VERO(std::fabs(20 * std::log10(g / prima) - 0.45) < 0.01);
        prima = g;
    }
    VERO(guadagno_da_volume(0) == 0 && std::fabs(prima - 1) < 1e-6);

    Banco b;
    b.r->apri(b.memoria.data(), kMemoria);
    const auto voce = tono(300, 0.5, 16000 * 3);
    size_t m = 0;
    for (int t = 0; t < 280; ++t) {
        if (t % 10 == 0) b.m->volume(t % 20 ? 100 : 0, 100); // il caso peggiore: tutto e niente
        m += b.r->scrivi(&voce[m], std::min(b.r->spazio(), voce.size() - m));
        b.blocchi(1);
    }
    VERO(b.scalino() < 640, "scalino %d", b.scalino()); // il tono da solo arriva a 573
}

void ferma_e_limite() {
    Banco b;
    b.m->volume(100, 100);
    b.r->apri(b.memoria.data(), kMemoria);
    auto voce = tono(200, 1.0, 16000);
    b.r->scrivi(voce.data(), voce.size());
    b.blocchi(20);
    b.r->suona(Suono::Prova); // voce al massimo più suono: il limite deve reggere
    b.blocchi(20);
    VERO(b.picco(0, b.sinistra.size()) < 29500, "picco %d", b.picco(0, b.sinistra.size()));
    b.r->ferma();
    VERO(b.r->scrivi(voce.data(), 10) == 0);
    b.blocchi(1);
    VERO(b.r->finito());
    const size_t qui = b.sinistra.size();
    b.r->chiudi();
    b.blocchi(200);
    VERO(b.picco(qui + 48000, b.sinistra.size()) == 0);
    VERO(b.scalino() < 1500, "scalino %d", b.scalino());

    // Risposta cortissima e risposta vuota: finiscono comunque.
    for (const size_t n : {size_t(0), size_t(50), size_t(200), size_t(500)}) {
        b.r->apri(b.memoria.data(), kMemoria);
        b.r->scrivi(voce.data(), n);
        b.blocchi(3);
        VERO(!b.r->finito());
        b.r->fine();
        b.blocchi(5);
        VERO(b.r->finito(), "%zu campioni", n);
        b.r->chiudi();
    }
}

void suoni() {
    for (const Suono s : {Suono::Ascolto, Suono::Fine, Suono::Errore, Suono::Prova}) {
        Banco b;
        b.m->volume(100, 100);
        b.blocchi(20);
        b.r->suona(s);
        float x[kBlocco], y[kBlocco];
        int n = 0;
        while (b.r->genera(x, y) && n < 1000) ++n;
        VERO(n > 5 && n < 200, "%d", n);
        b.r->suona(s);
        b.blocchi(n);
        VERO(b.picco(0, b.sinistra.size()) > 9000 && b.scalino() < 1700, "%d", b.scalino());
    }
    Banco p; // la prova suona prima a sinistra, poi a destra
    p.m->volume(100, 100);
    p.blocchi(20);
    p.r->suona(Suono::Prova);
    p.blocchi(60);
    const size_t da = 20 * kBloccoUscita;
    const auto massimo = [&](const std::vector<int16_t>& v, size_t a, size_t b) { return *std::max_element(v.begin() + long(a), v.begin() + long(b)); };
    VERO(massimo(p.sinistra, da, da + 12000) > 9000 && massimo(p.destra, da, da + 12000) <= 1);
    VERO(massimo(p.destra, da + 17000, da + 27000) > 9000 && massimo(p.sinistra, da + 17000, da + 27000) <= 1);
}

} // namespace

int main() {
    coda_sotto_carico();
    rete(120, false);
    rete(900, true);
    volume();
    ferma_e_limite();
    suoni();
    return riuscito();
}
