// Mixer at 48 kHz: filter from 16 kHz, ducking and recovery from every dialogue exit, limit, external output.
#include <algorithm>
#include <cmath>
#include <functional>
#include <memory>
#include <vector>

#include "dialogue.h"
#include "mixer.h"
#include "check.h"
#include "resample.h"

using namespace voice;

namespace {

constexpr size_t kBuffer = 48 * 2 * 150; // 150 ms

double level(const std::vector<int16_t>& v, size_t from, size_t a) {
    double e = 0;
    for (size_t i = from; i < a; ++i) e += double(v[i]) * v[i];
    return std::sqrt(e / double(a - from)) / 32767;
}

// Endless music tone: fills the buffer at every block, like a fast network.
struct Musician {
    double hz = 1000, amplitude = 0.5;
    size_t offset = 0;
    void fill(Music& m) {
        std::vector<int16_t> v;
        for (size_t n = std::min<size_t>(m.space(), 960); n > 0; n = std::min<size_t>(m.space(), 960)) {
            v.resize(2 * n);
            for (size_t i = 0; i < n; ++i) v[2 * i] = v[2 * i + 1] = int16_t(32767 * amplitude * std::sin(2 * M_PI * hz * double(offset + i) / 48000));
            CHECK(m.write(v.data(), n) == n);
            offset += n;
        }
    }
};

struct Room final : Commands {
    std::vector<int16_t> memory = std::vector<int16_t>(kBuffer);
    std::unique_ptr<Mixer> m = std::make_unique<Mixer>();
    Musician musician;
    Dialogue d{*this};
    Situation s;
    uint32_t t = 1000;
    std::vector<int16_t> output; // left channel

    Room() {
        s.ready = s.mics = s.removes_echo = true;
        d.sounds(false); // only the music is measured
        m->volume(100, 100);
        m->music().level_during(0.1f);
        m->music().open(memory.data(), memory.size());
        advance(300);
    }
    bool begin(const char*) override { return true; }
    void end_audio() override {}
    void cancel() override {}
    void prepare_answer() override {}
    void end_answer() override {}
    void stop_answer() override {}
    void play(Sound, bool) override {}
    void mics(bool) override {} // the error sound would cover the measurement

