// Internal contract between the firmware modules: see docs/protocol.md.
// Modules talk to each other only through these functions and the HB_EVENTS events.
#pragma once

#include <cstddef>
#include <cstdint>

#include "board.h" // pins and board name: firmware/boards/<board>/
#include "esp_err.h"
#include "esp_event.h"

// Network, web and services on core 0; audio and wake word on core 1.
constexpr int CORE_NETWORK = 0;
constexpr int CORE_AUDIO = 1;

// ------------------------------------------------------------------ state
enum class State : uint8_t { Boot, Setup, Offline, Idle, Listening, Thinking, Speaking, Muted, Error, Updating };

// Only "system" sets and clears Boot, Setup and Updating; "voice" sets the others.
State state_current();
void state_set(State next); // from any task; sends HbEvent::State if it changes
const char* state_name(State s); // lower case, for API and MQTT: "offline"

// ----------------------------------------------------------------- events
ESP_EVENT_DECLARE_BASE(HB_EVENTS);
enum class HbEvent : int32_t {
    State,        // data: State
    QuestionText, // data: UTF-8 text with its final zero
    AnswerText,   // data: UTF-8 text with its final zero
    Error,        // data: ErrorData
    Config        // the configuration has changed; no data
};
struct ErrorData {
    char code[24];
    char message[104];
};
// Publishes on the default event loop. Does not wait: if the queue is full the event is lost and it returns false.
bool event_post(HbEvent event, const void* data = nullptr, size_t length = 0);
bool event_text(HbEvent event, const char* text); // cuts beyond 1500 bytes, without splitting a character
bool event_error(const char* code, const char* message);

// ----------------------------------------------- "assistant": the caller is "voice" (or "web" for text)
bool assistant_ready();
bool assistant_begin(const char* origin);            // "wake_word" | "button" | "web" | "follow_up"
bool assistant_audio(const int16_t* pcm, size_t n); // 16 kHz mono, n samples; never blocking
void assistant_end_audio();
void assistant_cancel(); // does not call voice_stop() or voice_error(); a new turn can start right after
bool assistant_text(const char* question);

// ----------------------------------------------- "voice": the caller is "assistant"
void voice_answer_begin(uint32_t rate);                  // 16000
size_t voice_answer_audio(const int16_t* pcm, size_t n); // samples accepted; never blocking
size_t voice_answer_space();                             // samples that would fit now: used for "credit"
void voice_answer_end(bool listen_again);
void voice_thinking();
void voice_error(const char* code);
void voice_stop();

// ----------------------------------------------- "voice": the caller is "system", "web" or "main"
struct VoiceConfig {
    uint8_t volume;     // 0-100
    uint8_t max_volume; // 0-100
    uint8_t gain_db;    // 0-36
    bool sounds;        // sound at the start and end of listening
    bool wake_word_enabled;
    uint8_t sensitivity; // 0-100
    char model[24];
    uint8_t music_during_dialogue; // 0-100: music gain while the conversation is open
    uint8_t music_volume;          // 0-100, relative to the general volume
    uint8_t processing;            // 0 automatic, 1 far voice, 2 separate voices; only if BOARD_ECHO, from the next voice restart
    uint8_t mics_used;             // 2, 3 or 4: how many to use if the board has more; only if BOARD_ECHO, from the next voice restart
    bool mic_clock_reduced;        // 2.048 MHz instead of 3.072: a remedy for long wires; only if BOARD_ECHO, at once outside a dialogue
    bool interruptible;            // the answer can be interrupted by speaking; only if BOARD_ECHO
    bool muted;                    // counts only at start: if true the microphone clock does not start. Afterwards there is voice_mute()
};
struct WakeModel {
    const char* id;
    const char* name;
};
struct VoiceMetrics {
    uint8_t mic_count; // fitted; the first `mic_count` entries of the lists are valid
    bool mics[4];      // gives a signal
    bool used[4];      // takes part in the processing, according to mics_used
    float level_db[4]; // -90..0
    float direction_deg;
    bool direction_valid;
    bool muted; // true only with the microphone clock stopped
    float wake_confidence;
    uint32_t dropped;
    uint8_t load[2];  // % of each core
    uint8_t realtime; // 0 good, 1 at the limit, 2 cannot keep up: audio blocks are lost
};
esp_err_t voice_start(const VoiceConfig& c);
void voice_configure(const VoiceConfig& c); // while running, from any task
// Short press: only button_press() calls it. When idle it listens; while listening it cancels; while thinking or speaking it stops.
// remote (web, ha, mqtt): the start sound always plays, even with "sounds" off or the volume at zero.
// Waits for the decision of the voice task, 300 ms at most (then Busy): meanwhile voice may call
// assistant_begin() and assistant_cancel(), so do not call it while holding a lock those two need.
enum class ButtonResult : uint8_t { Listening, Cancelled, Stopped, Muted, NoMicrophones, Busy, Offline };
ButtonResult voice_button(bool remote);
void voice_updating(bool in_progress); // OTA: frees audio and model, then restores them
void voice_volume(uint8_t percent);
// Mute from software, without waiting: audio is discarded at once, then a listening turn in progress is closed and the microphone clock stops.
// Answer and music go on. If the state changes it plays the sound itself. Only mute_set() calls it; the confirmation is VoiceMetrics.muted.
void voice_mute(bool enabled);
void voice_test_sound(const char* name);
VoiceMetrics voice_metrics(); // from any task, without waiting
const WakeModel* voice_models(size_t* count);
// Assembly test, only from the bench: plays for about 2 s from the speakers and measures what reaches each microphone. Waits for the end.
// False if it cannot be done: board without echo cancellation, muted, conversation in progress, audio closed.
struct EchoMeasurement {
    bool valid;              // all microphones measured; one that was not heard has NAN in both values
    float delay_ms[4];       // from the digital signal: a few ms, similar to each other; negative = wrong alignment
    float attenuation_db[4]; // how much less than the digital signal the microphone hears; it is not the echo removed
};
bool voice_test_echo(EchoMeasurement& m);

// ----------------------------------------------- music: "assistant" receives it, "voice" mixes and ducks it
struct MusicMetrics {
    bool active, paused, ducked;
    uint32_t position_ms;
    uint32_t underruns; // times the buffer ran out
};
bool voice_music_begin(uint32_t rate, uint8_t channels);      // 48000, 2
size_t voice_music_audio(const int16_t* pcm, size_t frames); // left-right pairs accepted; never blocking
size_t voice_music_space();                                  // pairs that would fit now
void voice_music_end();                                      // plays out the buffer, then closes
void voice_music_pause(bool paused);
void voice_music_stop();
MusicMetrics voice_music_metrics();
void voice_music_output(bool external);                     // true: the music does not go to the speakers
size_t voice_music_pull(int16_t* stereo48k, size_t frames); // for the external output: volume and ducking already applied; the rest is silence
