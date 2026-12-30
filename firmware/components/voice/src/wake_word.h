// Wake word on the board: microWakeWord models run with TensorFlow Lite Micro.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>

#include "sound_features.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"

namespace voice {

struct ModelData {
  const char* id;
  const char* name;
  const uint8_t* data;
  uint8_t threshold;    // 0-255, recommended by whoever trained it
  uint8_t window;  // how many probabilities are averaged
};

constexpr size_t kMaxWindow = 10;
constexpr size_t kMaxStep = 4;  // rows per run: the public models use 1 or 3

// A running model: memory of past sounds inside the model, moving average and threshold.
class Model {
 public:
  using Ops = tflite::MicroMutableOpResolver<20>;

  bool open(const ModelData& data, const Ops& ops, tflite::MicroAllocator* memory);
  void close();
  void reset();
  // True if the model has been run (once every `stride` rows).
  bool process(const int8_t row[kBands]);
  bool fault() const { return fault_; }
  uint8_t latest() const { return window_[position_]; }
  uint32_t sum() const;
  uint8_t mean() const { return static_cast<uint8_t>(sum() / length_); }
  bool above(uint8_t threshold) const { return sum() > uint32_t(threshold) * length_; }

 private:
  std::optional<tflite::MicroInterpreter> interpreter_;
  std::array<uint8_t, kMaxWindow> window_{};
  std::array<int8_t, kMaxStep * kBands> input_{};
  uint8_t length_ = 1;
  uint8_t position_ = 0;
  uint8_t stride_ = 1;
  uint8_t rows_ = 0;
  bool fault_ = false;
};

struct Score {
  bool computed = false;  // the wake word model was run in this step
  uint8_t word = 0;      // average of the window, 0-255
  uint8_t voice = 255;      // probability that there is a voice
  bool triggered = false;
};

class WakeWord {
 public:
  // `arena` belongs to the caller: it can be reused for something else after `close()`.
  // null `voice` = without voice filter.
  bool open(const ModelData& word, const ModelData* voice, uint8_t* block, size_t size);
  void close();
  void release() { features_.close(); }  // after close(): also returns the 8 kB of the features
  bool is_open() const { return open_; }
  void threshold(uint8_t value) { threshold_ = value; }
  // Forgets past sounds and stays quiet for about a second: avoids triggering twice.
  void reset();
  Score process(const int16_t pcm[kStep]);
  size_t memory_used() const { return used_; }

 private:
  Model::Ops ops_;
  Features features_;
  Model word_;
  Model voice_;
  size_t used_ = 0;
  uint8_t threshold_ = 255;
  uint8_t voice_threshold_ = 0;
  uint8_t waiting_ = 0;
  bool with_voice_ = false;
  bool open_ = false;
  bool ready_ = false;
};

// Web page sensitivity 0-100 to threshold: 50 = the one recommended by the model.
uint8_t threshold_from_sensitivity(uint8_t recommended, uint8_t sensitivity);

}  // namespace voice
