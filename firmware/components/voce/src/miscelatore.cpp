#include "miscelatore.h"

#include <algorithm>
#include <cmath>

namespace voce {
namespace {

constexpr float kTetto = 0.89f;       // -1 dB
constexpr uint8_t kVolumeAvviso = 40; // per i suoni che devono sentirsi sempre
constexpr uint8_t kVolumeFisso = 60;  // toni e fruscio del banco
constexpr float kPassoVolume = 0.08f; // per blocco: da 0 a 100 in circa 130 ms
constexpr float kRisalita = 0.02f;    // il limite torna su in circa mezzo secondo

int16_t a_16_bit(float x) { return static_cast<int16_t>(std::lrintf(std::clamp(x, -1.0f, 1.0f) * 32767.0f)); }

} // namespace

float guadagno_da_volume(uint8_t percento) {
    if (percento == 0) return 0;
    return std::pow(10.0f, float(std::min<int>(percento, 100) - 100) * 0.45f / 20.0f);
}

float Miscelatore::volume_voluto() {
    static const float avviso = guadagno_da_volume(kVolumeAvviso) * kTetto, fisso = guadagno_da_volume(kVolumeFisso) * kTetto;
    if (modo_ != Modo::Normale && !voce_.suono_attivo()) modo_ = Modo::Normale;
    const float v = volume_;
    return modo_ == Modo::Fisso ? fisso : modo_ == Modo::Almeno ? std::max(v, avviso) : v;
}

void Miscelatore::volume(uint8_t generale, uint8_t musica) {
    // Una sorgente sola non arriva mai al limite: lavora solo quando due si sommano.
    volume_ = guadagno_da_volume(generale) * kTetto;
    musica_.volume(guadagno_da_volume(generale) * guadagno_da_volume(musica) * kTetto);
}

bool Miscelatore::genera(int16_t* stereo, int16_t* riferimento) {
    Blocco s{}, d{};
    const float da = volume_ora_;
    volume_ora_ += std::clamp(volume_voluto() - volume_ora_, -kPassoVolume, kPassoVolume);

    std::array<float, kBlocco> vs, vd;
    const bool parla = voce_.genera(vs.data(), vd.data());
    coda_filtri_ = parla ? 2 : coda_filtri_ > 0 ? coda_filtri_ - 1 : 0;
    if (parla || coda_filtri_ > 0) {
        const float passo = (volume_ora_ - da) / float(kBlocco);
        for (size_t i = 0; i < kBlocco; ++i) {
            const float g = da + passo * float(i + 1);
            vs[i] *= g;
            vd[i] *= g;
        }
        sali_[0](vs.data(), s.data(), kBlocco);
        sali_[1](vd.data(), d.data(), kBlocco);
    }
    const bool suona = !fuori_ && musica_.aggiungi(s.data(), d.data());

    if (mono_ && !voce_.suono_separato()) {
        for (size_t i = 0; i < kBloccoUscita; ++i) s[i] = d[i] = 0.5f * (s[i] + d[i]);
    }
    float picco = 0;
    for (size_t i = 0; i < kBloccoUscita; ++i) {
        s[i] = filtri_[0](s[i]); // le casse da 4 cm sotto i 120 Hz non rendono: si risparmia corsa e corrente
        d[i] = filtri_[1](d[i]);
        picco = std::max({picco, std::fabs(s[i]), std::fabs(d[i])});
    }
    // Il blocco intero è già qui: il limite scende prima del picco, e risale piano.
    const float limite = std::min(picco > kTetto ? kTetto / picco : 1.0f, limite_ + kRisalita);
    float g = std::min(limite_, picco * limite_ > kTetto ? limite : 1.0f);
    const float passo = (limite - g) / float(kBloccoUscita);
    limite_ = limite;
    for (size_t i = 0; i < kBloccoUscita; ++i) {
        g += passo;
        s[i] *= g;
        d[i] *= g;
        stereo[2 * i] = a_16_bit(s[i]);
        stereo[2 * i + 1] = a_16_bit(d[i]);
    }
    if (riferimento != nullptr) {
        for (size_t i = 0; i < kBloccoUscita; ++i) s[i] = 0.5f * (s[i] + d[i]);
        scendi_(s.data(), vs.data(), kBlocco);
        for (size_t i = 0; i < kBlocco; ++i) riferimento[i] = a_16_bit(vs[i]);
    }
    return parla || suona || (!fuori_ && !musica_.finita() && !musica_.in_pausa()) || picco > 1e-5f;
}

bool Miscelatore::preleva_musica(int16_t* stereo) {
    Blocco s{}, d{};
    const bool suona = fuori_ && musica_.aggiungi(s.data(), d.data());
    for (size_t i = 0; i < kBloccoUscita; ++i) {
        stereo[2 * i] = a_16_bit(s[i]);
        stereo[2 * i + 1] = a_16_bit(d[i]);
    }
    return suona;
}

} // namespace voce
