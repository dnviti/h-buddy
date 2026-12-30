// Calcoli puri del collegamento: si provano sul PC, vedi test/.
#pragma once

#include <cstddef>
#include <cstdint>

// Spazio promesso a Home Assistant: `byte` si somma dall'altra parte, quindi si manda solo la differenza.
class Credito {
public:
    void azzera() { promessi_ = 0; }
    void arrivati(size_t byte) { promessi_ -= byte < promessi_ ? byte : promessi_; }
    // Quanti byte promettere adesso: niente promesse piccole, salvo la prima.
    size_t da_mandare(size_t spazio_libero) {
        constexpr size_t PASSO = 2560;
        if (spazio_libero <= promessi_) return 0;
        const size_t nuovi = (spazio_libero - promessi_) & ~size_t{1};
        if (nuovi < PASSO && promessi_ > 0) return 0;
        promessi_ += nuovi;
        return nuovi;
    }

private:
    size_t promessi_ = 0; // promessi e non ancora arrivati
};

// Attesa prima di riprovare: 2, 4, 8 … 120 s, di cui metà a caso per non tornare tutti insieme.
constexpr uint32_t attesa_riconnessione_ms(int falliti, uint32_t caso) {
    const int e = falliti < 1 ? 1 : falliti > 7 ? 7 : falliti;
    const uint32_t base = (1u << e) * 1000 < 120000 ? (1u << e) * 1000 : 120000;
    return base / 2 + caso % (base / 2 + 1);
}

struct Indirizzo {
    char host[80];
    int porta;
};
// "https://nome[:porta]"; falso se non è così.
bool leggi_indirizzo(const char* testo, Indirizzo& uscita);

// Codici di chiusura concordati con Home Assistant.
enum class Chiusura : int { Negato = 4001, NonValido = 4002, Codice = 4003, Tempo = 4008, Sostituito = 4009, Troppi = 4029 };
