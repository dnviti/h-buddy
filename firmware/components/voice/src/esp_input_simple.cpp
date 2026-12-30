#include "esp_input_simple.h"

namespace voice {

bool SimpleInput::open() {
    chain_.reset();
    return true;
}

bool SimpleInput::read(InputBlock& b) {
    if (!samples(stereo_.data())) return false;
    chain_.process(stereo_.data(), word_.data(), send_.data());
    b.channels = 1;
    b.word[0] = word_.data();
    b.send[0] = b.send[1] = send_.data();
    return true;
}

InputMetrics SimpleInput::metrics() {
    const ChainMetrics& c = chain_.metrics();
    InputMetrics m;
    m.mic_count = 2;
    for (size_t i = 0; i < 2; ++i) {
        m.alive[i] = c.alive[i];
        m.used[i] = true;
        m.level_db[i] = c.level_db[i];
    }
    m.degrees = c.degrees;
    m.direction = c.direction;
    m.lost = audio_.lost() * kBlock;
    return m;
}

} // namespace voice
