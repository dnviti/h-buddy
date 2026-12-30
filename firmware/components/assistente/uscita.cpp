// Dal microfono alla rete: un serbatoio che assorbe i vuoti del Wi-Fi. Chi parla non aspetta mai.
#include <algorithm>
#include <cstring>

#include "comune.h"
#include "interno.h"
#include "sistema.h"

namespace {
constexpr size_t SERBATOIO = 5120; // campioni: 320 ms di voce
SemaphoreHandle_t s_blocco;        // tenuto solo per una copia
struct {
    int16_t* dati;
    size_t testa, pieni;
    uint32_t giro;
    bool chiuso;
} s_uscita;
} // namespace

bool uscita_prepara() {
    s_blocco = xSemaphoreCreateMutex();
    s_uscita.dati = static_cast<int16_t*>(malloc(SERBATOIO * 2));
    s_uscita.chiuso = true;
    return s_uscita.dati != nullptr;
}

void uscita_apri(uint32_t giro) {
    Blocco b(s_blocco);
    s_uscita.testa = s_uscita.pieni = 0;
    s_uscita.giro = giro;
    s_uscita.chiuso = !s_uscita.dati;
}

size_t uscita_prendi(uint32_t giro, int16_t* pcm, size_t massimo) {
    Blocco b(s_blocco);
    // Pezzi da 40 ms; un avanzo più piccolo parte solo alla fine.
    if (s_uscita.giro != giro || (s_uscita.pieni < massimo && !s_uscita.chiuso)) return 0;
    const size_t n = std::min(massimo, s_uscita.pieni);
    const size_t primo = std::min(n, SERBATOIO - s_uscita.testa);
    memcpy(pcm, s_uscita.dati + s_uscita.testa, primo * 2);
    memcpy(pcm + primo, s_uscita.dati, (n - primo) * 2);
    s_uscita.testa = (s_uscita.testa + n) % SERBATOIO;
    s_uscita.pieni -= n;
    return n;
}

bool uscita_finita(uint32_t giro) {
    Blocco b(s_blocco);
    return s_uscita.giro == giro && s_uscita.chiuso && !s_uscita.pieni;
}

bool assistente_audio(const int16_t* pcm, size_t n) {
    Blocco b(s_blocco);
    if (s_uscita.chiuso || SERBATOIO - s_uscita.pieni < n) return false;
    const size_t coda = (s_uscita.testa + s_uscita.pieni) % SERBATOIO;
    const size_t primo = std::min(n, SERBATOIO - coda);
    memcpy(s_uscita.dati + coda, pcm, primo * 2);
    memcpy(s_uscita.dati, pcm + primo, (n - primo) * 2);
    s_uscita.pieni += n;
    return true;
}

void assistente_fine_audio() {
    Blocco b(s_blocco);
    s_uscita.chiuso = true;
}
