// Riferimento dell'eco allineato ai microfoni. Casse e microfoni lavorano sullo stesso clock: ogni blocco ha un
// numero d'ordine, e basta quello. Se un blocco salta, i numeri saltano con lui e l'allineamento resta giusto.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "catena.h"
#include "serbatoio.h"

namespace voce {

class Allineatore {
public:
    // Chi suona: `quando` è il numero del blocco in cui questi campioni usciranno dalle casse.
    void suona(uint32_t quando, const int16_t* pcm);
    // Chi ascolta: ciò che le casse suonavano nel blocco `quando`; zeri se niente.
    void preleva(uint32_t quando, int16_t* pcm) const;
    void azzera();

private:
    static constexpr size_t kPosti = 16; // 160 ms: più della coda delle casse
    struct Posto {
        uint32_t quando = 0;
        bool pieno = false;
        std::array<int16_t, kBlocco> pcm{};
    };
    mutable Lucchetto l_;
    std::array<Posto, kPosti> posti_{};
};

// Ritardo del microfono rispetto al riferimento, in campioni, cercato fra 0 e `massimo`. Serve a controllare
// l'allineamento sulla scheda vera. `fiducia` è il picco della correlazione, fra 0 e 1.
struct RitardoMisurato {
    int campioni = 0;
    float fiducia = 0;
};
RitardoMisurato misura_ritardo(const int16_t* riferimento, const int16_t* microfono, size_t n, int massimo);

} // namespace voce
