#include "ricampiona.h"

#include <algorithm>
#include <cmath>

namespace voce {

// Seno cardinale con finestra di Blackman, taglio a 7 kHz: piatto per la voce, e oltre 9 kHz almeno 55 dB sotto.
const std::array<float, kFiltro>& filtro_ricampiona() {
    static const auto h = [] {
        std::array<float, kFiltro> v{};
        constexpr float pi = 3.14159265f;
        float somma = 0;
        for (size_t i = 0; i < kFiltro; ++i) {
            const float t = float(i) - float(kFiltro - 1) / 2;
            const float a = 2 * pi * float(i) / float(kFiltro - 1);
            const float x = 2 * pi * 7600.0f / 48000.0f * t;
            v[i] = std::sin(x) / x * (0.42f - 0.5f * std::cos(a) + 0.08f * std::cos(2 * a));
            somma += v[i];
        }
        for (float& c : v) c /= somma;
        return v;
    }();
    return h;
}

void Sali::operator()(const float* x, float* y, size_t n) {
    const auto& h = filtro_ricampiona();
    std::copy_n(x, n, riga_.begin() + kPunti - 1);
    for (size_t i = 0; i < n; ++i) {
        const float* p = &riga_[i + kPunti - 1];
        for (size_t f = 0; f < kRapporto; ++f) {
            float s = 0;
            for (size_t k = 0; k < kPunti; ++k) s += h[f + kRapporto * k] * *(p - k);
            *y++ = s * float(kRapporto);
        }
    }
    std::copy_n(riga_.begin() + long(n), kPunti - 1, riga_.begin());
}

void Scendi::operator()(const float* x, float* y, size_t n) {
    const auto& h = filtro_ricampiona();
    std::copy_n(x, n * kRapporto, riga_.begin() + kFiltro - 1);
    for (size_t i = 0; i < n; ++i) {
        const float* p = &riga_[i * kRapporto];
        float s = 0;
        for (size_t k = 0; k < kFiltro; ++k) s += h[k] * p[k]; // il filtro è simmetrico
        y[i] = s;
    }
    std::copy_n(riga_.begin() + long(n * kRapporto), kFiltro - 1, riga_.begin());
}

void Ritarda::operator()(const float* x, float* y, size_t n) {
    std::copy_n(coda_.begin(), kRitardo, y);
    std::copy_n(x, n - kRitardo, y + kRitardo);
    std::copy_n(x + n - kRitardo, kRitardo, coda_.begin());
}

} // namespace voce
