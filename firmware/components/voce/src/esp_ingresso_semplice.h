// Due microfoni, filtri e somma allineata: per la scheda che non può togliere l'eco.
#pragma once

#include "esp_audio.h"
#include "ingresso.h"

namespace voce {

class IngressoSemplice : public Ingresso {
public:
    explicit IngressoSemplice(Audio& audio) : audio_(audio) {}
    bool apri() override;
    void chiudi() override {}
    bool leggi(BloccoIngresso& b) override;
    MisureIngresso misure() override;
    void guadagno_db(float db) override { catena_.guadagno_db(db); }

protected:
    virtual bool campioni(int32_t* stereo) { return audio_.leggi(stereo); }
    ~IngressoSemplice() = default;
    Audio& audio_;

private:
    Catena catena_;
    std::array<int32_t, 2 * kBlocco> stereo_{};
    std::array<int16_t, kBlocco> parola_{}, invio_{};
};

} // namespace voce
