// From the microphone to the network: a buffer that absorbs the gaps of the Wi-Fi. Whoever is speaking never waits.
#include <algorithm>
#include <cstring>

#include "common.h"
#include "internal.h"
#include "system.h"

namespace {
constexpr size_t BUFFER = 5120; // samples: 320 ms of voice
SemaphoreHandle_t s_lock;       // held only for a copy
struct {
    int16_t* data;
    size_t head, filled;
    uint32_t turn;
    bool closed;
} s_output;
} // namespace

bool output_prepare() {
    s_lock = xSemaphoreCreateMutex();
    s_output.data = static_cast<int16_t*>(malloc(BUFFER * 2));
    s_output.closed = true;
    return s_output.data != nullptr;
}

void output_open(uint32_t turn) {
    Lock b(s_lock);
    s_output.head = s_output.filled = 0;
    s_output.turn = turn;
    s_output.closed = !s_output.data;
}

size_t output_take(uint32_t turn, int16_t* pcm, size_t max) {
    Lock b(s_lock);
    // Chunks of 40 ms; a smaller leftover leaves only at the end.
    if (s_output.turn != turn || (s_output.filled < max && !s_output.closed)) return 0;
    const size_t n = std::min(max, s_output.filled);
    const size_t first_part = std::min(n, BUFFER - s_output.head);
    memcpy(pcm, s_output.data + s_output.head, first_part * 2);
    memcpy(pcm + first_part, s_output.data, (n - first_part) * 2);
    s_output.head = (s_output.head + n) % BUFFER;
    s_output.filled -= n;
    return n;
}

bool output_finished(uint32_t turn) {
    Lock b(s_lock);
    return s_output.turn == turn && s_output.closed && !s_output.filled;
}

bool assistant_audio(const int16_t* pcm, size_t n) {
    Lock b(s_lock);
    if (s_output.closed || BUFFER - s_output.filled < n) return false;
    const size_t tail = (s_output.head + s_output.filled) % BUFFER;
    const size_t first_part = std::min(n, BUFFER - tail);
    memcpy(s_output.data + tail, pcm, first_part * 2);
    memcpy(s_output.data, pcm + first_part, (n - first_part) * 2);
    s_output.filled += n;
    return true;
}

void assistant_end_audio() {
    Lock b(s_lock);
    s_output.closed = true;
}
