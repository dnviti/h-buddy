// La parola di attivazione cercata in ogni voce separata: chi la dice viene poi ascoltato da solo.
#pragma once

#include <array>

#include "affettatore.h"
#include "parola.h"

namespace voce {

class Parole {
public:
    struct Esito {
        bool calcolato = false;
        bool scatta = false;
        size_t canale = 0;    // la voce con il punteggio più alto
        Punteggio punteggio{};
    };

    // `memoria`: `per_canale` byte per ogni canale, allineati a 16; resta di chi chiama.
    bool apri(const DatiModello& parola, const DatiModello& voce, uint8_t* memoria, size_t per_canale, size_t canali);
    void chiudi();
    void libera();
    bool aperte() const { return canali_ > 0 && parole_[0].aperta(); }
    size_t canali() const { return canali_; }
    void soglia(uint8_t valore);
    void azzera();
    Esito elabora(const std::array<const int16_t*, kCanali>& pcm);

private:
    std::array<Parola, kCanali> parole_;
    size_t canali_ = 0;
};

} // namespace voce
