// Catena d'ingresso: dai due microfoni a 24 bit alle due uscite mono a 16 bit.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "ritardo.h"

namespace voce {

constexpr size_t kBlocco = 160; // 10 ms

// Passa-alto del secondo ordine: toglie la continua del microfono e i rimbombi.
class PassaAlto {
public:
    explicit PassaAlto(float hz, float frequenza = kFrequenza);
    float operator()(float x) {
        const float y = b0_ * x + z1_;
        z1_ = -2.0f * b0_ * x - a1_ * y + z2_;
        z2_ = b0_ * x - a2_ * y;
        return y;
    }
    void azzera() { z1_ = z2_ = 0; }

private:
    float b0_, a1_, a2_;
    float z1_ = 0, z2_ = 0;
};

// Dice se un microfono è vivo. Un INMP441 collegato ha sempre un po' di rumore proprio:
// valori fermi, tutti zero o uguali all'altro canale vogliono dire filo staccato o pezzo guasto.
class Salute {
public:
    static constexpr size_t kMassimo = 4;
    // `campioni` alternati, 24 bit in alto; `canali` sempre uguale fra una chiamata e l'altra.
    void blocco(const int32_t* campioni, size_t canali, size_t n);
    void azzera();
    bool vivo(size_t canale) const { return vivo_[canale]; }

private:
    struct Canale {
        int32_t minimo, massimo;
        uint32_t al_limite;
        bool diverso; // dal canale prima
    };
    static constexpr Canale kVuoto{INT32_MAX, INT32_MIN, 0, false};
    std::array<Canale, kMassimo> canali_{kVuoto, kVuoto, kVuoto, kVuoto};
    std::array<uint8_t, kMassimo> prove_{};
    std::array<bool, kMassimo> vivo_{};
    uint32_t campioni_ = 0;
};

// Guadagno automatico della voce spedita, con limite: non satura mai e non alza il fondo quando nessuno parla.
class Guadagno {
public:
    void massimo_db(float db);
    void elabora(const float* ingresso, int16_t* uscita, size_t n, bool voce);
    float attuale() const { return guadagno_; }

private:
    float massimo_ = 8.0f, guadagno_ = 8.0f, applicato_ = 8.0f, livello_ = 0;
};

struct MisureCatena {
    std::array<bool, 2> vivi{};
    std::array<float, 2> livello_db{-90.0f, -90.0f};
    float gradi = 0;
    bool direzione = false;
};

class Catena {
public:
    void azzera();
    void guadagno_db(float db) { guadagno_.massimo_db(db); }
    // `stereo`: kBlocco coppie come arrivano da I2S. `parola`: guadagno fisso, per il modello.
    // `invio`: guadagno automatico, per l'assistente.
    void elabora(const int32_t* stereo, int16_t* parola, int16_t* invio);
    const MisureCatena& misure() const { return misure_; }

private:
    std::array<PassaAlto, 2> filtri_{PassaAlto(90.0f), PassaAlto(90.0f)};
    Salute salute_;
    Ritardo ritardo_;
    Guadagno guadagno_;
    MisureCatena misure_;
    std::array<float, 2> energia_{};
    float fondo_ = 1e-6f;
    float fisso_ = 1.0f;
};

} // namespace voce
