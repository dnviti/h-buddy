#include "parole.h"

namespace voce {

bool Parole::apri(const DatiModello& parola, const DatiModello& voce, uint8_t* memoria, size_t per_canale, size_t canali) {
    chiudi();
    for (size_t c = 0; c < canali; ++c) {
        if (!parole_[c].apri(parola, &voce, memoria + c * per_canale, per_canale)) {
            chiudi();
            return false;
        }
        canali_ = c + 1;
    }
    return canali_ > 0;
}

void Parole::chiudi() {
    for (Parola& p : parole_) p.chiudi();
    canali_ = 0;
}

void Parole::libera() {
    chiudi();
    for (Parola& p : parole_) p.libera();
}

void Parole::soglia(uint8_t valore) {
    for (size_t c = 0; c < canali_; ++c) parole_[c].soglia(valore);
}

void Parole::azzera() {
    for (size_t c = 0; c < canali_; ++c) parole_[c].azzera();
}

Parole::Esito Parole::elabora(const std::array<const int16_t*, kCanali>& pcm) {
    Esito e;
    for (size_t c = 0; c < canali_; ++c) {
        const Punteggio p = parole_[c].elabora(pcm[c]);
        if (!parole_[c].aperta()) { // il modello si è fermato: meglio dirlo che ascoltare a metà
            chiudi();
            return {};
        }
        e.calcolato |= p.calcolato;
        const bool meglio = p.scatta != e.scatta ? p.scatta : p.parola > e.punteggio.parola;
        if (c > 0 && !meglio) continue;
        e.scatta = p.scatta;
        e.canale = c;
        e.punteggio = p;
    }
    return e;
}

} // namespace voce
