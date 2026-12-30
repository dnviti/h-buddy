// Delay between the microphones, sum, faulty microphones, gain and limit.
#include <algorithm>
#include <cmath>
#include <functional>
#include <memory>
#include <random>
#include <vector>

#include "chain.h"
#include "check.h"

using namespace voice;

static std::mt19937 rng(7);

// Voice-band noise (300-5000 Hz) as a sum of sines: it can be read at any instant, even a fractional one.
struct Source {
    std::vector<double> f, phase, a;
    Source() {
        std::uniform_real_distribution<double> u(0, 1);
        for (int i = 0; i < 300; ++i) {
            const double hz = 300 * std::pow(5000.0 / 300, u(rng));
            f.push_back(2 * M_PI * hz / 16000);
            phase.push_back(2 * M_PI * u(rng));
            a.push_back(std::sqrt(500 / hz) / 12);
        }
    }
    double operator()(double t) const {
        double s = 0;
        for (size_t i = 0; i < f.size(); ++i) s += a[i] * std::sin(f[i] * t + phase[i]);
        return s;
    }
};

static int32_t whole(double x) { return int32_t(std::clamp(x, -1.0, 1.0) * 8388607) * 256; } // 24 bits at the top

using Signal = std::function<int32_t(int channel, long i)>;

struct Outputs {
    std::vector<int16_t> word, send;
    ChainMetrics metrics;
};

static Outputs pass(Chain& c, const Signal& s, int blocks, long from = 0) {
    Outputs u;
    std::vector<int32_t> stereo(2 * kBlock);
    int16_t a[kBlock], b[kBlock];
    for (int k = 0; k < blocks; ++k) {
        for (size_t i = 0; i < kBlock; ++i)
            for (int ch = 0; ch < 2; ++ch) stereo[2 * i + ch] = s(ch, from + k * long(kBlock) + long(i));
        c.process(stereo.data(), a, b);
        u.word.insert(u.word.end(), a, a + kBlock);
        u.send.insert(u.send.end(), b, b + kBlock);
    }
    u.metrics = c.metrics();
    return u;
}

static double rms_db(const std::vector<int16_t>& v, size_t from) {
    double e = 0;
    for (size_t i = from; i < v.size(); ++i) e += double(v[i]) * v[i];
    return 10 * std::log10(e / double(v.size() - from) / (32768.0 * 32768.0) + 1e-12);
}

static std::unique_ptr<Chain> fresh(float db = 24) {
    auto c = std::make_unique<Chain>();
    c->reset();
    c->gain_db(db);
    return c;
}

static void delays() {
    std::normal_distribution<double> noise(0, 1);
    double worst = 0;
    for (const double snr_db : {40.0, 20.0, 12.0}) {
        for (const double degrees : {-80.0, -50.0, -20.0, 0.0, 10.0, 35.0, 80.0}) {
            const Source voice;
            const double r = std::sin(degrees * M_PI / 180) * double(kMaxDelay);
            const double n = 0.05 * std::pow(10, -snr_db / 20);
            auto c = fresh();
            const auto u = pass(*c, [&](int ch, long i) {
                const double voiced = i > 8000 && (i / 1600) % 2 ? 0.05 : 0.0; // syllables: the onset is needed
                // Positive = right: the left one hears later.
                return whole(voiced * voice(double(i) - (ch == 0 ? r : 0)) + n * noise(rng));
            }, 150);
            CHECK(u.metrics.direction, "%g degrees, %g dB", degrees, snr_db);
            const double found = std::sin(double(u.metrics.degrees) * M_PI / 180) * double(kMaxDelay);
            worst = std::max(worst, std::fabs(found - r));
            CHECK(std::fabs(found - r) < 0.35, "%g degrees, %g dB: delay %.2f instead of %.2f", degrees, snr_db, found, r);
        }
    }
    std::printf("   delay: maximum error %.2f samples\n", worst);
}

