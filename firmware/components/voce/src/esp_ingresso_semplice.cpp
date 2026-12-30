#include "esp_ingresso_semplice.h"

namespace voce {

bool IngressoSemplice::apri() {
    catena_.azzera();
    return true;
}

bool IngressoSemplice::leggi(BloccoIngresso& b) {
    if (!campioni(stereo_.data())) return false;
    catena_.elabora(stereo_.data(), parola_.data(), invio_.data());
    b.canali = 1;
    b.parola[0] = parola_.data();
    b.invio[0] = b.invio[1] = invio_.data();
    return true;
}

MisureIngresso IngressoSemplice::misure() {
    const MisureCatena& c = catena_.misure();
    MisureIngresso m;
    m.microfoni = 2;
    for (size_t i = 0; i < 2; ++i) {
        m.vivi[i] = c.vivi[i];
        m.usati[i] = true;
        m.livello_db[i] = c.livello_db[i];
    }
    m.gradi = c.gradi;
    m.direzione = c.direzione;
    m.persi = audio_.persi() * kBlocco;
    return m;
}

} // namespace voce
