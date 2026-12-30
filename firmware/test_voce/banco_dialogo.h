// Il dialogo con comandi finti e un orologio a mano, per le prove.
#pragma once

#include <random>
#include <string>
#include <vector>
#include "dialogo.h"
#include "prova.h"

using namespace voce;

struct Finto final : Comandi {
    std::vector<std::string> fatti;
    bool riesce = true;
    bool ascoltano = true; // i microfoni
    bool giro = false;    // un giro aperto verso l'assistente
    bool coda = false;    // la coda della risposta è aperta
    bool inizia(const char* o) override {
        fatti.push_back(std::string("inizia:") + o);
        giro = riesce;
        VERO(ascoltano, "ascolto a microfoni spenti");
        return riesce;
    }
    void fine_audio() override { fatti.push_back("fine_audio"); }
    void annulla() override {
        fatti.push_back("annulla");
        giro = false;
    }
    void prepara_risposta() override {
        fatti.push_back("prepara");
        coda = true;
    }
    void fine_risposta() override {
        fatti.push_back("fine_risposta");
        giro = coda = false; // l'assistente ha finito, le casse svuotano da sole
    }
    void ferma_risposta() override {
        fatti.push_back("ferma");
        coda = false;
    }
    void microfoni(bool accesi) override {
        fatti.push_back(accesi ? "accendi" : "spegni");
        ascoltano = accesi;
    }
    void suona(Suono s, bool sempre) override { fatti.push_back("suono" + std::to_string(int(s)) + (sempre ? "!" : "")); }
    bool fatto(const std::string& x) const {
        for (const auto& f : fatti)
            if (f == x) return true;
        return false;
    }
};

struct Banco {
    Finto c;
    Dialogo d{c};
    Situazione s;
    uint32_t t = 0xffff0000u; // l'orologio fa il giro durante le prove
    Banco() {
        s.pronto = s.microfoni = true;
        d.passo(s, t);
    }
    void avanti(uint32_t ms) {
        for (uint32_t i = 0; i < ms; i += 10) d.passo(s, t += 10);
    }
    void e(Evento x) { d.evento(x, t); }
    Pressione premi(bool a_distanza = false) { return d.tasto(a_distanza, t); }
    // Porta il dialogo in una fase con eventi veri.
    void porta(Fase f) {
        switch (f) {
        case Fase::Ferma: s.bloccato = true; break;
        case Fase::SenzaRete: s.pronto = false; break;
        case Fase::Muto: d.muto(true, t); break;
        case Fase::Riposo: break;
        case Fase::Ascolto: e(Evento::Parola); break;
        case Fase::Pensa: porta(Fase::Ascolto); e(Evento::Pensa); break;
        case Fase::Parla: porta(Fase::Pensa); e(Evento::RispostaInizio); s.coda_vuota = s.risposta_finita = false; break;
        case Fase::Pausa: porta(Fase::Parla); e(Evento::RispostaFineRiascolta); s.coda_vuota = s.risposta_finita = true; break;
        case Fase::Errore: e(Evento::Errore); break;
        }
        d.passo(s, t += 10);
        VERO(d.fase() == f, "voluta %s, ottenuta %s", fase_nome(f), fase_nome(d.fase()));
        c.fatti.clear();
    }
};

constexpr Fase kFasi[] = {Fase::Ferma, Fase::SenzaRete, Fase::Muto, Fase::Riposo, Fase::Ascolto, Fase::Pensa, Fase::Parla, Fase::Pausa, Fase::Errore};
