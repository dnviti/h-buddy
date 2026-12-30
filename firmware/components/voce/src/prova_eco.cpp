#include "prova_eco.h"

#include <cmath>

#include "allineatore.h"

namespace voce {

void Registratore::inizia(int16_t* memoria, size_t canali) {
    memoria_ = memoria;
    canali_ = canali;
    presi_ = 0;
    stato_ = Stato::Registra;
}

void Registratore::blocco(const int16_t* alternati) {
    if (stato_ != Stato::Registra) return;
    for (size_t c = 0; c < canali_; ++c) {
        int16_t* p = memoria_ + c * kCampioni + presi_;
        for (size_t i = 0; i < kBlocco; ++i) p[i] = alternati[canali_ * i + c];
    }
    presi_ += kBlocco;
    if (presi_ < kCampioni) return;
    Stato atteso = Stato::Registra; // se intanto hanno detto di smettere, resta fermo
    stato_.compare_exchange_strong(atteso, Stato::Pronto);
}

EcoMicrofono misura_eco(const int16_t* riferimento, const int16_t* microfono, size_t n) {
    constexpr int kAnticipo = 64, kCerca = 800; // da -4 a +46 ms
    constexpr float kFiduciaMinima = 0.1f;      // con questa durata il caso da solo arriva a circa 0,05
    EcoMicrofono e;
    if (n <= size_t(kAnticipo + kCerca)) return e;
    const RitardoMisurato r = misura_ritardo(riferimento + kAnticipo, microfono, n - kAnticipo, kCerca);
    if (r.fiducia < kFiduciaMinima) return e;
    double er = 0, em = 0;
    for (size_t i = 0; i < n; ++i) {
        er += double(riferimento[i]) * riferimento[i];
        em += double(microfono[i]) * microfono[i];
    }
    e.sentita = true;
    e.ritardo_ms = float(r.campioni - kAnticipo) / 16.0f;
    e.attenuazione_db = float(10 * std::log10(er / em));
    return e;
}

} // namespace voce
