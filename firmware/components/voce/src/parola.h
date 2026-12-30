// Parola di attivazione sulla scheda: modelli microWakeWord eseguiti con TensorFlow Lite Micro.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>

#include "caratteristiche.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"

namespace voce {

struct DatiModello {
  const char* id;
  const char* nome;
  const uint8_t* dati;
  uint8_t soglia;    // 0-255, consigliata da chi l'ha addestrato
  uint8_t finestra;  // quante probabilità si mediano
};

constexpr size_t kFinestraMassima = 10;
constexpr size_t kPassoMassimo = 4;  // righe per esecuzione: i modelli pubblici ne usano 1 o 3

// Un modello in corso: memoria dei suoni passati dentro il modello, media mobile e soglia.
class Modello {
 public:
  using Operazioni = tflite::MicroMutableOpResolver<20>;

  bool apri(const DatiModello& dati, const Operazioni& operazioni, tflite::MicroAllocator* memoria);
  void chiudi();
  void azzera();
  // Vero se il modello è stato eseguito (una volta ogni `passo` righe).
  bool elabora(const int8_t riga[kBande]);
  bool guasto() const { return guasto_; }
  uint8_t ultima() const { return finestra_[posizione_]; }
  uint32_t somma() const;
  uint8_t media() const { return static_cast<uint8_t>(somma() / lunghezza_); }
  bool sopra(uint8_t soglia) const { return somma() > uint32_t(soglia) * lunghezza_; }

 private:
  std::optional<tflite::MicroInterpreter> interprete_;
  std::array<uint8_t, kFinestraMassima> finestra_{};
  std::array<int8_t, kPassoMassimo * kBande> ingresso_{};
  uint8_t lunghezza_ = 1;
  uint8_t posizione_ = 0;
  uint8_t passo_ = 1;
  uint8_t righe_ = 0;
  bool guasto_ = false;
};

struct Punteggio {
  bool calcolato = false;  // il modello della parola è stato eseguito in questo passo
  uint8_t parola = 0;      // media della finestra, 0-255
  uint8_t voce = 255;      // probabilità che ci sia una voce
  bool scatta = false;
};

class Parola {
 public:
  // `blocco` resta di chi chiama: si può riusare per altro dopo `chiudi()`.
  // `voce` nullo = senza filtro voce.
  bool apri(const DatiModello& parola, const DatiModello* voce, uint8_t* blocco, size_t dimensione);
  void chiudi();
  void libera() { caratteristiche_.chiudi(); }  // dopo chiudi(): rende anche gli 8 kB delle caratteristiche
  bool aperta() const { return aperta_; }
  void soglia(uint8_t valore) { soglia_ = valore; }
  // Dimentica i suoni passati e tace per circa un secondo: evita di scattare due volte.
  void azzera();
  Punteggio elabora(const int16_t pcm[kPasso]);
  size_t memoria_usata() const { return usata_; }

 private:
  Modello::Operazioni operazioni_;
  Caratteristiche caratteristiche_;
  Modello parola_;
  Modello voce_;
  size_t usata_ = 0;
  uint8_t soglia_ = 255;
  uint8_t soglia_voce_ = 0;
  uint8_t attesa_ = 0;
  bool con_voce_ = false;
  bool aperta_ = false;
  bool pronte_ = false;
};

// Sensibilità 0-100 della pagina web in soglia: 50 = quella consigliata dal modello.
uint8_t soglia_da_sensibilita(uint8_t consigliata, uint8_t sensibilita);

}  // namespace voce
