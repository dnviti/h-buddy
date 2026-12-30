// Ritardo fra i due microfoni con una correlazione leggera, e somma allineata.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace voce {

constexpr float kDistanzaMicrofoni = 0.060f;  // m, componenti.json
constexpr float kVelocitaSuono = 343.0f;      // m/s
constexpr float kFrequenza = 16000.0f;
constexpr float kRitardoMassimo = kDistanzaMicrofoni / kVelocitaSuono * kFrequenza;  // 2,8 campioni

class Ritardo {
public:
    static constexpr int kSpostamenti = 4; // si cerca fra -4 e +4 campioni
    static constexpr size_t kMassimo = 160;

    void azzera();
    // `ascolta` falso: si allinea con l'ultimo ritardo, senza aggiornarlo.
    void elabora(const float* sinistro, const float* destro, float* somma, size_t n, bool ascolta);
    // Positivo se il destro è in ritardo, cioè se la voce viene da sinistra.
    float campioni() const { return ritardo_; }
    bool valido() const { return valido_ > 0; }
    float coerenza() const { return coerenza_; }
    float gradi() const; // 0 davanti, negativo a sinistra

private:
    void stima(const float* sinistro, const float* destro, size_t n);
    void aggiorna(const float* s, const float* d, size_t n, float es, float ed);

    static constexpr size_t kPrima = 8; // campioni del blocco precedente
    using Riga = std::array<float, kPrima + kMassimo>;
    Riga riga_s_{}, riga_d_{};
    std::array<float, 2 * kSpostamenti> bianco_s_{}, bianco_d_{};
    std::array<float, 2 * kSpostamenti + 1> correlazione_{};
    float energia_s_ = 0, energia_d_ = 0;
    float ultimo_s_ = 0, ultimo_d_ = 0;
    float ritardo_ = 0, applicato_ = 0, coerenza_ = 0;
    float recente_ = 0;
    uint8_t valido_ = 0;
};

} // namespace voce
