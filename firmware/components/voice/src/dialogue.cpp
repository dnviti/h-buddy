#include "dialogue.h"

namespace voice {

const char* phase_name(Phase f) {
    constexpr const char* names[] = {"halted", "offline", "muted", "idle", "listening", "thinking", "speaking", "pause", "error"};
    return names[static_cast<uint8_t>(f)];
}

void Dialogue::go(Phase f, uint32_t now) {
    phase_ = f;
    since_ = now;
}

void Dialogue::go_idle(uint32_t now) {
    go(s_.blocked ? Phase::Halted : !s_.ready ? Phase::Offline : muted_ ? Phase::Muted : Phase::Idle, now);
}

void Dialogue::listen(const char* origin, uint32_t now, bool remote) {
    if (!s_.ready || muted_) return go_idle(now);
    if (!s_.mics || !c_.begin(origin)) return fail(now);
    if (sounds_ || remote) c_.play(Sound::Listening, remote);
    follow_up_ = false;
    go(Phase::Listening, now);
}

void Dialogue::reopen(uint32_t now) {
    listen("follow_up", now);
    follow_up_ = true;
}

void Dialogue::interrupt(uint32_t now) {
    c_.cancel();
    c_.stop_answer();
    go_idle(now);
}

void Dialogue::fail(uint32_t now) {
    c_.cancel();
    c_.stop_answer();
    c_.play(Sound::Error);
    go(Phase::Error, now);
}

void Dialogue::event(Event e, uint32_t now) {
    if (phase_ == Phase::Halted) return;
    const bool waits = phase_ == Phase::Idle || phase_ == Phase::Muted || phase_ == Phase::Error; // no turn in progress
    switch (e) {
    case Event::WakeWord:
        if (!waiting_for_wake_word()) break;
        if (in_dialogue()) { // interrupted by voice: the old turn is closed before opening a new one
            c_.cancel();
            c_.stop_answer();
        }
        listen("wake_word", now);
        break;
    case Event::Thinking:
        // From idle it arrives after a question typed on the web page.
        if (phase_ != Phase::Listening && !waits) break;
        if (phase_ == Phase::Listening && sounds_) c_.play(Sound::Done);
        c_.prepare_answer();
        go(Phase::Thinking, now);
        break;
    case Event::AnswerBegin:
        if (phase_ != Phase::Listening && phase_ != Phase::Thinking && !waits) break;
        if (phase_ != Phase::Thinking) c_.prepare_answer();
        audio_done_ = listen_again_ = false;
        go(Phase::Speaking, now);
        break;
    case Event::AnswerEnd:
    case Event::AnswerEndListenAgain:
        if (phase_ != Phase::Thinking && (phase_ != Phase::Speaking || audio_done_)) break;
        c_.end_answer();
        audio_done_ = true;
        listen_again_ = e == Event::AnswerEndListenAgain;
        go(Phase::Speaking, now);
        break;
    case Event::Stop:
        if (in_dialogue()) interrupt(now);
        break;
    case Event::HeardNothing:
        // Silence after the wake word or after a question: back to idle without any reproach.
        if (in_dialogue()) interrupt(now);
        break;
    case Event::Error:
        if (phase_ != Phase::Offline) fail(now);
        break;
    }
}

Press Dialogue::button(bool remote, uint32_t now) {
    switch (phase_) {
    case Phase::Idle: {
        const bool deaf = !s_.mics;
        listen("button", now, remote);
        return phase_ == Phase::Listening ? Press::Listening : deaf ? Press::NoMicrophones : Press::Busy;
    }
    case Phase::Listening: interrupt(now); return Press::Cancelled;
    case Phase::Thinking:
    case Phase::Speaking:
    case Phase::Pause: interrupt(now); return Press::Stopped;
    case Phase::Muted: c_.play(Sound::Error, remote); return Press::Muted;
    case Phase::Offline: c_.play(Sound::Error, remote); return Press::Offline;
    case Phase::Halted:
    case Phase::Error: break;
    }
    return Press::Busy;
}

void Dialogue::mute(bool enabled, uint32_t now) {
    if (enabled == muted_) return;
    muted_ = enabled;
    c_.mics(!enabled);
    if (enabled && phase_ == Phase::Listening) interrupt(now);
    else if (phase_ == Phase::Idle || phase_ == Phase::Muted || phase_ == Phase::Pause) go_idle(now);
    // It is always audible: whoever is in the room must know that the microphones have changed, even if the command comes from far away.
    c_.play(enabled ? Sound::MicsOff : Sound::MicsOn, true);
}

void Dialogue::step(const Situation& s, uint32_t now) {
    s_ = s;
    if (s.blocked) {
        if (in_dialogue()) interrupt(now);
        else if (phase_ != Phase::Halted) go(Phase::Halted, now);
        return;
    }
    if (!s.ready && in_dialogue()) {
        // An answer that has already arrived in full is played to the end; the rest of the turn no longer counts.
        if (phase_ == Phase::Speaking && audio_done_) {
            listen_again_ = false;
        } else {
            fail(now);
            return go_idle(now);
        }
    }
    switch (phase_) {
    case Phase::Halted:
    case Phase::Offline:
    case Phase::Muted:
    case Phase::Idle: {
        const Phase before = phase_;
        const uint32_t from = since_;
        go_idle(now);
        if (phase_ == before) since_ = from;
        break;
    }
    case Phase::Listening:
        if (!s.mics) fail(now);
        else if (expired(kListening, now)) {
            c_.end_audio();
            event(Event::Thinking, now);
        }
        break;
    case Phase::Thinking:
        if (expired(kThinking, now)) fail(now);
        break;
    case Phase::Speaking:
        if (audio_done_) {
            if (s.answer_finished) {
                if (listen_again_ && !muted_) go(Phase::Pause, now);
                else go_idle(now);
            } else if (expired(kLast, now)) {
                interrupt(now);
            }
        } else if (!s.queue_empty) {
            since_ = now; // only the time without audio is measured
        } else if (expired(kEmpty, now)) {
            fail(now);
        }
        break;
    case Phase::Pause:
        if (expired(s.music_external ? kPauseExternal : kPause, now)) reopen(now);
        break;
    case Phase::Error:
        if (expired(kError, now)) go_idle(now);
        break;
    }
}

} // namespace voice
