// Two microphones, filters and aligned sum: for the board that cannot remove the echo.
#pragma once

#include "esp_audio.h"
#include "input.h"

namespace voice {

class SimpleInput : public Input {
public:
    explicit SimpleInput(Audio& audio) : audio_(audio) {}
    bool open() override;
    void close() override {}
    bool read(InputBlock& b) override;
    InputMetrics metrics() override;
    void gain_db(float db) override { chain_.gain_db(db); }

protected:
    virtual bool samples(int32_t* stereo) { return audio_.read(stereo); }
    ~SimpleInput() = default;
    Audio& audio_;

private:
    Chain chain_;
    std::array<int32_t, 2 * kBlock> stereo_{};
    std::array<int16_t, kBlock> word_{}, send_{};
};

} // namespace voice
