#include "esp_input_afe.h"

#include <algorithm>
#include <cmath>

#include "axes.h"
#include "common.h"
#include "esp_log.h"
#include "esp_test.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice_afe";
constexpr UBaseType_t kPriority = 13; // reads the microphones: ahead of everything else in the audio
constexpr uint32_t kStack = 8192;
// Nothing is raised before the front-end: 10 cm from the speakers the microphones hear loud, and an echo that clips can no longer be removed.
constexpr float kWordGain = 8.0f; // 18 dB, like the simple chain

int16_t to_16_bit(float x) { return static_cast<int16_t>(std::lrintf(std::clamp(x, -32768.0f, 32767.0f))); }

} // namespace

bool AfeInput::choose(Processing e, uint8_t mics) {
    mics = std::clamp<uint8_t>(mics, 2, kMics);
    const bool changed = e != which_ || mics != count_;
    which_ = e;
    count_ = mics;
    return changed;
}

bool AfeInput::open() {
    const esp_err_t e = afe_.open(which_, count_);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "front-end not started: %s", esp_err_to_name(e));
        return false;
    }
    if (afe_.samples_per_step() > kMaxChunk) {
        afe_.close();
        return false;
    }
    slices_.reset();
    stop_ = false;
    const bool created = xTaskCreatePinnedToCore([](void* v) { static_cast<AfeInput*>(v)->feed(); }, "voice_afe", kStack, this, kPriority,
                                                &task_, CORE_AUDIO) == pdPASS;
    if (!created) {
        task_ = nullptr;
        afe_.close();
    }
    return created;
}

void AfeInput::close() {
    if (task_ != nullptr) {
        stop_ = true;
        while (eTaskGetState(task_) != eSuspended) vTaskDelay(1);
        vTaskDelete(task_);
        task_ = nullptr;
    }
    afe_.close();
    // No voice left lying around.
    samples_.fill(0);
    chunk_.fill(0);
    for (auto& x : word_) x.fill(0);
    for (auto& x : send_) x.fill(0);
}

void AfeInput::gain_db(float db) {
    for (Gain& g : gains_) g.set_max_db(db);
}

// Four channels at 16 kHz and the reference of the same block, interleaved as the front-end wants them.
void AfeInput::prepare_block(const int32_t* samples, int16_t* interleaved) {
    const size_t ratio = audio_.ratio();
    std::array<int32_t, kMics * kBlock> sparse;
    for (size_t i = 0; i < kBlock; ++i)
        for (size_t c = 0; c < kMics; ++c) sparse[kMics * i + c] = samples[kMics * ratio * i + c];
    health_.block(sparse.data(), kMics, kBlock);

    std::array<float, kMicBlock> x;
    std::array<float, kBlock> y;
    for (size_t c = 0; c < kMics; ++c) {
        for (size_t i = 0; i < ratio * kBlock; ++i) x[i] = float(samples[kMics * i + c]) / 65536.0f;
        if (ratio == 1) lag_[c](x.data(), y.data(), kBlock);
        else down_[c](x.data(), y.data(), kBlock);
        float e = 0;
        for (size_t i = 0; i < kBlock; ++i) {
            interleaved[Afe::kInputs * i + c] = to_16_bit(y[i]);
            e += y[i] * y[i];
        }
        energy_[c] += 0.2f * (e / float(kBlock) - energy_[c]);
        const bool is_alive = health_.is_alive(c);
        alive_[c] = is_alive;
        level_[c] = is_alive ? std::clamp(10.0f * std::log10(energy_[c] / (32768.0f * 32768.0f) + 1e-12f), -90.0f, 0.0f) : -90.0f;
    }
    std::array<int16_t, kBlock> ref;
    speakers_.take(audio_.heard(), ref.data());
    for (size_t i = 0; i < kBlock; ++i) interleaved[Afe::kInputs * i + kMics] = ref[i];
    recorder_.block(interleaved);
    test_alignment(interleaved);
}

void AfeInput::feed() {
    const size_t wanted = afe_.samples_per_step();
    size_t filled = 0;
    while (!stop_) {
        if (!audio_.read(samples_.data())) continue; // read() has already waited
        prepare_block(samples_.data(), &chunk_[Afe::kInputs * filled]);
        filled += kBlock;
        size_t done_count = 0;
        for (; filled - done_count >= wanted; done_count += wanted) afe_.feed(&chunk_[Afe::kInputs * done_count]);
        std::copy(chunk_.begin() + long(Afe::kInputs * done_count), chunk_.begin() + long(Afe::kInputs * filled), chunk_.begin());
        filled -= done_count;
    }
    vTaskSuspend(nullptr); // whoever closes waits for this and then deletes it
}

bool AfeInput::read(InputBlock& b) {
    std::array<const int16_t*, kPaths> path;
    while (!slices_.next(path)) {
        Afe::Output r;
        if (!afe_.fetch(r, 60)) return false;
        channels_ = r.channels;
        degrees_ = r.degrees;
        spare_ = std::min(spare_, r.spare);
        if (!slices_.add(r.paths.data(), r.channels + 1, r.n)) return false;
    }
    b.channels = channels_;
    std::array<float, kBlock> x;
    for (size_t v = 0; v <= channels_; ++v) {
        float e = 0;
        for (size_t i = 0; i < kBlock; ++i) {
            x[i] = float(path[v][i]) / 32768.0f;
            e += x[i] * x[i];
            if (v < channels_) word_[v][i] = to_16_bit(float(path[v][i]) * kWordGain);
        }
        // After the front-end the background is almost silence: a fixed threshold is enough, -60 dB.
        gains_[v].process(x.data(), send_[v].data(), kBlock, e / float(kBlock) > 1e-6f);
        if (v < channels_) b.word[v] = word_[v].data();
        b.send[v] = send_[v].data();
    }
    return true;
}

InputMetrics AfeInput::metrics() {
    InputMetrics m;
    m.mic_count = kMics;
    for (size_t c = 0; c < kMics; ++c) {
        m.alive[c] = alive_[c];
        m.used[c] = Afe::in_use(c, count_);
        m.level_db[c] = level_[c];
    }
    m.direction = degrees_ >= 0;
    if (m.direction) m.degrees = axes::direction(degrees_);
    m.lost = audio_.lost() * kBlock;
    m.spare = spare_;
    spare_ = 1;
    return m;
}

} // namespace voice
