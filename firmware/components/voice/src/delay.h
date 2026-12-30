// Delay between the two microphones with a lightweight correlation, and aligned sum.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace voice {

constexpr float kMicDistance = 0.060f;  // m, components.json
constexpr float kSoundSpeed = 343.0f;      // m/s
constexpr float kRate = 16000.0f;
constexpr float kMaxDelay = kMicDistance / kSoundSpeed * kRate;  // 2.8 samples

class Delay {
public:
    static constexpr int kShifts = 4; // searched between -4 and +4 samples
    static constexpr size_t kMax = 160;

    void reset();
    // `listening` false: aligns with the last delay, without updating it.
    void process(const float* left, const float* right, float* sum, size_t n, bool listening);
    // Positive if the right one is late, that is if the voice comes from the left.
    float samples() const { return delay_; }
    bool valid() const { return valid_ > 0; }
    float coherence() const { return coherence_; }
    float degrees() const; // 0 in front, negative to the left

private:
    void estimate(const float* left, const float* right, size_t n);
    void update(const float* s, const float* d, size_t n, float es, float ed);

    static constexpr size_t kHistory = 8; // samples of the previous block
    using Row = std::array<float, kHistory + kMax>;
    Row row_l_{}, row_r_{};
    std::array<float, 2 * kShifts> white_l_{}, white_r_{};
    std::array<float, 2 * kShifts + 1> correlation_{};
    float energy_l_ = 0, energy_r_ = 0;
    float last_l_ = 0, last_r_ = 0;
    float delay_ = 0, applied_ = 0, coherence_ = 0;
    float recent_ = 0;
    uint8_t valid_ = 0;
};

} // namespace voice
