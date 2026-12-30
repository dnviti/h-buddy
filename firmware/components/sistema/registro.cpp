// Registro circolare nella memoria lenta RTC: non toglie memoria all'audio e resta dopo un blocco o un riavvio.
// Si perde solo togliendo corrente.
#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "resta.h"
#include "esp_log.h"
#include "sistema.h"

namespace {
constexpr size_t GRANDEZZA = 6144;
constexpr uint32_t FIRMA = 0x414c5432;
struct Anello {
    uint32_t firma;
    uint32_t testa;  // prossimo byte da scrivere
    uint32_t pieno;  // 1 se ha già fatto un giro
    char dati[GRANDEZZA];
};
RESTA_DOPO_RIAVVIO Anello s_anello;
SemaphoreHandle_t s_blocco;
char s_riga[176]; // protetta da s_blocco
vprintf_like_t s_seriale;

void metti(const char* t, size_t n) {
    for (size_t i = 0; i < n; i++) {
        s_anello.dati[s_anello.testa] = t[i];
        if (++s_anello.testa == GRANDEZZA) {
            s_anello.testa = 0;
            s_anello.pieno = 1;
        }
    }
}

int scrivi(const char* formato, va_list argomenti) {
    if (!xPortInIsrContext() && xSemaphoreTake(s_blocco, pdMS_TO_TICKS(20)) == pdTRUE) {
        va_list copia;
        va_copy(copia, argomenti);
        int n = vsnprintf(s_riga, sizeof s_riga, formato, copia);
        va_end(copia);
        if (n >= static_cast<int>(sizeof s_riga)) {
            n = sizeof s_riga - 1;
            s_riga[n - 1] = '\n';
        }
        if (n > 0) metti(s_riga, n);
        xSemaphoreGive(s_blocco);
    }
    return s_seriale(formato, argomenti);
}
} // namespace

void registro_avvia() {
    if (s_anello.firma != FIRMA || s_anello.testa >= GRANDEZZA || s_anello.pieno > 1) {
        s_anello.testa = s_anello.pieno = 0;
        s_anello.firma = FIRMA;
    }
    s_blocco = xSemaphoreCreateMutex();
    static constexpr char AVVIO[] = "I (0) avvio: ---- riavvio ----\n";
    metti(AVVIO, sizeof AVVIO - 1);
    s_seriale = esp_log_set_vprintf(scrivi);
}

void registro_leggi(void (*riga)(void*, const char*, size_t), void* arg) {
    char testo[176];
    size_t n = 0;
    uint32_t p, resto;
    {
        Blocco b(s_blocco);
        p = s_anello.pieno ? s_anello.testa : 0;
        resto = s_anello.pieno ? GRANDEZZA : s_anello.testa;
    }
    // La prima riga dopo un giro completo è tagliata: si salta. Chi scrive intanto può solo rovinare le righe più vecchie.
    bool salta = resto == GRANDEZZA;
    while (resto--) {
        const char c = s_anello.dati[p];
        p = p + 1 == GRANDEZZA ? 0 : p + 1;
        if (c == '\n') {
            if (!salta && n) riga(arg, testo, n);
            salta = false;
            n = 0;
        } else if (n < sizeof testo) testo[n++] = c;
    }
}