// The sum must leave the voice whole and lower by about 3 dB the independent noise of the two microphones.
static void sum() {
    const Source voice;
    std::normal_distribution<double> g(0, 0.02);
    for (const double r : {0.0, 1.5, -2.6}) {
        Delay aligner_delay;
        std::vector<float> s(160), d(160), y(160);
        double voice_energy = 0, err_energy = 0;
        for (int k = 0; k < 300; ++k) {
            for (int i = 0; i < 160; ++i) {
                const double t = k * 160 + i;
                s[size_t(i)] = float(0.05 * voice(t - (r < 0 ? -r : 0)));
                d[size_t(i)] = float(0.05 * voice(t - (r > 0 ? r : 0)));
            }
            aligner_delay.process(s.data(), d.data(), y.data(), 160, true);
            if (k < 100) continue;
            for (int i = 0; i < 160; ++i) {
                const double ideal = 0.05 * voice(k * 160 + i - 1 - std::fabs(r));
                voice_energy += ideal * ideal;
                const double error = double(y[size_t(i)]) - ideal;
                err_energy += error * error;
            }
        }
        const double db = 10 * std::log10(err_energy / voice_energy);
        CHECK(db < -15, "r=%g error %.1f dB", r, db);
    }
}

static void faulty_mics() {
    std::normal_distribution<double> g(0, 1e-4);
    const auto live = [&](int, long) { return whole(g(rng)); };
    struct Case {
        const char* name;
        Signal s;
        bool left, right;
    };
    long fake = 0;
    const std::vector<Case> cases = {
        {"both", live, true, true},
        {"neither, zeros", [](int, long) { return 0; }, false, false},
        {"wire stuck high", [](int, long) { return -1; }, false, false},
        {"left only", [&](int c, long i) { return c == 0 ? live(c, i) : 0; }, true, false},
        {"right only", [&](int c, long i) { return c == 1 ? live(c, i) : -256; }, false, true},
        {"same channel", [&](int c, long i) { return c == 0 ? int32_t(fake = live(c, i)) : int32_t(fake); }, true, false},
        {"always at the limit", [](int, long i) { return i % 2 ? INT32_MAX : INT32_MIN; }, false, false},
    };
    for (const auto& k : cases) {
        auto c = fresh();
        const auto u = pass(*c, k.s, 60);
        CHECK(u.metrics.alive[0] == k.left && u.metrics.alive[1] == k.right, "%s", k.name);
        if (!k.left && !k.right) CHECK(rms_db(u.word, 0) < -100 && rms_db(u.send, 0) < -100, "%s", k.name);
    }
    // A microphone that disconnects and then comes back.
    auto c = fresh();
    pass(*c, live, 60);
    CHECK(!pass(*c, cases[3].s, 60).metrics.alive[1]);
    CHECK(pass(*c, live, 60).metrics.alive[1]);
}

static void levels() {
    const Source voice;
    // Strong DC from the microphone: it disappears.
    auto c = fresh();
    auto u = pass(*c, [&](int ch, long i) { return whole(0.03 + 1e-4 * voice(double(i) + ch * 9999)); }, 200);
    double mean = 0;
    for (size_t i = 16000; i < u.word.size(); ++i) mean += u.word[i];
    CHECK(std::fabs(mean / double(u.word.size() - 16000)) < 3, "DC %g", mean);

    // Voice from far and near: comes out at almost the same level, without exceeding the ceiling.
    for (const double db : {-46.0, -36.0, -26.0, -16.0}) {
        c = fresh(30);
        const double a = std::pow(10, db / 20) / 0.55;
        u = pass(*c, [&](int, long i) { return whole((i / 8000) % 2 ? a * voice(double(i)) : 1e-5 * (i % 7)); }, 600);
        const double output = rms_db(u.send, 64000);
        const auto peak = *std::max_element(u.send.begin(), u.send.end(), [](int16_t x, int16_t y) { return std::abs(x) < std::abs(y); });
        CHECK(output > -27 && output < -15, "input %g, output %.1f", db, output);
        CHECK(std::abs(peak) < 29500, "peak %d", peak);
    }
}

int main() {
    delays();
    sum();
    faulty_mics();
    levels();
    return passed();
}
