// Caratteristiche del suono per microWakeWord: 40 bande ogni 10 ms.
// Stesso codice C e stessi numeri usati nell'addestramento dei modelli.
#pragma once

#include <cstddef>
#include <cstdint>

#include "frontend.h"

namespace voce {

constexpr size_t kPasso = 160;  // 10 ms a 16 kHz
constexpr size_t kBande = 40;

class Caratteristiche {
 public:
  Caratteristiche() = default;
  ~Caratteristiche();
  Caratteristiche(const Caratteristiche&) = delete;
  Caratteristiche& operator=(const Caratteristiche&) = delete;

  bool apri();  // riserva circa 8 kB, una volta sola
  void chiudi();
  void azzera();
  // kPasso campioni; vero se `uscita` contiene una riga nuova.
  bool elabora(const int16_t* pcm, int8_t uscita[kBande]);

 private:
  FrontendState stato_{};
  bool aperte_ = false;
};

}  // namespace voce
