// Musica a 48 kHz stereo: riserva per i ritardi di rete, pausa, volume e abbassamento durante il dialogo.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "serbatoio.h"

namespace voce {

constexpr size_t kBloccoUscita = 480; // 10 ms a 48 kHz

// Un compito comanda, uno riempie con scrivi(), uno solo chiama aggiungi().
class Musica {
public:
    // `campioni` pari: la memoria resta di chi chiama fino a chiudi().
    void apri(int16_t* memoria, size_t campioni);
    void fine() { fine_ = true; }   // suona la riserva e poi finisce
    void ferma() { ferma_ = true; } // sfuma e butta il resto
    void pausa(bool si) { pausa_ = si; }
    bool finita() const { return !in_corso_; }
    void chiudi(); // solo se finita()

    void volume(float guadagno) { volume_ = guadagno; }
    // Livello della musica (0-1) finché la conversazione è aperta. Non tocca mai il volume scelto.
    void livello_durante(float livello) { durante_ = livello; }
    void abbassa(bool si) { abbassa_ = si; }
    bool abbassata() const { return abbassa_; }
    // A zero del tutto, senza fermarla: si ascolta la risposta a una domanda, e una canzone non deve poter confermare.
    void zitta(bool si) { zitta_ = si; }

    size_t scrivi(const int16_t* stereo, size_t coppie) { return accetta() ? coda_.scrivi(stereo, 2 * coppie) / 2 : 0; }
    size_t spazio() const { return accetta() ? coda_.liberi() / 2 : 0; }

    // Somma kBloccoUscita coppie, già con volume e abbassamento. Falso se tace.
    bool aggiungi(float* sinistra, float* destra);

    bool in_pausa() const { return pausa_; }
    uint32_t posizione_ms() const { return coppie_ / 48; }
    uint32_t vuoti() const { return vuoti_; }

private:
    bool accetta() const { return in_corso_ && !fine_ && !ferma_; }
    float guadagno_abbassamento();

    Serbatoio coda_;
    std::atomic<bool> in_corso_{false}, fine_{false}, ferma_{false}, pausa_{false}, abbassa_{false}, zitta_{false};
    std::atomic<float> volume_{0.0f}, durante_{0.1f};
    std::atomic<uint32_t> coppie_{0}, vuoti_{0};
    size_t scorta_ = 0, capienza_ = 0; // apri() le scrive prima di in_corso_
    // Solo di aggiungi().
    float discesa_ = 0;  // 0 = piena, 1 = abbassata
    float presenza_ = 1; // 0 = zitta
    float volume_ora_ = 0, ultimo_ = 0;
    bool scorre_ = false;
};

} // namespace voce
