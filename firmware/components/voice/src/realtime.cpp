#include "realtime.h"

#include <algorithm>

namespace voice {

Pace Realtime::update(const Window& f) {
    Pace current = Pace::Ok;
    if (f.lost > 0 || f.gaps > 0 || f.spare < 0.1f) current = Pace::Overrun;
    else if (std::max(f.core[0], f.core[1]) >= kLimit || f.spare < 0.4f) current = Pace::AtLimit;
    worse_ = current > pace_ ? uint8_t(worse_ + 1) : 0;
    better_ = current < pace_ ? uint8_t(better_ + 1) : 0;
    if (worse_ >= 2 || better_ >= 6) {
        pace_ = current;
        worse_ = better_ = 0;
    }
    return pace_;
}

} // namespace voice
