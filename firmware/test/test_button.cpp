// The button, real and virtual: rate limit, states without voice, light, names of the results.
#include "button_logic.h"
#include "button_press.h"
#include "check.h"

void advance_clock(int64_t us); // test_network_dialogue.cpp

static State s_state = State::Idle;
static ButtonResult s_answer = ButtonResult::Listening;
static int s_calls, s_remote, s_light, s_refusals;
State state_current() { return s_state; }
ButtonResult voice_button(bool remote) { return s_calls++, s_remote += remote, s_answer; }
void light_remote_listening() { s_light++; }
void light_mute_refusal() { s_refusals++; }

static std::string press(ButtonOrigin o, ButtonResult answer = ButtonResult::Listening) {
    s_answer = answer;
    s_calls = s_remote = s_light = s_refusals = 0;
    return result_name(button_press(o));
}

using Action = ButtonLogic::Action;
// Holds it for `ms` and then releases, one step every 20 ms. Returns the actions in order: S short, M mute, R factory reset.
static std::string hold(int ms, bool reset_allowed = true, bool touch = false, bool pressed_at_boot = false) {
    ButtonLogic t;
    std::string done;
    bool was_ready = false;
    for (int x = pressed_at_boot ? 1000 : 0; x < 1000 + ms + 500; x += 20) {
        const bool down = x >= 1000 && x < 1000 + ms;
        const Action a = t.step(x * 1000LL, down && !touch, down && touch, reset_allowed);
        if (a != Action::None) done += "?SMR"[static_cast<int>(a)];
        // The light promises mute only if releasing at that moment really changes mute.
        const bool ready = t.mute_ready(reset_allowed);
        if (ready) CHECK(!t.warning_s(reset_allowed));
        if (a == Action::Mute) CHECK(was_ready);
        was_ready = ready;
    }
    return done;
}

static void timings() {
    CHECK(hold(20) == "" && hold(100) == "S" && hold(2900) == "S");
    CHECK(hold(3100) == "M" && hold(5900) == "M");
    for (const int ms : {6000, 6100, 8000, 9900}) CHECK(hold(ms) == ""); // gave up the factory reset: mute does not change
    CHECK(hold(10100) == "R" && hold(30000) == "R");                     // only once, and nothing on release
    CHECK(hold(8000, false) == "M" && hold(30000, false) == "M");        // factory reset disabled
    CHECK(hold(100, true, true) == "S" && hold(4000, true, true) == "" && hold(30000, true, true) == ""); // touch pad
    for (const int ms : {100, 4000, 30000}) CHECK(hold(ms, true, false, true) == "");                     // already pressed at power-on
    // A contact that bounces halfway through the press does not split it.
    ButtonLogic t;
    int mutes = 0, others = 0;
    for (int x = 0; x < 6000; x += 10) {
        const Action a = t.step(x * 1000LL, x >= 500 && x < 4500 && x % 700 > 20, false, true);
        mutes += a == Action::Mute;
        others += a != Action::Mute && a != Action::None;
    }
    CHECK(mutes == 1 && others == 0);
}

void test_button() {
    timings();
    const struct { ButtonResult result; const char* name; } RESULTS[] = {
        {ButtonResult::Listening, "listening"}, {ButtonResult::Cancelled, "cancelled"}, {ButtonResult::Stopped, "stopped"}, {ButtonResult::Muted, "muted"},
        {ButtonResult::NoMicrophones, "no_microphones"}, {ButtonResult::Busy, "busy"}, {ButtonResult::Offline, "offline"}};
    for (const ButtonOrigin o : {ButtonOrigin::Button, ButtonOrigin::Web, ButtonOrigin::Ha, ButtonOrigin::Mqtt}) {
        const bool virtual_press = o != ButtonOrigin::Button;
        for (const auto& k : RESULTS) {
            advance_clock(500000);
            CHECK(press(o, k.result) == k.name);
            CHECK(s_calls == 1 && s_remote == virtual_press);
            CHECK(s_light == (virtual_press && k.result == ButtonResult::Listening)); // turns on only if it really listens
            CHECK(s_refusals == (k.result == ButtonResult::Muted));
        }
        for (const State s : {State::Boot, State::Setup, State::Updating}) {
            s_state = s;
            advance_clock(500000);
            CHECK(press(o) == "busy" && s_calls == 0);
        }
        s_state = State::Idle;
    }
    // One virtual press every 500 ms, counting all channels together; the real button has no limit.
    advance_clock(500000);
    CHECK(press(ButtonOrigin::Web) == "listening");
    advance_clock(499999);
    CHECK(press(ButtonOrigin::Mqtt) == "busy" && s_calls == 0);
    CHECK(press(ButtonOrigin::Button, ButtonResult::Cancelled) == "cancelled");
    advance_clock(1); // the refused press does not extend the wait
    CHECK(press(ButtonOrigin::Ha) == "listening");
}
