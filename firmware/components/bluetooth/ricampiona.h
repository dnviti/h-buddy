// Da 48 a 44,1 kHz stereo: filtro a sinc finestrato, rapporto esatto 147/160. Nessuna dipendenza dalla scheda.
#pragma once

#include <cstddef>
#include <cstdint>

class Ricampiona {
public:
    static constexpr int FASI = 147, PASSO = 160, PESI = 24;
    Ricampiona();
    void azzera();
    // Coppie a 48 kHz che servono per produrre `uscita` coppie a 44,1 kHz.
    size_t servono(size_t uscita) const { return (fase_ + uscita * PASSO) / FASI; }
    // `ingresso` contiene esattamente servono(n) coppie.
    void produci(const int16_t* ingresso, int16_t* uscita, size_t n);

private:
    void entra(const int16_t* coppia);
    int16_t pesi_[FASI][PESI];
    int16_t storia_[2][2 * PESI]; // doppia, così gli ultimi PESI campioni sono sempre contigui
    int dove_ = 0;
    size_t fase_ = 0;
};
