#include "riproduttore.h"

#include <algorithm>
#include <array>

namespace voce {
void Riproduttore::apri(int16_t* memoria, size_t campioni) {
    coda_.collega(memoria, campioni);
    scorta_massima_ = std::min(kScortaDopoVuoto, campioni * 3 / 4);
    scorta_ = std::min(kScortaIniziale, scorta_massima_);
    fine_ = false;
    ferma_ = false;
    in_corso_ = true;
}

void Riproduttore::chiudi() {
    in_corso_ = false;
    coda_.scollega();
}

// Un blocco di voce, o silenzio. I bordi sono sempre sfumati: mai uno scalino nelle casse.
void Riproduttore::prendi(float* x) {
    std::fill_n(x, kBlocco, 0.0f);
    if (!in_corso_) {
        scorre_ = false;
        return;
    }
    const bool ferma = ferma_, fine = fine_; // prima della coda: ciò che c'è ora è già dentro
    const size_t pieni = coda_.pieni();
    if (!scorre_ && (ferma || pieni < (fine ? 1 : scorta_))) {
        if (ferma || fine) in_corso_ = false;
        return;
    }
    // Ultimo blocco sicuro: si sfuma qui, senza aspettare che la coda sia vuota a metà strada.
    const bool ultimo = ferma || pieni <= kBlocco || (!fine && pieni < 2 * kBlocco);
    std::array<int16_t, kBlocco> pcm;
    const size_t n = coda_.leggi(pcm.data(), kBlocco);
    for (size_t i = 0; i < n; ++i) {
        float g = scorre_ ? 1.0f : float(i) / float(kBlocco);
        if (ultimo) g = std::min(g, float(n - 1 - i) / float(n));
        x[i] = float(pcm[i]) * g / 32768.0f;
    }
    scorre_ = !ultimo;
    if (!ultimo) return;
    if (ferma || (fine && pieni <= kBlocco)) {
        in_corso_ = false;
    } else {
        ++vuoti_;
        scorta_ = scorta_massima_; // rete lenta: d'ora in poi più margine
    }
}

bool Riproduttore::genera(float* sinistra, float* destra) {
    const Suono s = richiesto_.exchange(Suono::Nessuno);
    if (s != Suono::Nessuno) suoneria_.inizia(s);
    const bool da_fare = in_corso_ || suoneria_.attiva();
    prendi(sinistra);
    std::copy_n(sinistra, kBlocco, destra);
    if (suoneria_.attiva()) suoneria_.aggiungi(sinistra, destra, kBlocco);
    return da_fare;
}

} // namespace voce
