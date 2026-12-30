// Modelli contenuti nel firmware. Per aggiungerne uno: file .tflite in modelli/, riga qui e in CMakeLists.txt.
#pragma once

#include <span>

#include "parola.h"

namespace voce {

std::span<const DatiModello> modelli();
const DatiModello& modello(const char* id); // sconosciuto: il primo
const DatiModello& modello_voce();          // dice se c'è una voce umana

} // namespace voce
