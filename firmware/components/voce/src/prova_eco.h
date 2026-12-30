// Misura dell'eco dal banco: si registra ciò che le casse suonano e ciò che ogni microfono sente, poi si confronta.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "catena.h"

namespace voce {

// Un compito prepara e aspetta, un altro (quello dei microfoni) riempie.
class Registratore {
public:
    static constexpr size_t kCampioni = 51 * kBlocco; // mezzo secondo a 16 kHz
    // `memoria`: canali * kCampioni, un canale dopo l'altro. Resta di chi chiama fino a pronto() o smetti().
    void inizia(int16_t* memoria, size_t canali);
    bool pronto() const { return stato_ == Stato::Pronto; }
    // Dopo la chiamata può essere ancora in corso la copia di un blocco: aspettare 20 ms prima di liberare la memoria.
    void smetti() { stato_ = Stato::Fermo; }
    void blocco(const int16_t* alternati); // kBlocco campioni per canale

private:
    enum class Stato : uint8_t { Fermo, Registra, Pronto };
    std::atomic<Stato> stato_{Stato::Fermo};
    int16_t* memoria_ = nullptr;
    size_t canali_ = 0, presi_ = 0;
};

struct EcoMicrofono {
    bool sentita = false;
    float ritardo_ms = 0;      // rispetto al riferimento; negativo = i due non sono allineati
    float attenuazione_db = 0; // quanto il microfono sente meno del segnale digitale
};
// n campioni a 16 kHz per ciascuno.
EcoMicrofono misura_eco(const int16_t* riferimento, const int16_t* microfono, size_t n);

} // namespace voce
