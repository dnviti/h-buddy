// Tells whether the board keeps up with the audio: it looks at what is really lost, not only at how much it works.
#pragma once

#include <array>
#include <cstdint>

namespace voice {

struct Window { // last seconds
    std::array<uint8_t, 2> core{}; // work of each core, %
    uint32_t lost = 0;            // microphone blocks that nobody read in time
    uint32_t gaps = 0;            // speaker blocks that arrived late
    float spare = 1;             // minimum free space in the front-end queue, 0-1
};

enum class Pace : uint8_t { Ok, AtLimit, Overrun };

class Realtime {
public:
    static constexpr uint8_t kLimit = 85; // %: above this there is no room left for the Wi-Fi and Bluetooth peaks

    // Once per 5 s window. It gets worse after two windows in a row, better after six: a single hiccup raises no alarm.
    Pace update(const Window& f);
    Pace pace() const { return pace_; }
    void reset() { *this = Realtime{}; }

private:
    Pace pace_ = Pace::Ok;
    uint8_t worse_ = 0, better_ = 0;
};

} // namespace voice
