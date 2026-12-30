// The dialogue with fake commands and a hand-driven clock, for the tests.
#pragma once

#include <random>
#include <string>
#include <vector>
#include "dialogue.h"
#include "check.h"

using namespace voice;

struct Fake final : Commands {
    std::vector<std::string> done;
    bool succeeds = true;
    bool listening = true; // the microphones
    bool turn = false;    // a turn open towards the assistant
    bool queue = false;    // the answer queue is open
    bool begin(const char* o) override {
        done.push_back(std::string("begin:") + o);
        turn = succeeds;
        CHECK(listening, "listening with the microphones off");
        return succeeds;
    }
    void end_audio() override { done.push_back("end_audio"); }
    void cancel() override {
        done.push_back("cancel");
        turn = false;
    }
    void prepare_answer() override {
        done.push_back("prepare");
        queue = true;
    }
    void end_answer() override {
        done.push_back("end_answer");
        turn = queue = false; // the assistant has finished, the speakers drain by themselves
    }
    void stop_answer() override {
        done.push_back("stop");
        queue = false;
    }
    void mics(bool on) override {
        done.push_back(on ? "mics_on" : "mics_off");
        listening = on;
    }
    void play(Sound s, bool always) override { done.push_back("sound" + std::to_string(int(s)) + (always ? "!" : "")); }
    bool did(const std::string& x) const {
        for (const auto& f : done)
            if (f == x) return true;
        return false;
    }
};

struct Bench {
    Fake c;
    Dialogue d{c};
    Situation s;
    uint32_t t = 0xffff0000u; // the clock wraps around during the tests
    Bench() {
        s.ready = s.mics = true;
        d.step(s, t);
    }
    void advance(uint32_t ms) {
        for (uint32_t i = 0; i < ms; i += 10) d.step(s, t += 10);
    }
    void e(Event x) { d.event(x, t); }
    Press press(bool remote = false) { return d.button(remote, t); }
    // Brings the dialogue into a phase with real events.
    void bring(Phase f) {
        switch (f) {
        case Phase::Halted: s.blocked = true; break;
        case Phase::Offline: s.ready = false; break;
        case Phase::Muted: d.mute(true, t); break;
        case Phase::Idle: break;
        case Phase::Listening: e(Event::WakeWord); break;
        case Phase::Thinking: bring(Phase::Listening); e(Event::Thinking); break;
        case Phase::Speaking: bring(Phase::Thinking); e(Event::AnswerBegin); s.queue_empty = s.answer_finished = false; break;
        case Phase::Pause: bring(Phase::Speaking); e(Event::AnswerEndListenAgain); s.queue_empty = s.answer_finished = true; break;
        case Phase::Error: e(Event::Error); break;
        }
        d.step(s, t += 10);
        CHECK(d.phase() == f, "wanted %s, got %s", phase_name(f), phase_name(d.phase()));
        c.done.clear();
    }
};

constexpr Phase kPhases[] = {Phase::Halted, Phase::Offline, Phase::Muted, Phase::Idle, Phase::Listening, Phase::Thinking, Phase::Speaking, Phase::Pause, Phase::Error};
