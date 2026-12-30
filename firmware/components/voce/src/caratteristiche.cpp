#include "caratteristiche.h"

#include <algorithm>

#include "frontend_util.h"

namespace voce {

Caratteristiche::~Caratteristiche() { chiudi(); }

bool Caratteristiche::apri() {
  if (aperte_) return true;
  FrontendConfig c;
  FrontendFillConfigWithDefaults(&c);
  c.window.size_ms = 30;
  c.window.step_size_ms = 10;
  c.filterbank.num_channels = kBande;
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
  aperte_ = FrontendPopulateState(&c, &stato_, 16000) != 0;
  if (!aperte_) FrontendFreeStateContents(&stato_);
  return aperte_;
}

void Caratteristiche::chiudi() {
  if (aperte_) FrontendFreeStateContents(&stato_);
  aperte_ = false;
}

void Caratteristiche::azzera() {
  if (aperte_) FrontendReset(&stato_);
}

bool Caratteristiche::elabora(const int16_t* pcm, int8_t uscita[kBande]) {
  if (!aperte_) return false;
  bool nuova = false;
  for (size_t fatti = 0; fatti < kPasso;) {
    size_t letti = 0;
    const FrontendOutput r = FrontendProcessSamples(&stato_, pcm + fatti, kPasso - fatti, &letti);
    if (letti == 0) break;
    fatti += letti;
    if (r.size != kBande) continue;
    // Il modello è stato addestrato con valori / 25,6 su una scala 0-26: qui si va diretti a int8.
    for (size_t i = 0; i < kBande; ++i) {
      const int32_t v = (int32_t(r.values[i]) * 256 + 333) / 666 - 128;
      uscita[i] = static_cast<int8_t>(std::clamp<int32_t>(v, -128, 127));
    }
    nuova = true;
  }
  return nuova;
}

}  // namespace voce
