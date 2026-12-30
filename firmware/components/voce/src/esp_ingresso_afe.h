// Quattro microfoni in passo con le casse, eco tolta da ESP-SR.
#pragma once

#include <atomic>

#include "allineatore.h"
#include "esp_afe.h"
#include "esp_audio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "ingresso.h"
#include "prova_eco.h"
#include "ricampiona.h"

namespace voce {

class IngressoAfe final : public Ingresso {
public:
    IngressoAfe(Audio& audio, const Allineatore& casse) : audio_(audio), casse_(casse) {}
    // Vero se cambia qualcosa: vale dalla prossima apri().
    bool scegli(Elaborazione e, uint8_t microfoni);
    bool apri() override;
    void chiudi() override;
    bool leggi(BloccoIngresso& b) override;
    MisureIngresso misure() override;
    void guadagno_db(float db) override;
    Registratore& registratore() { return registratore_; }
    bool toglie_eco() const override { return afe_.aperto(); }

private:
    static constexpr size_t kMassimoPezzo = 1024;

    void alimenta();
    void prepara_blocco(const int32_t* campioni, int16_t* alternati);

    Audio& audio_;
    const Allineatore& casse_;
    Elaborazione quale_ = Elaborazione::Automatica;
    uint8_t quanti_ = kMicrofoni;
    Afe afe_;
    Registratore registratore_;
    TaskHandle_t compito_ = nullptr;
    std::atomic<bool> ferma_{false};

    // Solo del compito che alimenta il front-end.
    std::array<Scendi, kMicrofoni> scendi_;   // con i microfoni a 48 kHz
    std::array<Ritarda, kMicrofoni> ritarda_; // con i microfoni a 16 kHz
    Salute salute_;
    std::array<int32_t, kMicrofoni * kBloccoMicrofoni> campioni_{};
    std::array<int16_t, Afe::kIngressi * (kMassimoPezzo + kBlocco)> pezzo_{};
    std::array<float, kMicrofoni> energia_{};
    std::array<std::atomic<float>, kMicrofoni> livello_{};
    std::array<std::atomic<bool>, kMicrofoni> vivi_{};

    // Solo di chi chiama leggi().
    Affettatore<kMassimoPezzo> fette_;
    size_t canali_ = 1;
    float gradi_ = -1, riserva_ = 1;
    std::array<Guadagno, kVie> guadagni_;
    std::array<std::array<int16_t, kBlocco>, kCanali> parola_{};
    std::array<std::array<int16_t, kBlocco>, kVie> invio_{};
};

} // namespace voce
