#include "dialogo.h"

namespace voce {

const char* fase_nome(Fase f) {
    constexpr const char* nomi[] = {"ferma", "senza_rete", "muto", "riposo", "ascolto", "pensa", "parla", "pausa", "errore"};
    return nomi[static_cast<uint8_t>(f)];
}

void Dialogo::vai(Fase f, uint32_t adesso) {
    fase_ = f;
    da_ = adesso;
}

void Dialogo::riposa(uint32_t adesso) {
    vai(s_.bloccato ? Fase::Ferma : !s_.pronto ? Fase::SenzaRete : muto_ ? Fase::Muto : Fase::Riposo, adesso);
}

void Dialogo::ascolta(const char* origine, uint32_t adesso, bool a_distanza) {
    if (!s_.pronto || muto_) return riposa(adesso);
    if (!s_.microfoni || !c_.inizia(origine)) return sbaglia(adesso);
    if (suoni_ || a_distanza) c_.suona(Suono::Ascolto, a_distanza);
    seguito_ = false;
    vai(Fase::Ascolto, adesso);
}

void Dialogo::riapri(uint32_t adesso) {
    ascolta("seguito", adesso);
    seguito_ = true;
}

void Dialogo::interrompi(uint32_t adesso) {
    c_.annulla();
    c_.ferma_risposta();
    riposa(adesso);
}

void Dialogo::sbaglia(uint32_t adesso) {
    c_.annulla();
    c_.ferma_risposta();
    c_.suona(Suono::Errore);
    vai(Fase::Errore, adesso);
}

void Dialogo::evento(Evento e, uint32_t adesso) {
    if (fase_ == Fase::Ferma) return;
    const bool aspetta = fase_ == Fase::Riposo || fase_ == Fase::Muto || fase_ == Fase::Errore; // nessun giro in corso
    switch (e) {
    case Evento::Parola:
        if (!aspetta_parola()) break;
        if (in_dialogo()) { // interrotto a voce: il giro vecchio si chiude prima di aprirne uno nuovo
            c_.annulla();
            c_.ferma_risposta();
        }
        ascolta("parola", adesso);
        break;
    case Evento::Pensa:
        // Da fermo arriva dopo una domanda scritta nella pagina web.
        if (fase_ != Fase::Ascolto && !aspetta) break;
        if (fase_ == Fase::Ascolto && suoni_) c_.suona(Suono::Fine);
        c_.prepara_risposta();
        vai(Fase::Pensa, adesso);
        break;
    case Evento::RispostaInizio:
        if (fase_ != Fase::Ascolto && fase_ != Fase::Pensa && !aspetta) break;
        if (fase_ != Fase::Pensa) c_.prepara_risposta();
        finita_ = riascolta_ = false;
        vai(Fase::Parla, adesso);
        break;
    case Evento::RispostaFine:
    case Evento::RispostaFineRiascolta:
        if (fase_ != Fase::Pensa && (fase_ != Fase::Parla || finita_)) break;
        c_.fine_risposta();
        finita_ = true;
        riascolta_ = e == Evento::RispostaFineRiascolta;
        vai(Fase::Parla, adesso);
        break;
    case Evento::Ferma:
        if (in_dialogo()) interrompi(adesso);
        break;
    case Evento::NonHoSentito:
        // Silenzio dopo la parola o dopo una domanda: si torna a riposo senza rimproveri.
        if (in_dialogo()) interrompi(adesso);
        break;
    case Evento::Errore:
        if (fase_ != Fase::SenzaRete) sbaglia(adesso);
        break;
    }
}

Pressione Dialogo::tasto(bool a_distanza, uint32_t adesso) {
    switch (fase_) {
    case Fase::Riposo: {
        const bool sordo = !s_.microfoni;
        ascolta("tasto", adesso, a_distanza);
        return fase_ == Fase::Ascolto ? Pressione::Ascolta : sordo ? Pressione::SenzaMicrofoni : Pressione::Occupato;
    }
    case Fase::Ascolto: interrompi(adesso); return Pressione::Annullato;
    case Fase::Pensa:
    case Fase::Parla:
    case Fase::Pausa: interrompi(adesso); return Pressione::Fermato;
    case Fase::Muto: c_.suona(Suono::Errore, a_distanza); return Pressione::Muto;
    case Fase::SenzaRete: c_.suona(Suono::Errore, a_distanza); return Pressione::SenzaRete;
    case Fase::Ferma:
    case Fase::Errore: break;
    }
    return Pressione::Occupato;
}

void Dialogo::muto(bool attivo, uint32_t adesso) {
    if (attivo == muto_) return;
    muto_ = attivo;
    c_.microfoni(!attivo);
    if (attivo && fase_ == Fase::Ascolto) interrompi(adesso);
    else if (fase_ == Fase::Riposo || fase_ == Fase::Muto || fase_ == Fase::Pausa) riposa(adesso);
    // Si sente sempre: chi è nella stanza deve sapere che i microfoni sono cambiati, anche se il comando viene da lontano.
    c_.suona(attivo ? Suono::MicrofoniSpenti : Suono::MicrofoniAccesi, true);
}

void Dialogo::passo(const Situazione& s, uint32_t adesso) {
    s_ = s;
    if (s.bloccato) {
        if (in_dialogo()) interrompi(adesso);
        else if (fase_ != Fase::Ferma) vai(Fase::Ferma, adesso);
        return;
    }
    if (!s.pronto && in_dialogo()) {
        // Una risposta già arrivata tutta si finisce di suonare; il resto del giro non vale più.
        if (fase_ == Fase::Parla && finita_) {
            riascolta_ = false;
        } else {
            sbaglia(adesso);
            return riposa(adesso);
        }
    }
    switch (fase_) {
    case Fase::Ferma:
    case Fase::SenzaRete:
    case Fase::Muto:
    case Fase::Riposo: {
        const Fase prima = fase_;
        const uint32_t da = da_;
        riposa(adesso);
        if (fase_ == prima) da_ = da;
        break;
    }
    case Fase::Ascolto:
        if (!s.microfoni) sbaglia(adesso);
        else if (passato(kAscolto, adesso)) {
            c_.fine_audio();
            evento(Evento::Pensa, adesso);
        }
        break;
    case Fase::Pensa:
        if (passato(kPensa, adesso)) sbaglia(adesso);
        break;
    case Fase::Parla:
        if (finita_) {
            if (s.risposta_finita) {
                if (riascolta_ && !muto_) vai(Fase::Pausa, adesso);
                else riposa(adesso);
            } else if (passato(kUltimi, adesso)) {
                interrompi(adesso);
            }
        } else if (!s.coda_vuota) {
            da_ = adesso; // si misura solo il tempo senza audio
        } else if (passato(kVuoto, adesso)) {
            sbaglia(adesso);
        }
        break;
    case Fase::Pausa:
        if (passato(s.musica_fuori ? kPausaFuori : kPausa, adesso)) riapri(adesso);
        break;
    case Fase::Errore:
        if (passato(kErrore, adesso)) riposa(adesso);
        break;
    }
}

} // namespace voce
