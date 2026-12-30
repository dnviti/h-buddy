// Passes a PCM file (16 bit, 16 kHz, mono) through the board code and writes what it computes.
// Usage: scores model.tflite threshold voice.tflite|- audio.pcm features.bin   → one line per model run
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "wake_word.h"

template <typename T>
static std::vector<T> read_file(const char* path) {
    FILE* f = std::fopen(path, "rb");
    if (f == nullptr) {
        std::perror(path);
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
    const auto model = read_file<uint8_t>(argv[1]);
    const bool with_voice = std::strcmp(argv[3], "-") != 0;
    const auto human = with_voice ? read_file<uint8_t>(argv[3]) : std::vector<uint8_t>{};
    const auto audio = read_file<int16_t>(argv[4]);

    alignas(16) static uint8_t block[160 * 1024];
    const voice::ModelData word{"p", "p", model.data(), static_cast<uint8_t>(std::atoi(argv[2])), 5};
    const voice::ModelData filter{"v", "v", human.data(), 128, 5};
    voice::WakeWord p;
    if (!p.open(word, with_voice ? &filter : nullptr, block, sizeof block)) {
        std::fprintf(stderr, "model not opened\n");
        return 1;
    }
    std::fprintf(stderr, "memory %zu\n", p.memory_used());

    // The features separately, to compare them number by number.
    voice::Features c;
    if (!c.open()) return 1;
    FILE* f = std::fopen(argv[5], "wb");
    int8_t row[voice::kBands];
    for (size_t i = 0; i + voice::kStep <= audio.size(); i += voice::kStep) {
        if (c.process(&audio[i], row)) std::fwrite(row, 1, sizeof row, f);
        const voice::Score r = p.process(&audio[i]);
        if (r.computed) std::printf("%zu %u %u %d\n", i / voice::kStep, r.word, r.voice, r.triggered);
    }
    std::fclose(f);
    return 0;
}
