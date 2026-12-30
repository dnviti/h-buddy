#include <cstring>

#include "comune.h"
#include "modelli.h"

extern const uint8_t kOkayNabu[] asm("_binary_okay_nabu_tflite_start");
extern const uint8_t kHeyJarvis[] asm("_binary_hey_jarvis_tflite_start");
extern const uint8_t kVoceUmana[] asm("_binary_voce_umana_tflite_start");

namespace voce {
namespace {

// Soglie e finestre dei file .json pubblicati con i modelli (modelli/PROVENIENZA.md).
constexpr uint8_t soglia(double probabilita) { return static_cast<uint8_t>(probabilita * 255 + 0.5); }
const DatiModello kModelli[] = {
    {"okay_nabu", "Okay Nabu", kOkayNabu, soglia(0.85), 5},
    {"hey_jarvis", "Hey Jarvis", kHeyJarvis, soglia(0.97), 5},
};
const DatiModello kVoce = {"voce", "Voce umana", kVoceUmana, soglia(0.5), 5};

} // namespace

std::span<const DatiModello> modelli() { return kModelli; }

const DatiModello& modello(const char* id) {
    for (const DatiModello& m : kModelli)
        if (std::strcmp(m.id, id) == 0) return m;
    return kModelli[0];
}

const DatiModello& modello_voce() { return kVoce; }

} // namespace voce

const ModelloParola* voce_modelli(size_t* quanti) {
    static const ModelloParola elenco[] = {
        {voce::kModelli[0].id, voce::kModelli[0].nome},
        {voce::kModelli[1].id, voce::kModelli[1].nome},
    };
    static_assert(std::size(elenco) == std::size(voce::kModelli));
    *quanti = std::size(elenco);
    return elenco;
}
