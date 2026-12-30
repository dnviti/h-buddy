#include "catena.h"

#include <algorithm>
#include <cmath>

namespace voce {
namespace {

constexpr float kDa32Bit = 1.0f / 2147483648.0f;
constexpr float kGuadagnoParola = 8.0f; // 18 dB: il modello regge voci da -20 a -66 dB (test_voce)
constexpr float kTetto = 0.89f;         // -1 dB
constexpr float kVoluto = 0.10f;        // -20 dB efficaci per la voce spedita
constexpr uint32_t kFinestraSalute = 1600; // 100 ms
constexpr uint8_t kProveSalute = 3;
constexpr int32_t kEscursioneMinima = 8 << 8; // 8 gradini a 24 bit: sotto non c'è un microfono

int16_t a_16_bit(float x) {
    return static_cast<int16_t>(std::lrintf(std::clamp(x, -1.0f, 1.0f) * 32767.0f));
}

// Guadagno che scorre dal vecchio al nuovo valore dentro il blocco; se il picco passa il tetto, scende subito.
void applica(const float* x, int16_t* y, size_t n, float& da, float a) {
    float picco = 0;
    for (size_t i = 0; i < n; ++i) picco = std::max(picco, std::fabs(x[i]));
    if (picco * a > kTetto) a = kTetto / picco;
    if (picco * da > kTetto) da = a;
    const float passo = (a - da) / float(n);
    float g = da;
    for (size_t i = 0; i < n; ++i) {
        g += passo;
        y[i] = a_16_bit(x[i] * g);
    }
    da = a;
}

} // namespace

PassaAlto::PassaAlto(float hz, float frequenza) { // Butterworth
    const float w = std::tan(3.14159265f * hz / frequenza);
    const float n = 1.0f / (1.0f + 1.41421356f * w + w * w);
    b0_ = n;
    a1_ = 2.0f * (w * w - 1.0f) * n;
    a2_ = (1.0f - 1.41421356f * w + w * w) * n;
}

void Salute::azzera() { *this = Salute{}; }

void Salute::blocco(const int32_t* campioni, size_t canali, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        for (size_t c = 0; c < canali; ++c) {
            const int32_t v = campioni[canali * i + c];
            Canale& k = canali_[c];
            k.minimo = std::min(k.minimo, v);
            k.massimo = std::max(k.massimo, v);
            k.al_limite += v > 0x7f000000 || v < -0x7f000000;
            k.diverso |= c == 0 || v != campioni[canali * i + c - 1];
        }
    }
    campioni_ += n;
    if (campioni_ < kFinestraSalute) return;
    for (size_t c = 0; c < canali; ++c) {
        const Canale& k = canali_[c];
        const int64_t escursione = int64_t(k.massimo) - k.minimo;
        // Due canali identici: il microfono è uno solo, si tiene il primo.
        const bool bene = escursione >= kEscursioneMinima && k.al_limite < campioni_ / 4 && k.diverso;
        if (bene == vivo_[c]) prove_[c] = 0;
        else if (++prove_[c] >= kProveSalute) {
            vivo_[c] = bene;
            prove_[c] = 0;
        }
        canali_[c] = kVuoto;
    }
    campioni_ = 0;
}

void Guadagno::massimo_db(float db) {
    massimo_ = std::pow(10.0f, std::clamp(db, 0.0f, 36.0f) / 20.0f);
    guadagno_ = std::min(guadagno_, massimo_);
}

void Guadagno::elabora(const float* x, int16_t* y, size_t n, bool voce) {
    float e = 0;
    for (size_t i = 0; i < n; ++i) e += x[i] * x[i];
    e /= float(n);
    if (voce) {
        // Sale in fretta con la voce, scende piano: segue le frasi, non le sillabe.
        livello_ += (e > livello_ ? 0.2f : 0.01f) * (e - livello_);
        const float voluto = std::clamp(kVoluto / std::sqrt(livello_ + 1e-12f), 1.0f, massimo_);
        guadagno_ += (voluto < guadagno_ ? 0.3f : 0.03f) * (voluto - guadagno_);
    }
    applica(x, y, n, applicato_, guadagno_);
}

void Catena::azzera() {
    for (PassaAlto& f : filtri_) f.azzera();
    ritardo_.azzera();
    energia_.fill(0);
    fisso_ = kGuadagnoParola;
}

void Catena::elabora(const int32_t* stereo, int16_t* parola, int16_t* invio) {
    salute_.blocco(stereo, 2, kBlocco);
    std::array<std::array<float, kBlocco>, 2> canali;
    std::array<float, 2> adesso;
    for (size_t c = 0; c < 2; ++c) {
        misure_.vivi[c] = salute_.vivo(c);
        float e = 0;
        for (size_t i = 0; i < kBlocco; ++i) {
            const float v = filtri_[c](float(stereo[2 * i + c]) * kDa32Bit);
            canali[c][i] = v;
            e += v * v;
        }
        adesso[c] = e / kBlocco;
        energia_[c] += 0.2f * (adesso[c] - energia_[c]);
        misure_.livello_db[c] =
            misure_.vivi[c] ? std::clamp(10.0f * std::log10(energia_[c] + 1e-12f), -90.0f, 0.0f) : -90.0f;
    }

    std::array<float, kBlocco> mono;
    const bool s = misure_.vivi[0], d = misure_.vivi[1];
    const auto insieme = [&](const std::array<float, 2>& v) {
        return s && d ? 0.5f * (v[0] + v[1]) : s ? v[0] : d ? v[1] : 0.0f;
    };
    // Il fondo scende con il livello medio e risale piano (circa 3 dB al secondo); la voce si
    // riconosce sul singolo blocco, per non perdere l'attacco che serve alla direzione.
    fondo_ = std::max(std::min(fondo_ * 1.007f, insieme(energia_)), 1e-10f);
    const bool voce = insieme(adesso) > 4.0f * fondo_;
    if (s && d) {
        ritardo_.elabora(canali[0].data(), canali[1].data(), mono.data(), kBlocco, voce);
        misure_.direzione = ritardo_.valido();
        misure_.gradi = ritardo_.gradi();
    } else {
        misure_.direzione = false;
        if (s) mono = canali[0];
        else if (d) mono = canali[1];
        else mono.fill(0);
    }
    applica(mono.data(), parola, kBlocco, fisso_, kGuadagnoParola);
    guadagno_.elabora(mono.data(), invio, kBlocco, voce);
}

} // namespace voce
