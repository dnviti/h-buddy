// Piccoli suoni calcolati al momento: nessun file.
#pragma once

#include <cstddef>
#include <cstdint>

namespace voce {

enum class Suono : uint8_t { Nessuno, Ascolto, Fine, Errore, MicrofoniSpenti, MicrofoniAccesi, Prova, TonoSinistra, TonoDestra, TonoEntrambe, Fruscio };

constexpr uint16_t kFruscio = 0xffff;

struct Nota {
    uint16_t hz; // 0 = pausa, kFruscio = rumore
    uint16_t ms;
    uint8_t dove; // 1 sinistra, 2 destra, 3 tutte e due
};

class Suoneria {
public:
    void inizia(Suono suono);
    bool attiva() const { return nota_ != nullptr; }
    // Il suono usa le due casse una per volta: non va mescolato in mono.
    bool separata() const { return attiva() && separata_; }
    // Somma il suono a `sinistra` e `destra`.
    void aggiungi(float* sinistra, float* destra, size_t n);

private:
    void prossima();

    const Nota* nota_ = nullptr;
    uint8_t rimaste_ = 0;
    bool separata_ = false;
    uint32_t caso_ = 1;
    uint32_t campione_ = 0, durata_ = 0;
    float seno_ = 0, coseno_ = 1; // oscillatore a rotazione: niente sin() per campione
    float rs_ = 0, rc_ = 1;
};

} // namespace voce
