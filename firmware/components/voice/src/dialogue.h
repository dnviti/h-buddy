// Dialogue state machine. No dependency on the board: it is all tested on a PC.
#pragma once

#include <cstdint>

#include "sounds.h"

namespace voice {

enum class Phase : uint8_t {
    Halted,     // boot, setup or update: "system" is in charge
    Offline, // assistant not connected
    Muted,      // microphones switched off by the person
    Idle,    // waits for the wake word or the button
    Listening,   // sends the voice
    Thinking,     // waits for the answer
    Speaking,     // plays the answer
    Pause,     // answer finished: lets the room echo die out, then listens again
    Error,    // shows the error for a short while
};
const char* phase_name(Phase f);

enum class Event : uint8_t { WakeWord, Thinking, AnswerBegin, AnswerEnd, AnswerEndListenAgain, Stop, Error, HeardNothing };

// What a press of the button did, real or remote.
enum class Press : uint8_t { Listening, Cancelled, Stopped, Muted, NoMicrophones, Busy, Offline };

// What the machine does to the rest of the firmware. None of these may wait.
class Commands {
public:
    virtual bool begin(const char* origin) = 0;
    virtual void end_audio() = 0;
    virtual void cancel() = 0;
    virtual void prepare_answer() = 0;
    virtual void end_answer() = 0;
    virtual void stop_answer() = 0;
    virtual void mics(bool on) = 0;
    virtual void play(Sound s, bool always = false) = 0; // `always`: audible even at volume zero

protected:
    ~Commands() = default;
};

struct Situation {
    bool blocked = false;       // "system" is using the board
    bool ready = false;         // assistant connected
    bool mics = false;      // at least one alive
    bool queue_empty = true;      // nothing to play in memory
    bool answer_finished = true; // the speakers have played everything
    bool music_external = false;   // the music goes to a Bluetooth speaker
    bool removes_echo = false;     // it can be interrupted by voice while it is speaking
};

class Dialogue {
public:
    // Maximum times, in milliseconds: longer than Home Assistant's, so that it decides first.
    static constexpr uint32_t kListening = 20'000;
    static constexpr uint32_t kThinking = 180'000;
    static constexpr uint32_t kEmpty = 45'000;  // answer begun but no audio
    static constexpr uint32_t kLast = 10'000; // from the end of the audio to silence
    static constexpr uint32_t kPause = 300;      // the music and the room echo die out
    static constexpr uint32_t kPauseExternal = 900; // more if the music comes out of Bluetooth, which plays it late
    static constexpr uint32_t kError = 2'000;

    explicit Dialogue(Commands& commands) : c_(commands) {}

    void sounds(bool enabled) { sounds_ = enabled; }
    void event(Event e, uint32_t now);
    // A single logic for the real button and for the remote ones; the latter are always audible.
    Press button(bool remote, uint32_t now);
    // Takes effect at once in every phase: closes the listening, not the answer or the music. Repeating it unchanged does nothing.
    void mute(bool enabled, uint32_t now);
    void muted_at_start(bool enabled) { muted_ = enabled; } // as the person had left it: without sounds
    bool muted() const { return muted_; }
    void step(const Situation& s, uint32_t now);
    Phase phase() const { return phase_; }
    bool in_dialogue() const { return phase_ >= Phase::Listening && phase_ <= Phase::Pause; }
    // While true the music stays low. It depends only on the phase: no way out can forget it turned down.
    bool conversation() const { return in_dialogue() || phase_ == Phase::Error; }
    // We are listening to the answer to a question, which may be a confirmation: nothing the board plays must
    // be able to answer in the person's place. The music goes to zero even before the microphones are opened.
    bool music_silenced() const { return phase_ == Phase::Pause || (phase_ == Phase::Listening && follow_up_); }
    // Phases in which the wake word counts.
    bool waiting_for_wake_word() const {
        return phase_ == Phase::Idle || (s_.removes_echo && !muted_ && phase_ >= Phase::Thinking && phase_ <= Phase::Pause);
    }

private:
    void go(Phase f, uint32_t now);
    void go_idle(uint32_t now);
    void listen(const char* origin, uint32_t now, bool remote = false);
    void reopen(uint32_t now);
    void interrupt(uint32_t now);
    void fail(uint32_t now);
    bool expired(uint32_t limit, uint32_t now) const { return now - since_ >= limit; }

    Commands& c_;
    Situation s_;
    Phase phase_ = Phase::Halted;
    uint32_t since_ = 0;
    bool sounds_ = true;
    bool muted_ = false;
    bool audio_done_ = false;    // the end of the audio has arrived
    bool listen_again_ = false;
    bool follow_up_ = false;
};

} // namespace voice
