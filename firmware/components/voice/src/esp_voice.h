// The component on the board: two audio tasks, the resources they hand over and the dialogue that drives them.
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "aligner.h"
#include "common.h"
#include "dialogue.h"
#include "esp_audio.h"
#include "esp_test.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "mixer.h"
#include "wake_words.h"
#include "echo_test.h"
#include "realtime.h"
#if CONFIG_VOICE_AFE
#include "esp_input_afe.h"
#else
#include "esp_input_simple.h"
#endif

namespace voice {

class Voice final : public Commands {
public:
    esp_err_t start(const VoiceConfig& c);
    // From any task, without waiting.
    void post(Event e);
    // Waits for the answer of the listening task, at most 300 ms.
    Press button(bool remote);
    void mute(bool enabled) { mute_wanted_ = enabled; }
    void configure(const VoiceConfig& c);
    void volume(uint8_t percent);
    void test_sound(const char* name);
    void updating(bool in_progress);
    VoiceMetrics metrics() const;
#if CONFIG_VOICE_AFE
    // Plays a noise and measures the echo in each microphone. Takes about 2 s; false if it cannot be done now.
    bool test_echo(std::array<MicEcho, kMics>& results);
#endif
    Player& player() { return mixer_.voice(); }

    bool music_begin();
    size_t music_audio(const int16_t* pcm, size_t frames);
    size_t music_space() const { return music_alive() ? mixer_.music().space() : 0; }
    void music_end();
    void music_pause(bool yes);
    void music_stop();
    void music_output(bool external);
    size_t music_pull(int16_t* stereo, size_t frames);
    MusicMetrics music_metrics() const;

private:
    enum class Kind : uint8_t { Event, Config, Button };
    struct Message {
        Kind kind;
        Event event;
        bool remote;
        uint32_t number; // of the press: an answer that arrives late, for someone no longer waiting, is recognised
        VoiceConfig config;
    };
    struct ButtonReply {
        uint32_t number;
        Press result;
    };

    // Dialogue commands: only from the listening task.
    bool begin(const char* origin) override;
    void end_audio() override;
    void cancel() override;
    void prepare_answer() override;
    void end_answer() override;
    void stop_answer() override;
    void mics(bool on) override;
    void play(Sound s, bool always) override;

    void listen_loop();
    void speaker_loop();
    void messages(uint32_t now);
    void apply(const VoiceConfig& c);
    void dialogue_step(uint32_t now);
    void resources();
    void word(const InputBlock& b, uint32_t now);
    void remember(const InputBlock& b);
    void ship();
    void publish_metrics();
    void watch_time(uint32_t now);
    void reopen_input();
    void open_input();
    bool resume();
    void release_all();
    void wake_speakers();
    void release_music();
    bool halted() const { return halted_ || restart_; } // update, or restarting with another clock
    bool music_alive() const { return music_open_ && !halted(); }

    // With PSRAM model and answer each have their own memory, and the wake word is always listened for.
    // Without it, they share the same block: one or the other, never both.
#if CONFIG_VOICE_AFE
    static constexpr bool kSharedMemory = false;
    static constexpr size_t kModels = kChannels;
    static constexpr size_t kAnswerSamples = 16000 * 2;
    static constexpr size_t kFullPaths = kPaths;
#else
    static constexpr bool kSharedMemory = true;
    static constexpr size_t kModels = 1;
    static constexpr size_t kFullPaths = 1; // a single voice: the single path is the same
#endif
    static constexpr size_t kPerModel = 40 * 1024;

    Audio audio_;
    mutable Mixer mixer_; // its metrics are read from all tasks
    Aligner aligner_;
#if CONFIG_VOICE_AFE
    AfeInput input_{audio_, aligner_};
#elif CONFIG_VOICE_TEST
    TestInput input_{audio_};
#else
    struct Real final : SimpleInput {
        using SimpleInput::SimpleInput;
    } input_{audio_};
#endif

    // Wake word.
    WakeWords words_;
    float confidence_ = 0;
    bool mics_alive_ = false, judged_ = false, model_fault_ = false, input_open_ = false;
    uint32_t mics_on_since_ = 0; // microphones; `judged_` becomes true when it is known whether they work
    bool reopen_pending_ = false, power_on_pending_ = false;
    std::atomic<bool> mute_wanted_{false};
    InputMetrics input_metrics_;
    Realtime realtime_;
    Window window_;
    uint32_t window_since_ = 0;
    std::atomic<uint32_t> gaps_{0}; // blocks that reached the speakers late
    size_t channels_ = 1, chosen_ = 1; // path sent to the assistant: the voice that said the wake word, or the single one

    // Last instants before the wake word, one per path, then the queue towards the assistant.
    static constexpr size_t kLast = 16 * 400;
    static constexpr size_t kChunk = 320; // 20 ms
    std::array<RingBuffer, kFullPaths> last_; // memory taken only once in start()
    std::array<int16_t, kChunk> chunk_{};
    bool chunk_full_ = false;
    uint32_t dropped_ = 0;

    uint8_t* model_memory_ = nullptr;
    int16_t* answer_memory_ = nullptr;
    size_t answer_samples_ = 0;
    bool answer_wanted_ = false, answer_open_ = false, answer_stale_ = false, end_pending_ = false;

    std::array<int16_t, 2 * kOutputBlock> output_{};
    std::array<int16_t, kBlock> reference_{};

    SemaphoreHandle_t music_mutex_ = nullptr; // opening and closing of the music
    int16_t* music_memory_ = nullptr;
    std::atomic<bool> music_open_{false};
    size_t music_samples_ = 0;
    std::atomic<uint32_t> stop_since_{0}; // when it was asked to stop, 0 = never
    std::array<int16_t, 2 * kOutputBlock> outside_{}; // only for the external output
    size_t rest_ = 0;

    Dialogue dialogue_{*this};
    VoiceConfig config_{};
    QueueHandle_t message_queue_ = nullptr, button_queue_ = nullptr;
    SemaphoreHandle_t button_mutex_ = nullptr;
    uint32_t presses_ = 0;
    std::atomic<uint32_t> waiting_{0}; // press for which someone is still waiting for an answer, 0 = none
    TaskHandle_t listen_task_ = nullptr, speaker_task_ = nullptr;
    std::atomic<bool> halted_{false}, restart_{false}, speakers_free_{false}, all_released_{false};
    std::atomic<uint8_t> volume_{0}, max_volume_{100}, music_volume_{100};
    mutable portMUX_TYPE metrics_lock_ = portMUX_INITIALIZER_UNLOCKED;
    VoiceMetrics metrics_{};
    uint8_t metrics_rounds_ = 0;
};

} // namespace voice
