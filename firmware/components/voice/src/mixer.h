// The speaker output: always 48 kHz stereo. Voice, sounds and music with separate gains, then a single limit.
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "chain.h"
#include "music.h"
#include "resample.h"
#include "player.h"

namespace voice {

// Volume 0-100 as gain: each point is worth 0.45 dB, so all steps sound equal. 0 = mute.
float gain_from_volume(uint8_t percent);

class Mixer {
public:
    // From any task.
    void volume(uint8_t master, uint8_t music);
    // True: the music does not go to the speakers, the external output takes it with pull_music().
    void music_external(bool yes) { outside_ = yes; }
    bool music_external() const { return outside_; }
    // The two speakers play the same thing: so a single reference describes all the echo.
    void mono(bool yes) { mono_ = yes; }
    // `always`: audible even at volume zero (listening started remotely: whoever is in the room must know).
    void play(Sound s, bool always) {
        voice_.play(s);
        mode_ = always ? Mode::AtLeast : Mode::Normal;
    }
    // For the bench: fixed, low volume, whatever the chosen one.
    void play_fixed(Sound s) {
        voice_.play(s);
        mode_ = Mode::Fixed;
    }
    Player& voice() { return voice_; }
    Music& music() { return music_; }

    // kOutputBlock pairs. `reference`: kBlock mono samples at 16 kHz of what the speakers play, to
    // remove the echo from the microphones; null if not needed. False if it is all silence and there is nothing to do.
    bool generate(int16_t* stereo, int16_t* reference);
    // Music with volume and ducking, for the external output; kOutputBlock pairs.
    bool pull_music(int16_t* stereo);

private:
    float wanted_volume();

    using Block = std::array<float, kOutputBlock>;

    Player voice_;
    Music music_;
    std::atomic<float> volume_{0.0f};
    std::atomic<bool> outside_{false}, mono_{false};
    enum class Mode : uint8_t { Normal, AtLeast, Fixed };
    std::atomic<Mode> mode_{Mode::Normal};
    // Only for generate().
    std::array<Upsample, 2> up_;
    Downsample down_;
    std::array<HighPass, 2> filters_{HighPass(120.0f, 48000.0f), HighPass(120.0f, 48000.0f)};
    float volume_now_ = 0, limit_ = 1;
    uint8_t filter_tail_ = 0;
};

} // namespace voice
