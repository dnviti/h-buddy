// Button timings, without depending on the board: see test/test_button.cpp.
//   less than 3 s   short
//   3 to 6 s        mute on/off, on release
//   6 to 10 s       warning: releasing does nothing
//   10 s            factory reset, without waiting for the release
#pragma once

#include <cstdint>

class ButtonLogic {
public:
    enum class Action : uint8_t { None, Short, Mute, FactoryReset };
    static constexpr int64_t MS = 1000;
    static constexpr int64_t DEBOUNCE = 40 * MS, MUTE = 3000 * MS, WARNING = 6000 * MS, FACTORY_RESET = 10000 * MS;

    // wire = real button, touch = pad: the pad cannot change mute or do a factory reset, a resting hand would be enough.
    Action step(int64_t now, bool wire, bool touch, bool reset_allowed) {
        const bool down = wire || touch;
        if (down != raw_) {
            raw_ = down;
            change_ = now;
        }
        // A button already pressed at power-on is a shorted wire or a resting hand: wait until it is released.
        if (!pressed_ && !raw_) seen_free_ = true;
        if (raw_ != pressed_ && now - change_ >= DEBOUNCE) {
            pressed_ = raw_;
            if (pressed_) {
                since_ = change_;
                real_ = wire;
                done_ = !seen_free_;
                return Action::None;
            }
            return done_ ? Action::None : released(change_ - since_, reset_allowed);
        }
        held_ = pressed_ && !done_ ? now - since_ : 0;
        if (real_ && reset_allowed && held_ >= FACTORY_RESET) {
            done_ = true;
            held_ = 0;
            return Action::FactoryReset;
        }
        return Action::None;
    }
    // What to show while it is pressed.
    bool mute_ready(bool reset_allowed) const { return real_ && held_ >= MUTE && !warning_s(reset_allowed); }
    int warning_s(bool reset_allowed) const { // seconds left before the factory reset, 0 = no warning
        return real_ && reset_allowed && held_ >= WARNING ? static_cast<int>((FACTORY_RESET - held_) / (1000 * MS)) + 1 : 0;
    }

private:
    Action released(int64_t duration, bool reset_allowed) {
        held_ = 0;
        if (duration < MUTE) return Action::Short;
        // From the warning on, whoever releases is giving up the factory reset: they must not find the microphones changed.
        if (!real_ || (reset_allowed && duration >= WARNING)) return Action::None;
        return Action::Mute;
    }
    bool raw_ = false, pressed_ = false, seen_free_ = false, real_ = false, done_ = false;
    int64_t change_ = 0, since_ = 0, held_ = 0;
};
