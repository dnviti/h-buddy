#include "suoni.h"

#include <algorithm>
#include <cmath>
#include <iterator>

namespace voce {
namespace {

constexpr Nota kAscolto[] = {{660, 60, 3}, {880, 80, 3}};
constexpr Nota kFine[] = {{880, 50, 3}, {660, 70, 3}};
constexpr Nota kErrore[] = {{330, 140, 3}, {0, 40, 3}, {247, 220, 3}};
constexpr Nota kMicrofoniSpenti[] = {{523, 90, 3}, {392, 90, 3}, {262, 180, 3}};
constexpr Nota kMicrofoniAccesi[] = {{262, 90, 3}, {392, 90, 3}, {523, 180, 3}};
constexpr Nota kProva[] = {{523, 250, 1}, {0, 80, 3}, {659, 250, 2}, {0, 80, 3}, {523, 120, 3}, {659, 120, 3}, {784, 300, 3}};
constexpr Nota kTonoSinistra[] = {{1000, 3000, 1}};
constexpr Nota kTonoDestra[] = {{1000, 3000, 2}};
constexpr Nota kTonoEntrambe[] = {{1000, 3000, 3}};
constexpr Nota kSoffio[] = {{kFruscio, 1500, 3}};
constexpr float kLivello = 0.35f;
constexpr uint32_t kSfumatura = 128; // 8 ms in entrata e in uscita

} // namespace

void Suoneria::inizia(Suono suono) {
    const auto prendi = [this](const auto& note) {
        nota_ = std::begin(note);
        rimaste_ = static_cast<uint8_t>(std::size(note));
    };
    separata_ = suono == Suono::Prova || suono == Suono::TonoSinistra || suono == Suono::TonoDestra;
    switch (suono) {
    case Suono::Ascolto: prendi(kAscolto); break;
    case Suono::Fine: prendi(kFine); break;
    case Suono::Errore: prendi(kErrore); break;
    case Suono::MicrofoniSpenti: prendi(kMicrofoniSpenti); break;
    case Suono::MicrofoniAccesi: prendi(kMicrofoniAccesi); break;
    case Suono::Prova: prendi(kProva); break;
    case Suono::TonoSinistra: prendi(kTonoSinistra); break;
    case Suono::TonoDestra: prendi(kTonoDestra); break;
    case Suono::TonoEntrambe: prendi(kTonoEntrambe); break;
    case Suono::Fruscio: prendi(kSoffio); break;
    case Suono::Nessuno: nota_ = nullptr; return;
    }
    prossima();
}

void Suoneria::prossima() {
    campione_ = 0;
    durata_ = nota_->ms * 16u;
    const float w = 6.2831853f * float(nota_->hz) / 16000.0f;
    rs_ = std::sin(w);
    rc_ = std::cos(w);
    seno_ = 0;
    coseno_ = 1;
}

void Suoneria::aggiungi(float* sinistra, float* destra, size_t n) {
    for (size_t i = 0; i < n && nota_ != nullptr; ++i) {
        const float bordo = float(std::min({campione_, durata_ - campione_, kSfumatura})) / float(kSfumatura);
        float onda = seno_;
        if (nota_->hz == kFruscio) {
            caso_ = caso_ * 1664525u + 1013904223u;
            onda = float(int32_t(caso_)) / 2147483648.0f;
        }
        const float y = kLivello * bordo * onda;
        if (nota_->dove & 1) sinistra[i] += y;
        if (nota_->dove & 2) destra[i] += y;
        const float s = seno_ * rc_ + coseno_ * rs_;
        coseno_ = coseno_ * rc_ - seno_ * rs_;
        seno_ = s;
        if (++campione_ < durata_) continue;
        if (--rimaste_ == 0) {
            nota_ = nullptr;
        } else {
            ++nota_;
            prossima();
        }
    }
}

} // namespace voce
