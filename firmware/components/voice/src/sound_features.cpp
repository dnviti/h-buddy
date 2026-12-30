#include "sound_features.h"

#include <algorithm>

#include "frontend_util.h"

namespace voice {

Features::~Features() { close(); }

bool Features::open() {
  if (opened_) return true;
  FrontendConfig c;
  FrontendFillConfigWithDefaults(&c);
  c.window.size_ms = 30;
  c.window.step_size_ms = 10;
  c.filterbank.num_channels = kBands;
  c.filterbank.lower_band_limit = 125.0f;
  c.filterbank.upper_band_limit = 7500.0f;
  c.noise_reduction.smoothing_bits = 10;
  c.noise_reduction.even_smoothing = 0.025f;
  c.noise_reduction.odd_smoothing = 0.06f;
  c.noise_reduction.min_signal_remaining = 0.05f;
  c.pcan_gain_control.enable_pcan = 1;
  c.pcan_gain_control.strength = 0.95f;
  c.pcan_gain_control.offset = 80.0f;
  c.pcan_gain_control.gain_bits = 21;
  c.log_scale.enable_log = 1;
  c.log_scale.scale_shift = 6;
  opened_ = FrontendPopulateState(&c, &state_, 16000) != 0;
  if (!opened_) FrontendFreeStateContents(&state_);
  return opened_;
}

void Features::close() {
  if (opened_) FrontendFreeStateContents(&state_);
  opened_ = false;
}

void Features::reset() {
  if (opened_) FrontendReset(&state_);
}

bool Features::process(const int16_t* pcm, int8_t output[kBands]) {
  if (!opened_) return false;
  bool fresh = false;
  for (size_t done = 0; done < kStep;) {
    size_t read_count = 0;
    const FrontendOutput r = FrontendProcessSamples(&state_, pcm + done, kStep - done, &read_count);
    if (read_count == 0) break;
    done += read_count;
    if (r.size != kBands) continue;
    // The model was trained with values / 25.6 on a 0-26 scale: here it goes straight to int8.
    for (size_t i = 0; i < kBands; ++i) {
      const int32_t v = (int32_t(r.values[i]) * 256 + 333) / 666 - 128;
      output[i] = static_cast<int8_t>(std::clamp<int32_t>(v, -128, 127));
    }
    fresh = true;
  }
  return fresh;
}

}  // namespace voice
