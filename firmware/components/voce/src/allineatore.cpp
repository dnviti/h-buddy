#include "allineatore.h"

#include <cmath>
#include <cstring>

namespace voce {

void Allineatore::suona(uint32_t quando, const int16_t* pcm) {
    Posto& p = posti_[quando % kPosti];
    const Chiuso c(l_);
    p.quando = quando;
    p.pieno = true;
    std::memcpy(p.pcm.data(), pcm, sizeof p.pcm);
}

void Allineatore::preleva(uint32_t quando, int16_t* pcm) const {
    const Posto& p = posti_[quando % kPosti];
    const Chiuso c(l_);
    if (p.pieno && p.quando == quando) std::memcpy(pcm, p.pcm.data(), sizeof p.pcm);
    else std::memset(pcm, 0, sizeof p.pcm);
}

void Allineatore::azzera() {
    const Chiuso c(l_);
    for (Posto& p : posti_) p.pieno = false;
}

RitardoMisurato misura_ritardo(const int16_t* riferimento, const int16_t* microfono, size_t n, int massimo) {
    RitardoMisurato r;
    if (massimo < 0 || n <= size_t(massimo)) return r;
    const size_t utili = n - size_t(massimo);
    double er = 0;
    for (size_t i = 0; i < utili; ++i) er += double(riferimento[i]) * riferimento[i];
    double em = 0;
    for (size_t i = 0; i < utili; ++i) em += double(microfono[i]) * microfono[i];
    for (int k = 0; k <= massimo; ++k) {
        int64_t c = 0;
        for (size_t i = 0; i < utili; ++i) c += int32_t(riferimento[i]) * microfono[i + size_t(k)];
        const float f = er > 0 && em > 0 ? float(std::fabs(double(c)) / std::sqrt(er * em)) : 0.0f;
        if (f > r.fiducia) r = {k, f};
        // La finestra del microfono scorre di un campione.
        const double esce = microfono[size_t(k)], entra = k < massimo ? microfono[utili + size_t(k)] : 0;
        em += entra * entra - esce * esce;
    }
    return r;
}

} // namespace voce
