#include "ricampiona.h"

#include <cmath>
#include <cstring>

Ricampiona::Ricampiona() {
    constexpr double PI = 3.14159265358979323846;
    constexpr double TAGLIO = 0.5 * FASI / PASSO * 0.94; // cicli per campione a 48 kHz: circa 20,7 kHz
    for (int f = 0; f < FASI; f++) {
        double p[PESI], somma = 0;
        for (int k = 0; k < PESI; k++) {
            // Peso del campione vecchio di k posti, per un istante che cade f/147 dopo l'ultimo «centro».
            const double x = k - (PESI / 2 - 1) - 1 + static_cast<double>(f) / FASI;
            const double sinc = fabs(x) < 1e-9 ? 2 * TAGLIO : sin(2 * PI * TAGLIO * x) / (PI * x);
            const double u = x / (PESI / 2.0);
            const double finestra = fabs(u) >= 1 ? 0 : 0.42 + 0.5 * cos(PI * u) + 0.08 * cos(2 * PI * u);
            somma += p[k] = sinc * finestra;
        }
        int resto = 32767, massimo = 0;
        for (int k = 0; k < PESI; k++) {
            pesi_[f][k] = static_cast<int16_t>(lround(p[k] / somma * 32767));
            resto -= pesi_[f][k];
            if (pesi_[f][k] > pesi_[f][massimo]) massimo = k;
        }
        pesi_[f][massimo] += resto; // guadagno uguale in ogni fase: senza, si sente un fischio
    }
    azzera();
}

void Ricampiona::azzera() {
    memset(storia_, 0, sizeof storia_);
    dove_ = 0;
    fase_ = 0;
}

void Ricampiona::entra(const int16_t* coppia) {
    dove_ = dove_ == 0 ? PESI - 1 : dove_ - 1;
    for (int c = 0; c < 2; c++) storia_[c][dove_] = storia_[c][dove_ + PESI] = coppia[c];
}

void Ricampiona::produci(const int16_t* ingresso, int16_t* uscita, size_t n) {
    for (; n; n--) {
        for (fase_ += PASSO; fase_ >= FASI; fase_ -= FASI) {
            entra(ingresso);
            ingresso += 2;
        }
        for (int c = 0; c < 2; c++) {
            const int16_t *s = storia_[c] + dove_, *p = pesi_[fase_];
            int64_t somma = 1 << 14;
            for (int k = 0; k < PESI; k++) somma += static_cast<int32_t>(s[k]) * p[k];
            somma >>= 15;
            *uscita++ = static_cast<int16_t>(somma > 32767 ? 32767 : somma < -32768 ? -32768 : somma);
        }
    }
}
