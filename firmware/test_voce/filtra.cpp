// Fa passare un file stereo a 32 bit dalla catena d'ingresso: filtra stereo.s32 parola.pcm invio.pcm [guadagno_db]
#include <cstdio>
#include <cstdlib>
#include <memory>

#include "catena.h"

int main(int argc, char** argv) {
    if (argc < 4) return 2;
    FILE* in = std::fopen(argv[1], "rb");
    FILE* parola = std::fopen(argv[2], "wb");
    FILE* invio = std::fopen(argv[3], "wb");
    if (in == nullptr || parola == nullptr || invio == nullptr) return 2;
    auto catena = std::make_unique<voce::Catena>();
    catena->azzera();
    catena->guadagno_db(argc > 4 ? std::strtof(argv[4], nullptr) : 24.0f);
    int32_t stereo[2 * voce::kBlocco];
    int16_t a[voce::kBlocco], b[voce::kBlocco];
    while (std::fread(stereo, sizeof stereo, 1, in) == 1) {
        catena->elabora(stereo, a, b);
        std::fwrite(a, sizeof a, 1, parola);
        std::fwrite(b, sizeof b, 1, invio);
        const auto& m = catena->misure();
        std::printf("%d %d %.1f %.1f %.1f %d\n", m.vivi[0], m.vivi[1], double(m.livello_db[0]), double(m.livello_db[1]),
                    double(m.gradi), m.direzione);
    }
    std::fclose(in);
    std::fclose(parola);
    std::fclose(invio);
}
