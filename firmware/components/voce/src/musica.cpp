#include "musica.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace voce {
namespace {

constexpr float kGiu = 10.0f / 150.0f; // per blocco da 10 ms: scende in 150 ms
constexpr float kSu = 10.0f / 800.0f;  // e risale in 800 ms
constexpr float kPassoVolume = 0.08f;

} // namespace

void Musica::apri(int16_t* memoria, size_t campioni) {
    coda_.collega(memoria, campioni & ~size_t(1));
    capienza_ = campioni & ~size_t(1);
    scorta_ = capienza_ / 2;
    coppie_ = 0;
    vuoti_ = 0;
    fine_ = ferma_ = pausa_ = false;
    in_corso_ = true;
}

void Musica::chiudi() {
    in_corso_ = false;
    coda_.scollega();
}

// La rampa è regolare all'orecchio: i decibel cambiano in modo uniforme.
float Musica::guadagno_abbassamento() {
    discesa_ = std::clamp(discesa_ + (abbassa_ ? kGiu : -kSu), 0.0f, 1.0f);
    presenza_ = std::clamp(presenza_ + (zitta_ ? -kGiu : kGiu), 0.0f, 1.0f);
    const float d = std::clamp(durante_.load(), 0.0f, 1.0f);
    if (discesa_ >= 1.0f) return d * presenza_;
    return discesa_ <= 0.0f ? presenza_ : std::pow(std::max(d, 0.001f), discesa_) * presenza_;
}

bool Musica::aggiungi(float* sinistra, float* destra) {
    // Le rampe vanno avanti anche in silenzio: chi riparte trova già il livello giusto.
    volume_ora_ += std::clamp(volume_ - volume_ora_, -kPassoVolume, kPassoVolume);
    const float arrivo = guadagno_abbassamento() * volume_ora_;
    const float partenza = ultimo_;
    ultimo_ = arrivo;
    if (!in_corso_) {
        scorre_ = false;
        return false;
    }
    const bool ferma = ferma_, fine = fine_, pausa = pausa_;
    constexpr size_t kBlocco = 2 * kBloccoUscita;
    const size_t pieni = coda_.pieni();
    if (!scorre_ && (ferma || pausa || pieni < (fine ? 2 : scorta_))) {
        if (ferma || (fine && !pausa)) in_corso_ = false;
        return false;
    }
    const bool ultimo = ferma || pausa || pieni <= kBlocco || (!fine && pieni < 2 * kBlocco);
    std::array<int16_t, kBlocco> pcm;
    const size_t n = coda_.leggi(pcm.data(), kBlocco) / 2;
    const float passo = (arrivo - partenza) / float(kBloccoUscita);
    for (size_t i = 0; i < n; ++i) {
        float bordo = scorre_ ? 1.0f : float(i) / float(kBloccoUscita);
        if (ultimo) bordo = std::min(bordo, float(n - 1 - i) / float(n));
        const float g = (partenza + passo * float(i + 1)) * bordo / 32768.0f;
        sinistra[i] += float(pcm[2 * i]) * g;
        destra[i] += float(pcm[2 * i + 1]) * g;
    }
    coppie_ += uint32_t(n);
    scorre_ = !ultimo;
    if (ferma || (ultimo && fine && !pausa && pieni <= kBlocco)) {
        in_corso_ = false;
    } else if (ultimo && !pausa) {
        ++vuoti_;
        scorta_ = capienza_ * 3 / 4; // rete lenta: più margine
    }
    return true;
}

} // namespace voce
