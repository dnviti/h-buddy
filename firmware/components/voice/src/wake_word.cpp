#include "wake_word.h"

#include <algorithm>
#include <cstring>

#include "tensorflow/lite/micro/schema/schema_generated.h"

namespace voice {
namespace {

constexpr uint8_t kWarmupRows = 100;  // as in the use intended by the authors: about 1 s
constexpr int kVariables = 20;

bool register_ops(Model::Ops& o) {
  return o.AddCallOnce() == kTfLiteOk && o.AddVarHandle() == kTfLiteOk && o.AddReshape() == kTfLiteOk &&
         o.AddReadVariable() == kTfLiteOk && o.AddStridedSlice() == kTfLiteOk && o.AddConcatenation() == kTfLiteOk &&
         o.AddAssignVariable() == kTfLiteOk && o.AddConv2D() == kTfLiteOk && o.AddMul() == kTfLiteOk &&
         o.AddAdd() == kTfLiteOk && o.AddMean() == kTfLiteOk && o.AddFullyConnected() == kTfLiteOk &&
         o.AddLogistic() == kTfLiteOk && o.AddQuantize() == kTfLiteOk && o.AddDepthwiseConv2D() == kTfLiteOk &&
         o.AddAveragePool2D() == kTfLiteOk && o.AddMaxPool2D() == kTfLiteOk && o.AddPad() == kTfLiteOk &&
         o.AddPack() == kTfLiteOk && o.AddSplitV() == kTfLiteOk;
}

}  // namespace

bool Model::open(const ModelData& data, const Ops& ops, tflite::MicroAllocator* memory) {
  close();
  const tflite::Model* m = tflite::GetModel(data.data);
  if (m->version() != TFLITE_SCHEMA_VERSION) return false;
  auto* variables = tflite::MicroResourceVariables::Create(memory, kVariables);
  if (variables == nullptr) return false;
  interpreter_.emplace(m, ops, memory, variables);
  if (interpreter_->AllocateTensors() != kTfLiteOk) {
    close();
    return false;
  }
  const TfLiteTensor* e = interpreter_->input(0);
  const TfLiteTensor* u = interpreter_->output(0);
  if (e->type != kTfLiteInt8 || e->dims->size != 3 || e->dims->data[2] != int(kBands) || e->dims->data[1] < 1 ||
      e->dims->data[1] > int(kMaxStep) ||
      u->type != kTfLiteUInt8 || u->bytes != 1) {
    close();
    return false;
  }
  stride_ = static_cast<uint8_t>(e->dims->data[1]);
  length_ = std::clamp<uint8_t>(data.window, 1, kMaxWindow);
  fault_ = false;
  reset();
  return true;
}

void Model::close() { interpreter_.reset(); }

void Model::reset() {
  window_.fill(0);
  position_ = 0;
  rows_ = 0;
}

uint32_t Model::sum() const {
  uint32_t s = 0;
  for (size_t i = 0; i < length_; ++i) s += window_[i];
  return s;
}

bool Model::process(const int8_t row[kBands]) {
  if (!interpreter_) return false;
  // The rows are collected outside the model: its input lives in the shared working
  // memory, which the other model overwrites.
  std::memcpy(&input_[rows_ * kBands], row, kBands);
  if (++rows_ < stride_) return false;
  rows_ = 0;
  std::memcpy(interpreter_->input(0)->data.int8, input_.data(), size_t(stride_) * kBands);
  if (interpreter_->Invoke() != kTfLiteOk) {
    fault_ = true;
    return false;
  }
  position_ = static_cast<uint8_t>((position_ + 1) % length_);
  window_[position_] = interpreter_->output(0)->data.uint8[0];
  return true;
}

bool WakeWord::open(const ModelData& word, const ModelData* voice, uint8_t* block, size_t size) {
  close();
  if (!ready_) ready_ = register_ops(ops_);
  if (!ready_ || !features_.open()) return false;
  // A single allocator for the two models: they share the part of memory used only during the computation.
  auto* memory = tflite::MicroAllocator::Create(block, size);
  if (memory == nullptr) return false;
  with_voice_ = voice != nullptr;
  open_ = word_.open(word, ops_, memory) && (!with_voice_ || voice_.open(*voice, ops_, memory));
  if (!open_) {
    close();
    return false;
  }
  used_ = memory->used_bytes();
  threshold_ = word.threshold;
  voice_threshold_ = with_voice_ ? voice->threshold : 0;
  reset();
  return true;
}

void WakeWord::close() {
  word_.close();
  voice_.close();
  open_ = false;
}

void WakeWord::reset() {
  features_.reset();
  word_.reset();
  voice_.reset();
  waiting_ = kWarmupRows;
}

Score WakeWord::process(const int16_t pcm[kStep]) {
  Score p;
  int8_t row[kBands];
  if (!open_ || !features_.process(pcm, row)) return p;
  p.computed = word_.process(row);
  if (with_voice_) voice_.process(row);
  if (word_.fault() || voice_.fault()) {
    close();
    return p;
  }
  p.word = word_.mean();
  p.voice = with_voice_ ? voice_.mean() : 255;
  if (waiting_ > 0) {
    if (word_.latest() < threshold_) --waiting_;
  } else if (p.computed) {
    p.triggered = word_.above(threshold_) && (!with_voice_ || voice_.above(voice_threshold_));
  }
  return p;
}

uint8_t threshold_from_sensitivity(uint8_t recommended, uint8_t sensitivity) {
  const int s = std::min<int>(sensitivity, 100);
  // 0 = 254 (almost never), 50 = recommended, 100 = half of the recommended one.
  if (s <= 50) return static_cast<uint8_t>(254 - (254 - recommended) * s / 50);
  return static_cast<uint8_t>(recommended - recommended * (s - 50) / 100);
}

}  // namespace voice
