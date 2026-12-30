// Dice se la scheda sta dietro all'audio: si guarda ciò che si perde davvero, non solo quanto lavora.
#pragma once

#include <array>
#include <cstdint>

namespace voce {

struct Finestra { // ultimi secondi
    std::array<uint8_t, 2> core{}; // lavoro di ogni core, %
    uint32_t persi = 0;            // blocchi dei microfoni che nessuno ha letto in tempo
    uint32_t buchi = 0;            // blocchi delle casse arrivati tardi
    float riserva = 1;             // minimo spazio libero nella coda del front-end, 0-1
};

enum class Ritmo : uint8_t { Bene, AlLimite, NonRegge };

class TempoReale {
public:
    static constexpr uint8_t kLimite = 85; // %: sopra non resta posto per i picchi di Wi-Fi e Bluetooth

    // Una volta per finestra da 5 s. Peggiora dopo due finestre di fila, migliora dopo sei: un singolo intoppo non allarma.
    Ritmo aggiorna(const Finestra& f);
    Ritmo ritmo() const { return ritmo_; }
    void azzera() { *this = TempoReale{}; }

private:
    Ritmo ritmo_ = Ritmo::Bene;
    uint8_t peggio_ = 0, meglio_ = 0;
};

} // namespace voce
