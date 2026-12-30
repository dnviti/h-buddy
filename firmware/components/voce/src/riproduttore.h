// Dalla coda della risposta alla voce per il miscelatore: attesa iniziale, vuoti di rete, sfumature, suoni.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "catena.h"
#include "serbatoio.h"
#include "suoni.h"

namespace voce {

// Un compito comanda, uno riempie con scrivi(), uno solo chiama genera().
class Riproduttore {
public:
    // Comandi.
    void apri(int16_t* memoria, size_t campioni);
    void fine() { fine_ = true; }  // non arriva altro: suona ciò che resta
    void ferma() { ferma_ = true; } // sfuma e butta il resto
    bool finito() const { return !in_corso_; }
    void chiudi(); // solo se finito(): poi la memoria è libera
    void suona(Suono s) { richiesto_ = s; }
    bool suono_separato() const { return suoneria_.separata(); }
    bool suono_attivo() const { return suoneria_.attiva() || richiesto_ != Suono::Nessuno; } // solo dal compito delle casse

    // Rete.
    size_t scrivi(const int16_t* pcm, size_t n) { return accetta() ? coda_.scrivi(pcm, n) : 0; }
    size_t spazio() const { return accetta() ? coda_.liberi() : 0; }
    size_t in_coda() const { return coda_.pieni(); }

    // kBlocco campioni a 16 kHz per lato. Falso se è tutto silenzio e niente da fare.
    bool genera(float* sinistra, float* destra);
    uint32_t vuoti() const { return vuoti_; }

private:
    bool accetta() const { return in_corso_ && !fine_ && !ferma_; }
    void prendi(float* x);

    static constexpr size_t kScortaIniziale = 16 * 250; // 250 ms
    static constexpr size_t kScortaDopoVuoto = 16 * 400;

    Serbatoio coda_;
    std::atomic<bool> in_corso_{false}, fine_{false}, ferma_{false};
    std::atomic<Suono> richiesto_{Suono::Nessuno};
    std::atomic<uint32_t> vuoti_{0};
    size_t scorta_ = 0, scorta_massima_ = 0; // apri() le scrive prima di in_corso_
    // Solo di genera().
    Suoneria suoneria_;
    bool scorre_ = false;
};

} // namespace voce
