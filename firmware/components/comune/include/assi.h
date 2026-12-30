// Assi dei microfoni. Stessa convenzione in componenti.json, scheda.h ed ESP-SR (esp_mic_layout.h): visti da sopra, x a destra
// di chi ascolta davanti, y verso il dietro. ESP-SR dà gli angoli da +x in senso antiorario, quindi «davanti» è 270;
// la pagina li vuole da davanti, positivi a destra, tra -180 e 180. Il controllo con componenti.json è in test/coerenza.py.
#pragma once

#include <cstddef>

#include "scheda.h"

namespace assi {
struct Punto {
    float x, y, z;
};
constexpr Punto espsr(size_t microfono) { // metri
    return {geometria::MICROFONI_MM[microfono][0] / 1000.0f, geometria::MICROFONI_MM[microfono][1] / 1000.0f, 0.0f};
}
constexpr float direzione(float gradi_espsr) {
    const float g = gradi_espsr + 90.0f;
    return g > 180.0f ? g - 360.0f : g; // ingresso da 0 a 360
}
static_assert(direzione(270) == 0 && direzione(0) == 90 && direzione(90) == 180 && direzione(180) == -90);
} // namespace assi
