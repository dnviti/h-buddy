// The two audio tasks: listening, which also drives the dialogue, and the speakers.
#include <algorithm>

#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_voice.h"
#include "models.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice";
constexpr int kTailBlocks = 300; // the speakers stay on 3 s after the last sound
constexpr uint32_t kJudging = 1000; // time to find out whether the microphones just switched on work

uint32_t now_ms() { return static_cast<uint32_t>(esp_timer_get_time() / 1000); }

// In test mode it works even without Wi-Fi configured.
bool busy(State s) {
    return s == State::Updating || (!kTest && (s == State::Boot || s == State::Setup));
}

State state_from(Phase f) {
    switch (f) {
    case Phase::Offline: return State::Offline;
    case Phase::Muted: return State::Muted;
    case Phase::Listening: return State::Listening;
    case Phase::Thinking: return State::Thinking;
    case Phase::Speaking:
    case Phase::Pause: return State::Speaking;
    case Phase::Error: return State::Error;
    case Phase::Halted:
    case Phase::Idle: break;
    }
    return State::Idle;
}

} // namespace

// ------------------------------------------------------------------ listening

void Voice::messages(uint32_t now) {
    Message m;
    while (xQueueReceive(message_queue_, &m, 0) == pdTRUE) {
        switch (m.kind) {
        case Kind::Config: apply(m.config); break;
        case Kind::Event: dialogue_.event(m.event, now); break;
        case Kind::Button: {
            if (m.number != waiting_) break; // whoever pressed has already got "busy"
            const ButtonReply r{m.number, dialogue_.button(m.remote, now)};
            xQueueOverwrite(button_queue_, &r);
            break;
        }
        }
    }
}

void Voice::dialogue_step(uint32_t now) {
    const Phase before = dialogue_.phase();
    messages(now);
    const State state = state_current();
    const Player& voice = mixer_.voice();
    Situation s; // after the messages: they may have opened or closed the answer
    s.blocked = busy(state);
    s.ready = kTest || assistant_ready();
    s.mics = mics_alive_;
    s.music_external = mixer_.music_external();
    s.removes_echo = input_.removes_echo() && config_.interruptible;
    s.queue_empty = voice.queued() == 0;
    s.answer_finished = answer_open_ && !answer_stale_ ? voice.finished() : !answer_wanted_;
    dialogue_.step(s, now);
    mixer_.music().duck(dialogue_.conversation());
    mixer_.music().silenced(dialogue_.music_silenced());
    if (dialogue_.phase() != before) ESP_LOGI(TAG, "%s -> %s", phase_name(before), phase_name(dialogue_.phase()));
    if (dialogue_.phase() == Phase::Halted || s.blocked || state == State::Setup) return;
    const State next = state_from(dialogue_.phase());
    if (next != state) state_set(next);
}

// Opens and closes the answer queue and the model. The memory changes hands only when the speakers have finished.
void Voice::resources() {
    const Phase f = dialogue_.phase();
    Player& voice = mixer_.voice();
    if (f != Phase::Thinking && f != Phase::Speaking) answer_wanted_ = false;
    if (answer_open_ && voice.finished() && (!answer_wanted_ || answer_stale_)) {
        voice.close();
        answer_open_ = answer_stale_ = false;
    }
    if (answer_wanted_ && !answer_open_) {
        if (kSharedMemory) words_.close();
        voice.open(answer_memory_, answer_samples_);
        answer_open_ = true;
        wake_speakers();
    }
    if (end_pending_ && answer_open_ && !answer_stale_) {
        voice.end();
        end_pending_ = false;
    }
    release_music();
    const bool offset = kSharedMemory ? f == Phase::Idle && !answer_open_ : true;
    if (!offset || !config_.wake_word_enabled || model_fault_) return;
    if (words_.is_open() && words_.channels() == channels_) return; // they change with the processing
    const ModelData& m = model(config_.model);
    if (!words_.open(m, voice_model(), model_memory_, kPerModel, channels_)) {
        model_fault_ = true;
        ESP_LOGE(TAG, "model %s not opened: the button remains", m.id);
        return;
    }
    words_.threshold(threshold_from_sensitivity(m.threshold, config_.sensitivity));
}

void Voice::word(const InputBlock& b, uint32_t now) {
    if (!dialogue_.waiting_for_wake_word() || !mics_alive_ || !words_.is_open() || words_.channels() > b.channels) {
        confidence_ = 0;
        return;
    }
    const WakeWords::Result e = words_.process(b.word);
    if (!words_.is_open()) {
        model_fault_ = true;
        ESP_LOGE(TAG, "the model has stopped: the button remains");
        return;
    }
    if (!e.computed) return;
    confidence_ = float(e.score.word) / 255.0f;
    if (!e.triggered) return;
    ESP_LOGI(TAG, "wake word recognised in voice %u: %u, human voice %u", unsigned(e.channel), e.score.word, e.score.voice);
    test_triggered();
    words_.reset();
    chosen_ = e.channel;
    dialogue_.event(Event::WakeWord, now);
}

// Keeps the last instants of each path while waiting for the wake word; then, while listening, only the chosen path.
void Voice::remember(const InputBlock& b) {
    const bool listening = dialogue_.phase() == Phase::Listening;
    if (!listening && !dialogue_.waiting_for_wake_word()) {
        for (RingBuffer& u : last_)
            if (u.filled() > 0) u.clear();
        return;
    }
    for (size_t v = 0; v < kFullPaths && v <= b.channels; ++v) {
        if (listening && v != std::min(chosen_, kFullPaths - 1)) continue;
        RingBuffer& u = last_[v];
        if (!listening && u.room() < kBlock) u.read(nullptr, kBlock);
        dropped_ += kBlock - u.write(b.send[v], kBlock);
    }
}

