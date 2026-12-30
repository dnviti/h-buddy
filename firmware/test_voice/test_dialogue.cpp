// All the dialogue transitions, and a long random run: no state without a way out.
#include <random>

#include "dialogue_bench.h"

namespace {

constexpr Event kEvents[] = {Event::WakeWord, Event::Thinking, Event::AnswerBegin, Event::AnswerEnd,
                              Event::AnswerEndListenAgain, Event::Stop, Event::HeardNothing, Event::Error};

// Every phase for every event: 81 cases written one by one.
void table() {
    using F = Phase;
    const F expected[9][9] = {
        // WakeWord, Button, Thinking, Begin, End, EndListenAgain, Stop, HeardNothing, Error
        {F::Halted, F::Halted, F::Halted, F::Halted, F::Halted, F::Halted, F::Halted, F::Halted, F::Halted},
        {F::Offline, F::Offline, F::Offline, F::Offline, F::Offline, F::Offline, F::Offline, F::Offline, F::Offline},
        {F::Muted, F::Muted, F::Thinking, F::Speaking, F::Muted, F::Muted, F::Muted, F::Muted, F::Error},
        {F::Listening, F::Listening, F::Thinking, F::Speaking, F::Idle, F::Idle, F::Idle, F::Idle, F::Error},
        {F::Listening, F::Idle, F::Thinking, F::Speaking, F::Listening, F::Listening, F::Idle, F::Idle, F::Error},
        {F::Thinking, F::Idle, F::Thinking, F::Speaking, F::Speaking, F::Speaking, F::Idle, F::Idle, F::Error},
        {F::Speaking, F::Idle, F::Speaking, F::Speaking, F::Speaking, F::Speaking, F::Idle, F::Idle, F::Error},
        {F::Pause, F::Idle, F::Pause, F::Pause, F::Pause, F::Pause, F::Idle, F::Idle, F::Error},
        {F::Error, F::Error, F::Thinking, F::Speaking, F::Error, F::Error, F::Error, F::Error, F::Error},
    };
    for (size_t f = 0; f < 9; ++f)
        for (size_t i = 0; i < 9; ++i) {
            Bench b;
            b.bring(kPhases[f]);
            const bool inside = b.d.in_dialogue();
            if (i == 1) b.press();
            else b.e(kEvents[i == 0 ? 0 : i - 1]);
            CHECK(b.d.phase() == expected[f][i], "%s + event %zu -> %s", phase_name(kPhases[f]), i, phase_name(b.d.phase()));
            // Whoever leaves the dialogue always closes the turn and the answer.
            if (inside && !b.d.in_dialogue()) CHECK(b.c.did("cancel") && b.c.did("stop"));
        }
}

// Network lost, mute, dead microphones and update in every phase.
void changes() {
    for (const Phase f : kPhases) {
        Bench b;
        b.bring(f);
        const bool inside = b.d.in_dialogue();
        b.s.ready = false;
        b.advance(20);
        CHECK(b.d.phase() == (f == Phase::Halted ? f : f == Phase::Error ? f : Phase::Offline), "%s", phase_name(f));
        if (inside) CHECK(!b.c.turn && b.c.did("sound3"));

        Bench m;
        m.bring(f);
        m.d.mute(true, m.t);
        m.advance(400);
        const bool stays = f == Phase::Halted || f == Phase::Offline || f == Phase::Thinking || f == Phase::Speaking || f == Phase::Error;
        CHECK(m.d.phase() == (stays ? f : Phase::Muted), "%s", phase_name(f));

        Bench a;
        a.bring(f);
        a.s.blocked = true;
        a.advance(20);
        CHECK(a.d.phase() == Phase::Halted, "%s", phase_name(f));
        CHECK(!a.c.turn);
        a.s = Situation{false, true, true, true, true};
        a.advance(20);
        CHECK(a.d.phase() == (f == Phase::Muted ? Phase::Muted : Phase::Idle)); // the mute stays
    }
    Bench b;
    b.bring(Phase::Listening);
    b.s.mics = false;
    b.advance(10);
    CHECK(b.d.phase() == Phase::Error);
    b.advance(2100);
    CHECK(b.d.phase() == Phase::Idle);
    b.press();
    CHECK(b.d.phase() == Phase::Error && !b.c.turn); // without microphones no turn is opened
}

void timings() {
    Bench b;
    b.bring(Phase::Listening);
    b.advance(Dialogue::kListening + 10);
    CHECK(b.d.phase() == Phase::Thinking && b.c.did("end_audio"));
    b.advance(Dialogue::kThinking + 10);
    CHECK(b.d.phase() == Phase::Error && b.c.did("cancel"));
    b.advance(Dialogue::kError + 10);
    CHECK(b.d.phase() == Phase::Idle);

    Bench p; // the answer breaks off halfway
    p.bring(Phase::Speaking);
    p.advance(60'000); // as long as there is audio it does not expire
    CHECK(p.d.phase() == Phase::Speaking);
    p.s.queue_empty = true;
    p.advance(Dialogue::kEmpty - 100);
    CHECK(p.d.phase() == Phase::Speaking);
    p.advance(200);
    CHECK(p.d.phase() == Phase::Error);

    Bench u; // the speakers never finish
    u.bring(Phase::Speaking);
    u.e(Event::AnswerEnd);
    u.advance(Dialogue::kLast + 10);
    CHECK(u.d.phase() == Phase::Idle && u.c.did("stop"));
}

void full_turns() {
    Bench b;
    b.bring(Phase::Pause);
    b.advance(Dialogue::kPause + 10);
    CHECK(b.d.phase() == Phase::Listening && b.c.did("begin:follow_up"));

    Bench s; // an answer that arrived in full is finished even if the network drops, but there is no listening again
    s.bring(Phase::Speaking);
    s.e(Event::AnswerEndListenAgain);
    s.s.ready = false;
    s.advance(500);
    CHECK(s.d.phase() == Phase::Speaking);
    s.s.queue_empty = s.s.answer_finished = true;
    s.advance(10);
    CHECK(s.d.phase() == Phase::Offline);

    Bench r; // the assistant refuses
    r.c.succeeds = false;
    r.press();
    CHECK(r.d.phase() == Phase::Error);

    Bench w; // question typed with the microphones off: it answers and goes back to muted, without listening again
    w.bring(Phase::Muted);
    w.e(Event::Thinking);
    w.e(Event::AnswerBegin);
    w.e(Event::AnswerEndListenAgain);
    w.advance(20);
    CHECK(w.d.phase() == Phase::Muted && !w.c.did("begin:follow_up"));

    Bench z; // sounds off
    z.d.sounds(false);
    z.e(Event::WakeWord);
    CHECK(!z.c.did("sound1") && z.d.phase() == Phase::Listening);
}

// The button in every phase: same result from near and from far, and what is heard.
void button() {
    using P = Press;
    const P expected[9] = {P::Busy, P::Offline, P::Muted, P::Listening, P::Cancelled, P::Stopped, P::Stopped, P::Stopped, P::Busy};
    for (size_t f = 0; f < 9; ++f)
        for (const bool far : {false, true})
            for (const bool sounds : {false, true}) {
                Bench b;
                b.d.sounds(sounds);
                b.bring(kPhases[f]);
                const Phase before = b.d.phase();
                const P result = b.press(far);
                CHECK(result == expected[f], "%s: result %d", phase_name(kPhases[f]), int(result));
                const char* mark = far ? "!" : "";
                if (result == P::Listening) {
                    CHECK(b.d.phase() == Phase::Listening && b.c.did("begin:button") && b.d.conversation());
                    CHECK(b.c.did(std::string("sound1") + mark) == (sounds || far));
                } else if (result == P::Cancelled || result == P::Stopped) {
                    CHECK(b.d.phase() == Phase::Idle && !b.c.turn && !b.c.queue);
                } else {
                    CHECK(b.d.phase() == before && !b.c.did("begin:button"));
                    if (result != P::Busy) CHECK(b.c.did(std::string("sound3") + mark));
                }
            }
    Bench s; // without microphones and with the assistant refusing
    s.s.mics = false;
    s.advance(10);
    CHECK(s.press(true) == P::NoMicrophones && s.d.phase() == Phase::Error && !s.c.turn);
    Bench r;
    r.c.succeeds = false;
    CHECK(r.press(true) == P::Busy && r.d.phase() == Phase::Error);
    Bench m; // mute wins: it arrives in the middle of a listening started remotely
    CHECK(m.press(true) == P::Listening);
    m.d.mute(true, m.t);
    CHECK(m.d.phase() == Phase::Muted && !m.c.turn && m.press(true) == P::Muted && m.d.phase() == Phase::Muted);
}

// While waiting for a confirmation the board plays no music, and waits longer if the music comes out of Bluetooth.
void silence_in_follow_up() {
    for (const bool outside : {false, true}) {
        Bench b;
        b.s.music_external = outside;
        b.bring(Phase::Speaking);
        CHECK(!b.d.music_silenced());
        b.e(Event::AnswerEndListenAgain);
        b.advance(100);
        CHECK(b.d.phase() == Phase::Speaking && !b.c.did("begin:follow_up")); // the speakers are still playing
        b.s.queue_empty = b.s.answer_finished = true;
        b.advance(10);
        CHECK(b.d.phase() == Phase::Pause && b.d.music_silenced());
        const uint32_t wait = outside ? Dialogue::kPauseExternal : Dialogue::kPause;
        b.advance(wait - 20);
        CHECK(b.d.phase() == Phase::Pause && !b.c.turn);
        b.advance(30);
        CHECK(b.d.phase() == Phase::Listening && b.d.music_silenced() && b.c.did("begin:follow_up"));
        b.e(Event::Thinking);
        CHECK(!b.d.music_silenced() && b.d.conversation());
    }
    for (const Phase f : kPhases) { // in every other phase the low music is still audible
        Bench b;
        b.bring(f);
        CHECK(b.d.music_silenced() == (f == Phase::Pause), "%s", phase_name(f));
    }
    Bench i; // interrupted by voice during the pause: it is a new turn, not an answer to the question
    i.s.removes_echo = true;
    i.bring(Phase::Pause);
    i.e(Event::WakeWord);
    CHECK(i.d.phase() == Phase::Listening && !i.d.music_silenced() && i.c.did("begin:wake_word"));
}

// With the echo removed it can be interrupted by voice: the old turn is closed, then a new one is opened.
void interruption() {
    for (const Phase f : kPhases) {
        for (const bool echo : {false, true}) {
            Bench b;
            b.s.removes_echo = echo;
            b.bring(f);
            const bool yes = f == Phase::Idle || (echo && (f == Phase::Thinking || f == Phase::Speaking || f == Phase::Pause));
            CHECK(b.d.waiting_for_wake_word() == yes, "%s echo %d", phase_name(f), echo);
            b.e(Event::WakeWord);
            CHECK(b.d.phase() == (yes ? Phase::Listening : f), "%s echo %d", phase_name(f), echo);
            if (yes && f != Phase::Idle) {
                CHECK(b.c.done[0] == "cancel" && b.c.done[1] == "stop" && b.c.done[2] == "begin:wake_word");
                CHECK(b.c.turn && !b.c.queue);
            }
        }
    }
    // Interrupted while answering, then a second complete turn.
    Bench b;
    b.s.removes_echo = true;
    b.bring(Phase::Speaking);
    b.e(Event::WakeWord);
    b.e(Event::Thinking);
    b.e(Event::AnswerBegin);
    b.e(Event::AnswerEnd);
    b.s.queue_empty = b.s.answer_finished = true;
    b.advance(20);
    CHECK(b.d.phase() == Phase::Idle);
    // With the microphones switched off halfway through the answer it can no longer be interrupted by voice.
    b.bring(Phase::Speaking);
    b.d.mute(true, b.t);
    b.advance(10);
    b.e(Event::WakeWord);
    CHECK(b.d.phase() == Phase::Speaking);
}

// Random events and faults for simulated hours; then everything goes back to normal and it must reach idle by itself.
void random_walk() {
    std::mt19937 g(11);
    const auto dice = [&](int n) { return int(g() % unsigned(n)); };
    bool seen[9] = {};
    for (int turn = 0; turn < 300; ++turn) {
        Bench b;
        for (int i = 0; i < 2000; ++i) {
            if (dice(4) == 0) b.e(kEvents[dice(8)]);
            if (dice(20) == 0) b.press(dice(2) == 0);
            if (dice(40) == 0) b.s.ready = dice(4) != 0;
            if (dice(60) == 0) b.d.mute(dice(4) == 0, b.t);
            if (dice(80) == 0) b.s.mics = dice(4) != 0;
            if (dice(200) == 0) b.s.blocked = dice(3) == 0;
            b.s.queue_empty = dice(2) == 0;
            b.s.answer_finished = b.s.queue_empty && dice(2) == 0;
            b.c.succeeds = dice(5) != 0;
            b.s.removes_echo = turn % 2 == 0;
            b.d.step(b.s, b.t += unsigned(dice(3000)));
            seen[int(b.d.phase())] = true;
            if (b.d.phase() == Phase::Idle) CHECK(!b.c.queue && !b.c.turn);
        }
        b.d.mute(false, b.t);
        b.s = Situation{false, true, true, true, true};
        b.advance(Dialogue::kThinking + Dialogue::kEmpty + Dialogue::kError);
        CHECK(b.d.phase() == Phase::Idle, "stuck in %s", phase_name(b.d.phase()));
    }
    for (const bool v : seen) CHECK(v);
}

} // namespace

int main() {
    table();
    changes();
    timings();
    full_turns();
    interruption();
    button();
    silence_in_follow_up();
    random_walk();
    return passed();
}
