// Le funzioni di comune.h che riguardano la voce.
#include <cmath>
#include <cstring>

#include "comune.h"
#include "esp_voce.h"

namespace {
voce::Voce s_voce;
}

using voce::Evento;

esp_err_t voce_avvia(const ConfigVoce& c) { return s_voce.avvia(c); }
void voce_configura(const ConfigVoce& c) { s_voce.configura(c); }
void voce_volume(uint8_t percento) { s_voce.volume(percento); }
void voce_prova_suono(const char* nome) { s_voce.prova_suono(nome); }
void voce_aggiornamento(bool in_corso) { s_voce.aggiornamento(in_corso); }
MisureVoce voce_misure() { return s_voce.misure(); }

EsitoTasto voce_tasto(bool a_distanza) {
    using P = voce::Pressione;
    static_assert(int(EsitoTasto::Muto) == int(P::Muto) && int(EsitoTasto::Occupato) == int(P::Occupato) && int(EsitoTasto::SenzaRete) == int(P::SenzaRete));
    return static_cast<EsitoTasto>(s_voce.tasto(a_distanza)); // stessi valori, stesso ordine
}
void voce_muto(bool attivo) { s_voce.muto(attivo); }
void voce_ferma() { s_voce.manda(Evento::Ferma); }
void voce_pensa() { s_voce.manda(Evento::Pensa); }

void voce_errore(const char* codice) {
    s_voce.manda(std::strcmp(codice, "silenzio") == 0 ? Evento::NonHoSentito : Evento::Errore);
}

void voce_risposta_inizio(uint32_t frequenza) {
    // Il contratto prevede solo 16 kHz: a un'altra velocità la voce sarebbe deformata.
    s_voce.manda(frequenza == 16000 ? Evento::RispostaInizio : Evento::Errore);
}
size_t voce_risposta_audio(const int16_t* pcm, size_t n) { return s_voce.riproduttore().scrivi(pcm, n); }
size_t voce_risposta_spazio() { return s_voce.riproduttore().spazio(); }
void voce_risposta_fine(bool riascolta) { s_voce.manda(riascolta ? Evento::RispostaFineRiascolta : Evento::RispostaFine); }

bool voce_musica_inizio(uint32_t frequenza, uint8_t canali) { return frequenza == 48000 && canali == 2 && s_voce.musica_inizio(); }
size_t voce_musica_audio(const int16_t* pcm, size_t coppie) { return s_voce.musica_audio(pcm, coppie); }
size_t voce_musica_spazio() { return s_voce.musica_spazio(); }
void voce_musica_fine() { s_voce.musica_fine(); }
void voce_musica_pausa(bool in_pausa) { s_voce.musica_pausa(in_pausa); }
void voce_musica_ferma() { s_voce.musica_ferma(); }
MisureMusica voce_musica_misure() { return s_voce.musica_misure(); }
void voce_musica_uscita(bool esterna) { s_voce.musica_uscita(esterna); }
size_t voce_musica_preleva(int16_t* stereo48k, size_t coppie) { return s_voce.musica_preleva(stereo48k, coppie); }

bool voce_prova_eco([[maybe_unused]] MisuraEco& m) {
#if CONFIG_VOCE_AFE
    std::array<voce::EcoMicrofono, voce::kMicrofoni> e;
    if (!s_voce.prova_eco(e)) return false;
    m.valida = true;
    for (size_t c = 0; c < e.size(); ++c) {
        m.valida &= e[c].sentita;
        m.ritardo_ms[c] = e[c].sentita ? e[c].ritardo_ms : NAN;
        m.attenuazione_db[c] = e[c].sentita ? e[c].attenuazione_db : NAN;
    }
    return true;
#else
    return false;
#endif
}
