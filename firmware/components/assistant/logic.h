// Pure calculations of the link: tested on the PC, see test/.
#pragma once

#include <cstddef>
#include <cstdint>

// Space promised to Home Assistant: `bytes` is added up on the other side, so only the difference is sent.
class Credit {
public:
    void reset() { promised_ = 0; }
    void arrived(size_t bytes) { promised_ -= bytes < promised_ ? bytes : promised_; }
    // How many bytes to promise now: no small promises, except the first.
    size_t to_send(size_t free_space) {
        constexpr size_t STEP = 2560;
        if (free_space <= promised_) return 0;
        const size_t fresh = (free_space - promised_) & ~size_t{1};
        if (fresh < STEP && promised_ > 0) return 0;
        promised_ += fresh;
        return fresh;
    }

private:
    size_t promised_ = 0; // promised and not yet arrived
};

// Wait before trying again: 2, 4, 8 … 120 s, half of it random so that not everyone comes back together.
constexpr uint32_t reconnect_wait_ms(int failures, uint32_t random) {
    const int e = failures < 1 ? 1 : failures > 7 ? 7 : failures;
    const uint32_t base = (1u << e) * 1000 < 120000 ? (1u << e) * 1000 : 120000;
    return base / 2 + random % (base / 2 + 1);
}

struct Address {
    char host[80];
    int port;
};
// "https://name[:port]"; false if it is not like that.
bool parse_address(const char* text, Address& output);

// Close codes agreed with Home Assistant.
enum class CloseCode : int { Denied = 4001, Invalid = 4002, Code = 4003, Timeout = 4008, Replaced = 4009, TooMany = 4029 };
