// Tempi del tasto, senza dipendere dalla scheda: vedi test/prova_tasto.cpp.
//   meno di 3 s   breve
//   da 3 a 6 s    muto sì/no, al rilascio
//   da 6 a 10 s   avviso: lasciando non succede niente
//   10 s          ripristino di fabbrica, senza aspettare il rilascio
#pragma once

#include <cstdint>

class TastoLogica {
public:
    enum class Azione : uint8_t { Niente, Breve, Muto, Ripristino };
    static constexpr int64_t MS = 1000;
    static constexpr int64_t RIMBALZO = 40 * MS, MUTO = 3000 * MS, AVVISO = 6000 * MS, RIPRISTINO = 10000 * MS;

    // filo = tasto vero, tocco = piastra: la piastra non può toccare il muto né ripristinare, basterebbe una mano appoggiata.
    Azione passo(int64_t adesso, bool filo, bool tocco, bool ripristino_permesso) {
        const bool ora = filo || tocco;
        if (ora != grezzo_) {
            grezzo_ = ora;
            cambio_ = adesso;
        }
        // Un tasto già premuto all'accensione è un filo in corto o una mano appoggiata: si aspetta che si liberi.
        if (!premuto_ && !grezzo_) visto_libero_ = true;
        if (grezzo_ != premuto_ && adesso - cambio_ >= RIMBALZO) {
            premuto_ = grezzo_;
            if (premuto_) {
                da_ = cambio_;
                vero_ = filo;
                fatto_ = !visto_libero_;
                return Azione::Niente;
            }
            return fatto_ ? Azione::Niente : rilasciato(cambio_ - da_, ripristino_permesso);
        }
        tenuto_ = premuto_ && !fatto_ ? adesso - da_ : 0;
        if (vero_ && ripristino_permesso && tenuto_ >= RIPRISTINO) {
            fatto_ = true;
            tenuto_ = 0;
            return Azione::Ripristino;
        }
        return Azione::Niente;
    }
    // Che cosa mostrare mentre è premuto.
    bool muto_pronto(bool ripristino_permesso) const { return vero_ && tenuto_ >= MUTO && !avviso_s(ripristino_permesso); }
    int avviso_s(bool ripristino_permesso) const { // secondi che mancano al ripristino, 0 = nessun avviso
        return vero_ && ripristino_permesso && tenuto_ >= AVVISO ? static_cast<int>((RIPRISTINO - tenuto_) / (1000 * MS)) + 1 : 0;
    }

private:
    Azione rilasciato(int64_t durata, bool ripristino_permesso) {
        tenuto_ = 0;
        if (durata < MUTO) return Azione::Breve;
        // Dall'avviso in poi chi lascia sta rinunciando al ripristino: non deve ritrovarsi i microfoni cambiati.
        if (!vero_ || (ripristino_permesso && durata >= AVVISO)) return Azione::Niente;
        return Azione::Muto;
    }
    bool grezzo_ = false, premuto_ = false, visto_libero_ = false, vero_ = false, fatto_ = false;
    int64_t cambio_ = 0, da_ = 0, tenuto_ = 0;
};
