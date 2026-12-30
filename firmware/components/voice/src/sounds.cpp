#include "sounds.h"

#include <algorithm>
#include <cmath>
#include <iterator>

namespace voice {
namespace {

constexpr Note kListening[] = {{660, 60, 3}, {880, 80, 3}};
constexpr Note kDone[] = {{880, 50, 3}, {660, 70, 3}};
constexpr Note kError[] = {{330, 140, 3}, {0, 40, 3}, {247, 220, 3}};
constexpr Note kMicsOff[] = {{523, 90, 3}, {392, 90, 3}, {262, 180, 3}};
constexpr Note kMicsOn[] = {{262, 90, 3}, {392, 90, 3}, {523, 180, 3}};
constexpr Note kTest[] = {{523, 250, 1}, {0, 80, 3}, {659, 250, 2}, {0, 80, 3}, {523, 120, 3}, {659, 120, 3}, {784, 300, 3}};
constexpr Note kToneLeft[] = {{1000, 3000, 1}};
constexpr Note kToneRight[] = {{1000, 3000, 2}};
constexpr Note kToneBoth[] = {{1000, 3000, 3}};
constexpr Note kHiss[] = {{kNoise, 1500, 3}};
constexpr float kLevel = 0.35f;
constexpr uint32_t kFade = 128; // 8 ms fade in and fade out

} // namespace

void Chime::begin(Sound sound) {
    const auto fetch = [this](const auto& note) {
        note_ = std::begin(note);
        remaining_ = static_cast<uint8_t>(std::size(note));
    };
    split_ = sound == Sound::Test || sound == Sound::ToneLeft || sound == Sound::ToneRight;
    switch (sound) {
    case Sound::Listening: fetch(kListening); break;
    case Sound::Done: fetch(kDone); break;
    case Sound::Error: fetch(kError); break;
    case Sound::MicsOff: fetch(kMicsOff); break;
    case Sound::MicsOn: fetch(kMicsOn); break;
    case Sound::Test: fetch(kTest); break;
    case Sound::ToneLeft: fetch(kToneLeft); break;
    case Sound::ToneRight: fetch(kToneRight); break;
    case Sound::ToneBoth: fetch(kToneBoth); break;
    case Sound::Noise: fetch(kHiss); break;
    case Sound::None: note_ = nullptr; return;
    }
    next_note();
}

void Chime::next_note() {
    sample_ = 0;
    duration_ = note_->ms * 16u;
    const float w = 6.2831853f * float(note_->hz) / 16000.0f;
    rs_ = std::sin(w);
    rc_ = std::cos(w);
    sine_ = 0;
    cosine_ = 1;
}

void Chime::add(float* left, float* right, size_t n) {
    for (size_t i = 0; i < n && note_ != nullptr; ++i) {
        const float edge = float(std::min({sample_, duration_ - sample_, kFade})) / float(kFade);
        float wave = sine_;
        if (note_->hz == kNoise) {
            seed_ = seed_ * 1664525u + 1013904223u;
            wave = float(int32_t(seed_)) / 2147483648.0f;
        }
        const float y = kLevel * edge * wave;
        if (note_->where & 1) left[i] += y;
        if (note_->where & 2) right[i] += y;
        const float s = sine_ * rc_ + cosine_ * rs_;
        cosine_ = cosine_ * rc_ - sine_ * rs_;
        sine_ = s;
        if (++sample_ < duration_) continue;
        if (--remaining_ == 0) {
            note_ = nullptr;
        } else {
            ++note_;
            next_note();
        }
    }
}

} // namespace voice
