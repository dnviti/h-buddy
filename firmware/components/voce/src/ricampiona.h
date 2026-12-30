// Da 16 a 48 kHz e ritorno, con lo stesso filtro: voce verso le casse e riferimento per togliere l'eco.
#pragma once

#include <array>
#include <cstddef>

namespace voce {

constexpr size_t kRapporto = 3;
constexpr size_t kPunti = 16;                    // per fase
constexpr size_t kMassimoRicampiona = 160;       // campioni a 16 kHz per volta
constexpr size_t kFiltro = kPunti * kRapporto;   // ritardo: 24 campioni a 48 kHz, 0,5 ms

const std::array<float, kFiltro>& filtro_ricampiona();

class Sali {
public:
    // n campioni a 16 kHz, 3n a 48 kHz.
    void operator()(const float* x, float* y, size_t n);
    void azzera() { riga_.fill(0); }

private:
    std::array<float, kPunti - 1 + kMassimoRicampiona> riga_{};
};

class Scendi {
public:
    // 3n campioni a 48 kHz, n a 16 kHz.
    void operator()(const float* x, float* y, size_t n);

private:
    std::array<float, kFiltro - 1 + kMassimoRicampiona * kRapporto> riga_{};
};

// Per campioni che arrivano già a 16 kHz: lo stesso ritardo di Scendi, così microfoni e riferimento restano in passo.
class Ritarda {
public:
    void operator()(const float* x, float* y, size_t n); // n almeno kRitardo

private:
    static constexpr size_t kRitardo = kPunti / 2;
    std::array<float, kRitardo> coda_{};
};

} // namespace voce