    void advance(uint32_t ms) {
        int16_t x[2 * kOutputBlock];
        for (uint32_t i = 0; i < ms; i += 10) {
            d.step(s, t += 10);
            m->music().duck(d.conversation());
            m->music().silenced(d.music_silenced());
            musician.fill(m->music());
            m->generate(x, nullptr);
            for (size_t k = 0; k < kOutputBlock; ++k) output.push_back(x[2 * k]);
        }
    }
    void e(Event x) { d.event(x, t); }
    void press() { d.button(false, t); }
    double current() const { return level(output, output.size() - 4800, output.size()); } // last 100 ms
    int max_step() const {
        int maximum = 0;
        for (size_t i = 1; i < output.size(); ++i) maximum = std::max(maximum, std::abs(output[i] - output[i - 1]));
        return maximum;
    }
};

void every_exit() {
    struct Exit {
        const char* name;
        std::function<void(Room&)> f;
    };
    const auto speaking = [](Room& x) {
        x.e(Event::Thinking);
        x.e(Event::AnswerBegin);
        x.s.queue_empty = x.s.answer_finished = false;
        x.advance(1000);
    };
    const auto finish = [](Room& x) { x.s.queue_empty = x.s.answer_finished = true; };
    const std::vector<Exit> exits = {
        {"answer finished", [&](Room& x) { speaking(x); x.e(Event::AnswerEnd); finish(x); }},
        {"listen again and silence", [&](Room& x) {
             speaking(x);
             x.e(Event::AnswerEndListenAgain);
             finish(x);
             x.advance(1000);
             CHECK(x.d.phase() == Phase::Listening && x.current() == 0); // it may be a confirmation: real silence
             x.e(Event::HeardNothing);
         }},
        {"interrupted by voice, then cancelled", [&](Room& x) { speaking(x); x.e(Event::WakeWord); x.advance(500); CHECK(x.current() < 0.04); x.press(); }},
        {"button while listening", [](Room& x) { x.press(); }},
        {"button while thinking", [](Room& x) { x.e(Event::Thinking); x.advance(200); x.press(); }},
        {"button while speaking", [&](Room& x) { speaking(x); x.press(); }},
        {"stop from the page", [&](Room& x) { speaking(x); x.e(Event::Stop); }},
        {"error while listening", [](Room& x) { x.e(Event::Error); }},
        {"error while thinking", [](Room& x) { x.e(Event::Thinking); x.e(Event::Error); }},
        {"error while speaking", [&](Room& x) { speaking(x); x.e(Event::Error); }},
        {"network down while listening", [](Room& x) { x.s.ready = false; }},
        {"network down while thinking", [](Room& x) { x.e(Event::Thinking); x.s.ready = false; }},
        {"network down while speaking", [&](Room& x) { speaking(x); x.s.ready = false; }},
        {"microphones switched off while listening", [](Room& x) { x.d.mute(true, x.t); }},
        {"microphones faulty while listening", [](Room& x) { x.s.mics = false; }},
        {"update", [](Room& x) { x.s.blocked = true; }},
        {"nobody answers", [](Room& x) { x.advance(Dialogue::kListening + Dialogue::kThinking + 100); }},
        {"answer halfway", [&](Room& x) { speaking(x); x.s.queue_empty = true; x.advance(Dialogue::kEmpty + 100); }},
        {"speakers that do not finish", [&](Room& x) { speaking(x); x.e(Event::AnswerEnd); x.advance(Dialogue::kLast + 100); }},
    };
    for (const Exit& u : exits) {
        Room x;
        const double full_level = x.current();
        CHECK(full_level > 0.28, "%g", full_level);
        const uint32_t position = x.m->music().position_ms(), from = x.t;
        x.e(Event::WakeWord);
        x.advance(160);
        x.advance(100);
        CHECK(std::fabs(x.current() / full_level - 0.1) < 0.005, "%s: %g", u.name, x.current() / full_level);
        u.f(x);
        x.advance(Dialogue::kError + 900);
        CHECK(!x.d.conversation(), "%s", u.name);
        CHECK(std::fabs(x.current() / full_level - 1) < 0.01, "%s: comes back to %g", u.name, x.current() / full_level);
        // The music has not stopped, has lost no pieces and no ramp has clicked (tone alone: 1908).
        CHECK(x.m->music().position_ms() - position == x.t - from && x.m->music().underruns() == 0, "%s", u.name);
        CHECK(x.max_step() < 1960, "%s: step %d", u.name, x.max_step());
    }
    std::printf("   the music comes back from %zu exits out of %zu\n", exits.size(), exits.size());
}

void ramp_times() {
    Room x;
    const double full_level = x.current();
    x.e(Event::WakeWord);
    const size_t down = x.output.size();
    x.advance(400);
    x.press();
    const size_t up = x.output.size();
    x.advance(1200);
    const auto when = [&](size_t from, auto cond) {
        for (size_t i = from; i + 480 <= x.output.size(); i += 480)
            if (cond(level(x.output, i, i + 480) / full_level)) return double(i + 480 - from) / 48;
        return 1e9;
    };
    const double fall = when(down, [](double r) { return r < 0.105; }), rise = when(up, [](double r) { return r > 0.99; });
    CHECK(fall >= 140 && fall <= 170 && rise >= 700 && rise <= 830, "%g %g", fall, rise);
    std::printf("   goes down in %.0f ms, comes back in %.0f ms\n", fall, rise);
}

void pause_and_end() {
    Room x;
    x.m->music().pause(true);
    x.advance(200);
    CHECK(x.current() == 0);
    const uint32_t halted = x.m->music().position_ms();
    x.e(Event::WakeWord); // a dialogue during the pause does not restart it
    x.advance(500);
    x.press();
    x.advance(1000);
    CHECK(x.current() == 0 && x.m->music().position_ms() == halted && x.m->music().paused());
    x.m->music().pause(false);
    x.advance(300);
    CHECK(x.current() > 0.28 && x.m->music().underruns() == 0 && x.max_step() < 1960);
    x.m->music().end();
    x.advance(400);
    CHECK(x.m->music().finished() && x.current() == 0);
    x.m->music().close();
    x.m->music().open(x.memory.data(), x.memory.size());
    x.advance(300);
    x.m->music().stop();
    x.advance(20);
    CHECK(x.m->music().finished());
}

// Voice and music together at full: the sum stays under the ceiling and the voice is not lost.
void sum() {
    Room x;
    x.musician.amplitude = 1.0;
    x.m->music().level_during(1.0f); // the worst case: no ducking
    std::vector<int16_t> memory(16000), voice(16000);
    for (size_t i = 0; i < voice.size(); ++i) voice[i] = int16_t(32000 * std::sin(0.15 * double(i)));
    x.m->voice().open(memory.data(), memory.size());
    x.m->voice().write(voice.data(), voice.size());
    x.advance(900);
    int peak = 0;
    for (const int16_t v : x.output) peak = std::max(peak, std::abs(int(v)));
    CHECK(peak > 25000 && peak < 29500, "%d", peak);
}

void resampling() {
    const auto answer = [](double hz) { // amplitude at 48 kHz of a 16 kHz tone, and that of the image at 16000-hz
        Upsample up_;
        float x[160], y[480];
        double c = 0, s = 0, ci = 0, yes = 0;
        for (int b = 0; b < 100; ++b) {
            for (int i = 0; i < 160; ++i) x[i] = float(std::sin(2 * M_PI * hz * (b * 160 + i) / 16000));
            up_(x, y, 160);
            if (b < 10) continue;
            for (int i = 0; i < 480; ++i) {
                const double n = (b * 480 + i) / 48000.0;
                c += double(y[i]) * std::cos(2 * M_PI * hz * n), s += double(y[i]) * std::sin(2 * M_PI * hz * n);
                ci += double(y[i]) * std::cos(2 * M_PI * (16000 - hz) * n), yes += double(y[i]) * std::sin(2 * M_PI * (16000 - hz) * n);
            }
        }
        const double k = 2.0 / (90 * 480);
        return std::pair(20 * std::log10(std::hypot(c, s) * k), 20 * std::log10(std::hypot(ci, yes) * k + 1e-9));
    };
    for (const double hz : {200.0, 1000.0, 3000.0, 5000.0}) {
        const auto [pass, image] = answer(hz);
        CHECK(std::fabs(pass) < 0.3 && image < -60, "%g Hz: %.2f dB, image %.1f", hz, pass, image);
    }
    std::printf("   from 16 to 48 kHz: at 6 kHz %.1f dB, image %.1f dB\n", answer(6000).first, answer(6000).second);

    // Round trip: the echo reference is the played voice, delayed.
    Upsample up_;
    Downsample down;
    double error = 0, signal = 0;
    std::vector<float> before;
    for (int b = 0; b < 50; ++b) {
        float x[160], y[480], z[160];
        for (int i = 0; i < 160; ++i) x[i] = float(std::sin(0.3 * (b * 160 + i)) + 0.5 * std::sin(0.071 * (b * 160 + i)));
        before.insert(before.end(), x, x + 160);
        up_(x, y, 160);
        down(y, z, 160);
        for (int i = 0; b > 2 && i < 160; ++i) {
            // Total delay 47 samples at 48 kHz = 15 and 2/3 at 16 kHz.
            const double n = b * 160 + i - 47.0 / 3;
            const double ideal = std::sin(0.3 * n) + 0.5 * std::sin(0.071 * n);
            error += (double(z[i]) - ideal) * (double(z[i]) - ideal);
            signal += ideal * ideal;
        }
    }
    CHECK(10 * std::log10(error / signal) < -35, "%.1f", 10 * std::log10(error / signal));
}

// A listening started from far away is audible even at volume zero; the other sounds are not.
void notice_at_volume_zero() {
    for (const bool always : {false, true}) {
        Mixer m;
        m.volume(0, 100);
        std::vector<int16_t> x(2 * kOutputBlock), whole_output;
        m.play(Sound::Listening, always);
        for (int i = 0; i < 40; ++i) {
            m.generate(x.data(), nullptr);
            whole_output.insert(whole_output.end(), x.begin(), x.end());
        }
        CHECK((level(whole_output, 0, 9600) > 0.003) == always, "%g", level(whole_output, 0, 9600));
        CHECK(level(whole_output, whole_output.size() - 9600, whole_output.size()) == 0);
    }
}

// Bench tones: right speaker even with the output in mono, fixed duration and volume.
void tones() {
    for (const uint8_t volume : {0, 100})
        for (const bool mono : {false, true})
            for (const Sound s : {Sound::ToneLeft, Sound::ToneRight, Sound::ToneBoth}) {
                Mixer m;
                m.volume(volume, 100);
                m.mono(mono);
                std::vector<int16_t> x(2 * kOutputBlock), left, right;
                for (int i = 0; i < 20; ++i) m.generate(x.data(), nullptr);
                m.play_fixed(s);
                for (int i = 0; i < 320; ++i) {
                    m.generate(x.data(), nullptr);
                    for (size_t k = 0; k < kOutputBlock; ++k) left.push_back(x[2 * k]), right.push_back(x[2 * k + 1]);
                }
                const double a = level(left, 48000, 96000), b = level(right, 48000, 96000);
                const double expected = 0.35 / std::sqrt(2) * double(gain_from_volume(60)) * 0.89;
                CHECK(std::fabs(a / expected - (s == Sound::ToneRight ? 0 : 1)) < 0.03, "left %g, expected %g", a, expected);
                CHECK(std::fabs(b / expected - (s == Sound::ToneLeft ? 0 : 1)) < 0.03, "right %g, expected %g", b, expected);
                CHECK(level(left, 48 * 3100, left.size()) == 0 && level(right, 48 * 3100, right.size()) == 0);
            }
}

// Microphones at 16 kHz instead of 48: same delay as the reference, within a fifth of a sample and never ahead.
void reduced_clock() {
    Downsample down;
    Lag lag;
    std::vector<int16_t> a, b;
    std::array<float, kOutputBlock> x;
    std::array<float, kBlock> sparse, y;
    size_t t = 0;
    for (int k = 0; k < 50; ++k) {
        for (float& v : x) v = float(8000 * std::sin(2 * M_PI * 1000 * double(t++) / 48000));
        for (size_t i = 0; i < kBlock; ++i) sparse[i] = x[3 * i];
        down(x.data(), y.data(), kBlock);
        a.insert(a.end(), y.begin(), y.end());
        lag(sparse.data(), y.data(), kBlock);
        b.insert(b.end(), y.begin(), y.end());
    }
    const auto phase = [](const std::vector<int16_t>& v) {
        double s = 0, c = 0;
        for (size_t i = 1600; i < v.size(); ++i) s += v[i] * std::sin(2 * M_PI * double(i) / 16), c += v[i] * std::cos(2 * M_PI * double(i) / 16);
        return std::atan2(c, s) * 16 / (2 * M_PI);
    };
    const double after = std::remainder(phase(a) - phase(b), 16);
    CHECK(after > 0 && after < 0.2, "%g samples", after);
}

void external_output() {
    Room x;
    x.m->music_external(true);
    x.advance(200);
    CHECK(x.current() == 0); // the speakers are silent, the music waits for whoever pulls it
    const uint32_t p = x.m->music().position_ms();
    std::vector<int16_t> outside;
    int16_t b[2 * kOutputBlock];
    const auto take = [&](int n) {
        outside.clear();
        while (n-- > 0) {
            x.musician.fill(x.m->music());
            x.m->pull_music(b);
            for (size_t i = 0; i < kOutputBlock; ++i) outside.push_back(b[2 * i]);
        }
        return level(outside, outside.size() - 480, outside.size());
    };
    const double full_level = take(30);
    CHECK(x.m->music().position_ms() == p + 300 && full_level > 0.28);
    x.m->music().duck(true);
    CHECK(std::fabs(take(20) / full_level - 0.1) < 0.005);
}

} // namespace

int main() {
    every_exit();
    ramp_times();
    pause_and_end();
    sum();
    resampling();
    external_output();
    notice_at_volume_zero();
    tones();
    reduced_clock();
    return passed();
}
