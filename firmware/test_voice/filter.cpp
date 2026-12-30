// Passes a 32-bit stereo file through the input chain: filter stereo.s32 word.pcm send.pcm [gain_db]
#include <cstdio>
#include <cstdlib>
#include <memory>

#include "chain.h"

int main(int argc, char** argv) {
    if (argc < 4) return 2;
    FILE* in = std::fopen(argv[1], "rb");
    FILE* word = std::fopen(argv[2], "wb");
    FILE* send = std::fopen(argv[3], "wb");
    if (in == nullptr || word == nullptr || send == nullptr) return 2;
    auto chain = std::make_unique<voice::Chain>();
    chain->reset();
    chain->gain_db(argc > 4 ? std::strtof(argv[4], nullptr) : 24.0f);
    int32_t stereo[2 * voice::kBlock];
    int16_t a[voice::kBlock], b[voice::kBlock];
    while (std::fread(stereo, sizeof stereo, 1, in) == 1) {
        chain->process(stereo, a, b);
        std::fwrite(a, sizeof a, 1, word);
        std::fwrite(b, sizeof b, 1, send);
        const auto& m = chain->metrics();
        std::printf("%d %d %.1f %.1f %.1f %d\n", m.alive[0], m.alive[1], double(m.level_db[0]), double(m.level_db[1]),
                    double(m.degrees), m.direction);
    }
    std::fclose(in);
    std::fclose(word);
    std::fclose(send);
}
