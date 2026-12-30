// Fa passare un file PCM (16 bit, 16 kHz, mono) dal codice della scheda e scrive ciò che calcola.
// Uso: punteggi modello.tflite soglia voce.tflite|- audio.pcm caratteristiche.bin   → una riga per esecuzione del modello
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "parola.h"

template <typename T>
static std::vector<T> leggi(const char* percorso) {
    FILE* f = std::fopen(percorso, "rb");
    if (f == nullptr) {
        std::perror(percorso);
        std::exit(2);
    }
    std::fseek(f, 0, SEEK_END);
    std::vector<T> v(static_cast<size_t>(std::ftell(f)) / sizeof(T));
    std::rewind(f);
    if (std::fread(v.data(), sizeof(T), v.size(), f) != v.size()) std::exit(2);
    std::fclose(f);
    return v;
}

int main(int argc, char** argv) {
    if (argc != 6) return 2;
    const auto modello = leggi<uint8_t>(argv[1]);
    const bool con_voce = std::strcmp(argv[3], "-") != 0;
    const auto umana = con_voce ? leggi<uint8_t>(argv[3]) : std::vector<uint8_t>{};
    const auto audio = leggi<int16_t>(argv[4]);

    alignas(16) static uint8_t blocco[160 * 1024];
    const voce::DatiModello parola{"p", "p", modello.data(), static_cast<uint8_t>(std::atoi(argv[2])), 5};
    const voce::DatiModello filtro{"v", "v", umana.data(), 128, 5};
    voce::Parola p;
    if (!p.apri(parola, con_voce ? &filtro : nullptr, blocco, sizeof blocco)) {
        std::fprintf(stderr, "modello non aperto\n");
        return 1;
    }
    std::fprintf(stderr, "memoria %zu\n", p.memoria_usata());

    // Le caratteristiche a parte, per confrontarle numero per numero.
    voce::Caratteristiche c;
    if (!c.apri()) return 1;
    FILE* f = std::fopen(argv[5], "wb");
    int8_t riga[voce::kBande];
    for (size_t i = 0; i + voce::kPasso <= audio.size(); i += voce::kPasso) {
        if (c.elabora(&audio[i], riga)) std::fwrite(riga, 1, sizeof riga, f);
        const voce::Punteggio r = p.elabora(&audio[i]);
        if (r.calcolato) std::printf("%zu %u %u %d\n", i / voce::kPasso, r.parola, r.voce, r.scatta);
    }
    std::fclose(f);
    return 0;
}
