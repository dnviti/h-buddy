// Da pezzi di grandezza qualsiasi, a più canali, a blocchi fissi da 10 ms.
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

#include "catena.h"

namespace voce {

constexpr size_t kCanali = 4;          // voci separate dal front-end, al massimo una per microfono
constexpr size_t kVie = kCanali + 1;   // più quella unica, buona quando non si sa chi parla

template <size_t Massimo> // campioni per pezzo, per canale
class Affettatore {
public:
    void azzera() { pieni_ = letti_ = 0; }
    // Falso se il pezzo non entra: prima si svuota con prossimo().
    bool aggiungi(const int16_t* const* canali, size_t quanti, size_t n) {
        const size_t resto = pieni_ - letti_;
        if (n > Massimo || resto >= kBlocco) return false;
        for (size_t c = 0; c < quanti; ++c) {
            std::copy_n(dati_[c].begin() + long(letti_), resto, dati_[c].begin());
            std::copy_n(canali[c], n, dati_[c].begin() + long(resto));
        }
        letti_ = 0;
        pieni_ = resto + n;
        return true;
    }
    // Il prossimo blocco di ogni canale, valido fino alla prossima aggiungi().
    bool prossimo(std::array<const int16_t*, kVie>& blocco) {
        if (pieni_ - letti_ < kBlocco) return false;
        for (size_t c = 0; c < kVie; ++c) blocco[c] = dati_[c].data() + letti_;
        letti_ += kBlocco;
        return true;
    }

private:
    std::array<std::array<int16_t, Massimo + kBlocco>, kVie> dati_{};
    size_t pieni_ = 0, letti_ = 0;
};

} // namespace voce
