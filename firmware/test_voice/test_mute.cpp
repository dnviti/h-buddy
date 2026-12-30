// The software mute in every phase of the dialogue.
#include "dialogue_bench.h"

// Mute and back in every phase, with the answer going on, sounds always and a single effect per change.
int main() {
    for (const Phase f : kPhases)
        for (const bool sounds : {false, true}) {
            Bench b;
            b.d.sounds(sounds);
            b.bring(f);
            const bool turn = b.c.turn, queue = b.c.queue;
            if (f != Phase::Muted) {
                b.d.mute(true, b.t); // without waiting for a step
                const bool stays = f == Phase::Halted || f == Phase::Offline || f == Phase::Thinking || f == Phase::Speaking || f == Phase::Error;
                CHECK(b.d.muted() && !b.c.listening && b.d.phase() == (stays ? f : Phase::Muted), "%s", phase_name(f));
                CHECK(b.c.done.front() == "mics_off" && b.c.done.back() == "sound4!"); // first off, then it says so
                CHECK(b.c.did("cancel") == (f == Phase::Listening) && b.c.did("stop") == (f == Phase::Listening), "%s", phase_name(f));
                if (stays) CHECK(b.c.turn == turn && b.c.queue == queue); // the answer goes on
            }
            b.c.done.clear();
            b.d.mute(true, b.t);
            CHECK(b.c.done.empty()); // repeated, it does nothing
            CHECK(!b.d.waiting_for_wake_word());
            b.e(Event::WakeWord);
            CHECK(!b.c.did("begin:wake_word"));
            const Phase before = b.d.phase();
            b.d.mute(false, b.t);
            CHECK(!b.d.muted() && b.c.listening && b.c.done.front() == "mics_on" && b.c.done.back() == "sound5!");
            CHECK(b.d.phase() == (before == Phase::Muted ? Phase::Idle : before), "%s", phase_name(before));
            CHECK(!b.c.did("begin:wake_word") && !b.c.did("begin:button") && !b.c.did("begin:follow_up")); // switched back on, not listening
        }
    Bench a; // switched off before cutting the power
    Dialogue d(a.c);
    a.c.done.clear();
    d.muted_at_start(true);
    d.step(a.s, a.t);
    CHECK(d.phase() == Phase::Muted && a.c.done.empty() && d.button(true, a.t) == Press::Muted && !a.c.did("begin:button"));
    Bench r; // switched off while speaking: finishes the answer and does not listen again, even if it was a question
    r.bring(Phase::Speaking);
    r.d.mute(true, r.t);
    r.e(Event::AnswerEndListenAgain);
    r.advance(100);
    CHECK(r.d.phase() == Phase::Speaking);
    r.s.queue_empty = r.s.answer_finished = true;
    r.advance(2000);
    CHECK(r.d.phase() == Phase::Muted && !r.c.did("begin:follow_up"));
    Bench p; // during the answer the button stops it even with the microphones off
    p.bring(Phase::Speaking);
    p.d.mute(true, p.t);
    CHECK(p.press() == Press::Stopped && p.d.phase() == Phase::Muted && !p.c.queue);
    Bench g; // without live microphones while off: no error
    g.bring(Phase::Muted);
    g.s.mics = false;
    g.advance(5000);
    CHECK(g.d.phase() == Phase::Muted && g.c.done.empty() && g.press() == Press::Muted);
    return passed();
}
