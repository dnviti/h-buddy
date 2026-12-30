// Test mode (CONFIG_VOICE_TEST): audio injected in place of the microphones, and measurements in the log.
// In normal firmware all of this disappears.
#pragma once

#include <cstdint>

#include "sdkconfig.h"

#if CONFIG_VOICE_TEST && !CONFIG_VOICE_AFE
#include "esp_input_simple.h"
#endif

namespace voice {

#if CONFIG_VOICE_TEST
constexpr bool kTest = true;
void test_measure_model(); // scores and timings on the clip contained in the firmware
void test_triggered();       // the wake word has been recognised
void test_timings(uint32_t word_us, uint32_t lost);
void test_speakers(uint32_t us);
#if CONFIG_VOICE_AFE
void test_alignment(const int16_t* interleaved); // real delay between reference and microphone 1, in the log
void test_comparison_start(); // receives 4-channel recordings and passes them through the chosen front-end (esp_comparison.cpp)
#else
class TestInput final : public SimpleInput {
public:
    using SimpleInput::SimpleInput;

protected:
    bool samples(int32_t* stereo) override; // one block every 10 ms, as from the microphones
};
#endif
#else
constexpr bool kTest = false;
inline void test_measure_model() {}
inline void test_triggered() {}
inline void test_timings(uint32_t, uint32_t) {}
inline void test_speakers(uint32_t) {}
inline void test_alignment(const int16_t*) {}
#endif

} // namespace voice
