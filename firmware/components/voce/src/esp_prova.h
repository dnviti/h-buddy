// Modo prova (CONFIG_VOCE_PROVA): audio iniettato al posto dei microfoni, e misure nel registro.
// Nel firmware normale tutto questo sparisce.
#pragma once

#include <cstdint>

#include "sdkconfig.h"

#if CONFIG_VOCE_PROVA && !CONFIG_VOCE_AFE
#include "esp_ingresso_semplice.h"
#endif

namespace voce {

#if CONFIG_VOCE_PROVA
constexpr bool kProva = true;
void prova_misura_modello(); // punteggi e tempi sul campione contenuto nel firmware
void prova_scattata();       // la parola è stata riconosciuta
void prova_tempi(uint32_t parola_us, uint32_t persi);
void prova_casse(uint32_t us);
#if CONFIG_VOCE_AFE
void prova_allineamento(const int16_t* alternati); // ritardo vero fra riferimento e microfono 1, nel registro
void prova_confronto_avvia(); // riceve registrazioni a 4 canali e le passa dal front-end scelto (esp_confronto.cpp)
#else
class IngressoProva final : public IngressoSemplice {
public:
    using IngressoSemplice::IngressoSemplice;

protected:
    bool campioni(int32_t* stereo) override; // un blocco ogni 10 ms, come dai microfoni
};
#endif
#else
constexpr bool kProva = false;
inline void prova_misura_modello() {}
inline void prova_scattata() {}
inline void prova_tempi(uint32_t, uint32_t) {}
inline void prova_casse(uint32_t) {}
inline void prova_allineamento(const int16_t*) {}
#endif

} // namespace voce
