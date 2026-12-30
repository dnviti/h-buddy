// Da dove arriva la voce già pulita. Dietro può esserci la catena semplice di questo componente (nessuna
// cancellazione dell'eco), il front-end ESP-SR che toglie l'eco e separa le voci, o l'audio di prova.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "affettatore.h"
#include "catena.h"

namespace voce {

// Un blocco da 10 ms; i puntatori valgono fino alla prossima leggi().
struct BloccoIngresso {
    size_t canali = 0;                            // voci separate: 1 se il front-end ne dà una sola
    std::array<const int16_t*, kCanali> parola{}; // una per voce, per il modello della parola
    std::array<const int16_t*, kVie> invio{};     // le stesse per l'assistente; la via `canali` è quella unica
};

struct MisureIngresso {
    uint8_t microfoni = 0;    // quanti ce ne sono su questa scheda
    std::array<bool, kCanali> vivi{};
    std::array<bool, kCanali> usati{}; // entrano nell'elaborazione
    std::array<float, kCanali> livello_db{-90.0f, -90.0f, -90.0f, -90.0f};
    float gradi = 0;
    bool direzione = false;
    uint32_t persi = 0;       // campioni che nessuno ha letto in tempo
    float riserva = 1;        // minimo spazio libero nella coda del front-end dall'ultima lettura, 0-1
};

class Ingresso {
public:
    virtual bool apri() = 0;
    virtual void chiudi() = 0;
    // Aspetta il prossimo blocco, al massimo qualche decina di millisecondi. Falso se non è arrivato niente.
    virtual bool leggi(BloccoIngresso& b) = 0;
    virtual MisureIngresso misure() = 0;
    virtual void guadagno_db(float) {}

    // Con l'eco tolta la parola si ascolta anche mentre le casse suonano.
    virtual bool toglie_eco() const { return false; }

protected:
    ~Ingresso() = default;
};

} // namespace voce
