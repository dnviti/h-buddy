// Il front-end ESP-SR 3.0: toglie l'eco con il riferimento digitale e usa fino a quattro microfoni. Un solo involucro per le
// due elaborazioni, così si confrontano sulla stessa scheda e con gli stessi suoni.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "affettatore.h"
#include "esp_afe_sr_iface.h"
#include "esp_err.h"

namespace voce {

enum class Elaborazione : uint8_t {
    Automatica,
    VoceLontana,  // FAR_FIELD + AECNET1: una voce sola, eco residua tolta da una rete neurale
    VociSeparate, // MIMO: una voce per direzione
};

class Afe {
public:
    static constexpr size_t kMontati = 4;
    static constexpr size_t kIngressi = kMontati + 1; // tutti i microfoni montati e il riferimento, alternati
    struct Risultato {
        size_t canali = 0;                    // voci separate
        size_t n = 0;                         // campioni per via
        std::array<const int16_t*, kVie> vie{}; // la via `canali` è quella unica
        float gradi = -1;                     // da dove viene la voce scelta; -1 = non si sa
        float riserva = 1;                    // spazio libero nella coda interna, 0-1
    };

    // `microfoni`: 4, 3 o 2. Gli altri restano montati ma non entrano nei calcoli.
    esp_err_t apri(Elaborazione quale, uint8_t microfoni);
    static bool usato(size_t microfono, uint8_t quanti);
    void chiudi();
    bool aperto() const { return dati_ != nullptr; }
    Elaborazione elaborazione() const { return quale_; }
    size_t campioni_per_volta() const { return per_volta_; }
    void dai(const int16_t* alternati) { iface_->feed(dati_, alternati); }
    bool prendi(Risultato& r, uint32_t attesa_ms);

private:
    const esp_afe_sr_iface_t* iface_ = nullptr;
    esp_afe_sr_data_t* dati_ = nullptr;
    Elaborazione quale_ = Elaborazione::Automatica;
    size_t per_volta_ = 0;
};

} // namespace voce
