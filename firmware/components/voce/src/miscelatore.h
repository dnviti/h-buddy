// L'uscita delle casse: sempre 48 kHz stereo. Voce, suoni e musica con guadagni separati, poi un solo limite.
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "catena.h"
#include "musica.h"
#include "ricampiona.h"
#include "riproduttore.h"

namespace voce {

// Volume 0-100 in guadagno: ogni punto vale 0,45 dB, quindi i passi sembrano tutti uguali. 0 = muto.
float guadagno_da_volume(uint8_t percento);

class Miscelatore {
public:
    // Da qualunque compito.
    void volume(uint8_t generale, uint8_t musica);
    // Vero: la musica non va alle casse, la preleva l'uscita esterna con preleva_musica().
    void musica_fuori(bool si) { fuori_ = si; }
    bool musica_fuori() const { return fuori_; }
    // Le due casse suonano la stessa cosa: così un solo riferimento descrive tutta l'eco.
    void mono(bool si) { mono_ = si; }
    // `sempre`: si sente anche a volume zero (ascolto avviato a distanza: chi è nella stanza deve saperlo).
    void suona(Suono s, bool sempre) {
        voce_.suona(s);
        modo_ = sempre ? Modo::Almeno : Modo::Normale;
    }
    // Per il banco: volume fisso e basso, qualunque sia quello scelto.
    void suona_fisso(Suono s) {
        voce_.suona(s);
        modo_ = Modo::Fisso;
    }
    Riproduttore& voce() { return voce_; }
    Musica& musica() { return musica_; }

    // kBloccoUscita coppie. `riferimento`: kBlocco campioni mono a 16 kHz di ciò che suonano le casse, per
    // togliere l'eco dai microfoni; nullo se non serve. Falso se è tutto silenzio e niente da fare.
    bool genera(int16_t* stereo, int16_t* riferimento);
    // Musica con volume e abbassamento, per l'uscita esterna; kBloccoUscita coppie.
    bool preleva_musica(int16_t* stereo);

private:
    float volume_voluto();

    using Blocco = std::array<float, kBloccoUscita>;

    Riproduttore voce_;
    Musica musica_;
    std::atomic<float> volume_{0.0f};
    std::atomic<bool> fuori_{false}, mono_{false};
    enum class Modo : uint8_t { Normale, Almeno, Fisso };
    std::atomic<Modo> modo_{Modo::Normale};
    // Solo di genera().
    std::array<Sali, 2> sali_;
    Scendi scendi_;
    std::array<PassaAlto, 2> filtri_{PassaAlto(120.0f, 48000.0f), PassaAlto(120.0f, 48000.0f)};
    float volume_ora_ = 0, limite_ = 1;
    uint8_t coda_filtri_ = 0;
};

} // namespace voce