void Voice::ship() {
    RingBuffer& u = last_[std::min(chosen_, kFullPaths - 1)];
    while (true) {
        if (!chunk_full_) {
            if (u.filled() < kChunk) return;
            u.read(chunk_.data(), kChunk);
            chunk_full_ = true;
        }
        if (!assistant_audio(chunk_.data(), kChunk)) return; // slow network: retry on the next round
        chunk_full_ = false;
    }
}

void Voice::publish_metrics() {
    if (++metrics_rounds_ < 5) return; // every 50 ms: the page looks every 100
    metrics_rounds_ = 0;
    const InputMetrics& i = input_metrics_;
    VoiceMetrics m{};
    m.mic_count = i.mic_count;
    for (size_t c = 0; c < i.mic_count; ++c) {
        m.mics[c] = i.alive[c] || !judged_; // while off the last judgement stays
        m.used[c] = i.used[c];
        m.level_db[c] = i.level_db[c];
    }
    m.direction_deg = i.degrees;
    m.direction_valid = i.direction;
    m.muted = dialogue_.muted() && !audio_.mics_on();
    m.wake_confidence = confidence_;
    m.dropped = dropped_ + i.lost;
    m.load[0] = window_.core[0];
    m.load[1] = window_.core[1];
    m.realtime = static_cast<uint8_t>(realtime_.pace());
    portENTER_CRITICAL(&metrics_lock_);
    metrics_ = m;
    portEXIT_CRITICAL(&metrics_lock_);
}

void Voice::listen_loop() {
    if constexpr (kTest) test_measure_model();
    for (;;) {
        const uint32_t now = now_ms();
        if (const bool wanted = mute_wanted_; wanted != dialogue_.muted()) dialogue_.mute(wanted, now);
        if (halted() || model_memory_ == nullptr) {
            if (model_memory_ != nullptr) {
                dialogue_.step(Situation{true}, now);
                release_all();
            } else if (halted()) {
                release_music();
                all_released_ = music_memory_ == nullptr;
                if (all_released_) restart_ = false;
            } else if (!resume()) {
                vTaskDelay(pdMS_TO_TICKS(5000));
            }
            messages(now);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        InputBlock b;
        const bool arrived = input_open_ && input_.read(b);
        if (!input_open_) vTaskDelay(pdMS_TO_TICKS(10));
        const int64_t start = esp_timer_get_time();
        if (arrived && !mute_wanted_) {
            const InputMetrics& m = input_metrics_ = input_.metrics();
            judged_ = judged_ || now - mics_on_since_ > kJudging;
            mics_alive_ = !judged_ || std::any_of(m.alive.begin(), m.alive.end(), [](bool v) { return v; });
            channels_ = b.channels;
            word(b, now);
            remember(b);
        } else if (!input_open_ && !power_on_pending_) {
            mics_alive_ = false;
        }
        const int64_t finished = esp_timer_get_time();
        dialogue_step(now);
        resources();
        if (dialogue_.phase() == Phase::Listening && !mute_wanted_) ship();
#if CONFIG_VOICE_AFE
        if (audio_.needs_reopen() && !dialogue_.conversation()) {
            restart_ = true; // everything is closed, music included, and restarted
            wake_speakers();
        }
#endif
        if (power_on_pending_ || (reopen_pending_ && !dialogue_.conversation())) reopen_input();
        watch_time(now);
        publish_metrics();
        test_timings(static_cast<uint32_t>(finished - start), audio_.lost());
    }
}

// ------------------------------------------------------------------ speakers

void Voice::speaker_loop() {
    bool asleep = true; // nothing to play: waiting for a notification
    int silence = 0;
    uint32_t before = 0;
    bool contiguous = false; // the previous block came out just before this one
    for (;;) {
        if (halted()) {
            // A few chunks to fade out, then off.
            for (int i = 0; i < 5 && !asleep; ++i) {
                mixer_.generate(output_.data(), nullptr);
                audio_.write(output_.data());
            }
            audio_.power_off();
            asleep = true;
            speakers_free_ = true;
            while (halted()) ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(100));
            continue;
        }
        if (asleep) {
            ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
            if (halted() || !audio_.is_open()) continue;
            audio_.power_on();
            if (!audio_.powered()) {
                ESP_LOGE(TAG, "speakers not started");
                continue;
            }
            // The amplifier takes a few milliseconds to lock onto the clocks: a little silence first.
            output_.fill(0);
            for (int i = 0; i < 3; ++i) audio_.write(output_.data());
            asleep = false;
            contiguous = false;
            silence = 0;
        }
        const int64_t start = esp_timer_get_time();
        const bool play = mixer_.generate(output_.data(), BOARD_ECHO ? reference_.data() : nullptr);
        test_speakers(static_cast<uint32_t>(esp_timer_get_time() - start));
        if (!audio_.write(output_.data())) {
            vTaskDelay(pdMS_TO_TICKS(10));
        } else if (BOARD_ECHO) {
            const uint32_t when = audio_.play_block();
            aligner_.play(when, reference_.data());
            if (contiguous) gaps_ += when - before - 1;
            before = when;
            contiguous = true;
        }
        silence = play ? 0 : silence + 1;
        if (silence > kTailBlocks) {
            audio_.power_off();
            asleep = true;
        }
    }
}

} // namespace voice
