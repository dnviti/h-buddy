#include "ritardo.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace voce {
namespace {

constexpr float kSbiancamento = 0.95f; // alza gli acuti: il picco della correlazione diventa stretto
constexpr float kMemoria = 0.8f;       // per ogni attacco
constexpr float kAttacco = 1.7f;       // si guarda solo dove l'energia sale di colpo: lì arriva il suono diretto, dopo le pareti
constexpr float kCoerenzaMinima = 0.15f;
constexpr uint8_t kTenuta = 50;        // blocchi: la direzione resta valida mezzo secondo
constexpr size_t kPezzo = 16;
constexpr float kPassoMassimo = 0.02f; // campioni ogni pezzo: 0,2 per blocco

// Ritardo frazionario di Lagrange a 4 punti: legge `ritardo` campioni prima di x[i], con 1 <= ritardo < 2.
struct Frazione {
    float a, b, c, d;
    explicit Frazione(float f) { // f = parte oltre 1, fra 0 e 1
        const float m1 = f + 1, z = f, p1 = f - 1, p2 = f - 2;
        a = -z * p1 * p2 / 6;
        b = m1 * p1 * p2 / 2;
        c = -m1 * z * p2 / 2;
        d = m1 * z * p1 / 6;
    }
    float operator()(const float* x) const { return a * x[0] + b * x[-1] + c * x[-2] + d * x[-3]; }
};

} // namespace

void Ritardo::azzera() { *this = Ritardo{}; }

float Ritardo::gradi() const {
    return -std::asin(std::clamp(ritardo_ / kRitardoMassimo, -1.0f, 1.0f)) * 57.29578f;
}

void Ritardo::stima(const float* sinistro, const float* destro, size_t n) {
    constexpr size_t kBordo = 2 * kSpostamenti;
    float s[kBordo + kMassimo], d[kBordo + kMassimo];
    std::memcpy(s, bianco_s_.data(), sizeof bianco_s_);
    std::memcpy(d, bianco_d_.data(), sizeof bianco_d_);
    float es = 0, ed = 0;
    for (size_t i = 0; i < n; ++i) {
        s[kBordo + i] = sinistro[i] - kSbiancamento * ultimo_s_;
        d[kBordo + i] = destro[i] - kSbiancamento * ultimo_d_;
        ultimo_s_ = sinistro[i];
        ultimo_d_ = destro[i];
        es += s[kBordo + i] * s[kBordo + i];
        ed += d[kBordo + i] * d[kBordo + i];
    }
    const bool attacco = es + ed > kAttacco * recente_;
    recente_ = 0.8f * recente_ + 0.2f * (es + ed);
    if (valido_ > 0) --valido_;
    if (attacco) aggiorna(s, d, n, es, ed);
    std::memcpy(bianco_s_.data(), s + n, sizeof bianco_s_);
    std::memcpy(bianco_d_.data(), d + n, sizeof bianco_d_);
}

void Ritardo::aggiorna(const float* s, const float* d, size_t n, float es, float ed) {
    energia_s_ = kMemoria * energia_s_ + es;
    energia_d_ = kMemoria * energia_d_ + ed;
    size_t migliore = 0;
    for (size_t k = 0; k < correlazione_.size(); ++k) {
        const float* a = s + kSpostamenti;
        const float* b = d + k;
        float c = 0;
        for (size_t i = 0; i < n; ++i) c += a[i] * b[i];
        correlazione_[k] = kMemoria * correlazione_[k] + c;
        if (correlazione_[k] > correlazione_[migliore]) migliore = k;
    }
    coerenza_ = correlazione_[migliore] / std::sqrt(energia_s_ * energia_d_ + 1e-12f);
    if (coerenza_ < kCoerenzaMinima || migliore == 0 || migliore + 1 == correlazione_.size()) return;
    valido_ = kTenuta;
    // Il massimo cade fra due campioni: parabola sui tre punti vicini.
    const float p = correlazione_[migliore - 1], q = correlazione_[migliore], r = correlazione_[migliore + 1];
    const float curva = p - 2 * q + r;
    const float parte = curva < 0 ? 0.5f * (p - r) / curva : 0.0f;
    ritardo_ = std::clamp(float(migliore) - kSpostamenti + parte, -kRitardoMassimo, kRitardoMassimo);
}

void Ritardo::elabora(const float* sinistro, const float* destro, float* somma, size_t n, bool ascolta) {
    n = std::min(n, kMassimo);
    if (ascolta) {
        stima(sinistro, destro, n);
    } else {
        recente_ *= 0.8f; // dopo una pausa il primo suono è di nuovo un attacco
        if (valido_ > 0) --valido_;
    }

    std::memcpy(riga_s_.data() + kPrima, sinistro, n * sizeof(float));
    std::memcpy(riga_d_.data() + kPrima, destro, n * sizeof(float));
    // Il ritardo cambia a pezzetti dentro il blocco, così non si sentono scatti.
    for (size_t inizio = 0; inizio < n; inizio += kPezzo) {
        applicato_ += std::clamp(ritardo_ - applicato_, -kPassoMassimo, kPassoMassimo);
        // Si ritarda il canale che arriva prima; l'altro ha solo il ritardo fisso di un campione.
        const bool prima_sinistro = applicato_ >= 0;
        const float r = std::fabs(applicato_);
        const auto intero = static_cast<size_t>(r);
        const Frazione frazione(r - float(intero));
        const float* mosso = (prima_sinistro ? riga_s_ : riga_d_).data() + kPrima - intero;
        const float* fermo = (prima_sinistro ? riga_d_ : riga_s_).data() + kPrima - 1;
        const size_t fine = std::min(inizio + kPezzo, n);
        for (size_t i = inizio; i < fine; ++i) somma[i] = 0.5f * (fermo[i] + frazione(mosso + i));
    }
    std::memmove(riga_s_.data(), riga_s_.data() + n, kPrima * sizeof(float));
    std::memmove(riga_d_.data(), riga_d_.data() + n, kPrima * sizeof(float));
}

} // namespace voce
