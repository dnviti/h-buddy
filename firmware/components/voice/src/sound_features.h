// Sound features for microWakeWord: 40 bands every 10 ms.
// Same C code and same numbers used in training the models.
#pragma once

#include <cstddef>
#include <cstdint>

#include "frontend.h"

namespace voice {

constexpr size_t kStep = 160;  // 10 ms at 16 kHz
constexpr size_t kBands = 40;

class Features {
 public:
  Features() = default;
  ~Features();
  Features(const Features&) = delete;
  Features& operator=(const Features&) = delete;

  bool open();  // reserves about 8 kB, only once
  void close();
  void reset();
  // kStep samples; true if `output` contains a new row.
  bool process(const int16_t* pcm, int8_t output[kBands]);

 private:
  FrontendState state_{};
  bool opened_ = false;
};

}  // namespace voice
