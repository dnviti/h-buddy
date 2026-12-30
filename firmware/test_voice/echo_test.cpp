// Echo reference aligned even when blocks are lost, delay measurement, cutting into blocks.
#include <cmath>
#include <deque>
#include <random>
#include <string>
#include <vector>

#include "slicer.h"
#include "aligner.h"
#include "wake_words.h"
#include "block_counter.h"
#include "check.h"
#include "echo_test.h"
#include "realtime.h"

using namespace voice;

namespace {

int16_t value(uint32_t block, size_t i) { return int16_t((block * 131 + i * 7) % 30000 + 1); }

// Speakers and microphones as in the firmware: DMA queues of 4 blocks, tasks that now and then arrive late. The microphone
// hears what the speakers really play: the reference must be identical, block by block.
void with_delays() {
    std::mt19937 g(4);
    for (const int hiccups : {0, 30, 8}) { // 0 = never, n = once in n
        Aligner a;
        constexpr uint32_t kQueue = 4;
        std::deque<std::array<int16_t, kBlock>> speakers(kQueue), air;
        uint32_t written = 0, skipped = 0, read_count = 0, lost = 0;
        int speakers_stalled = 0, listener_stalled = 0;
        long compared = 0;
        for (uint32_t t = 0; t < 20000; ++t) {
            // The hardware: plays a block, or silence if nobody wrote in time.
            std::array<int16_t, kBlock> current{};
            if (!speakers.empty()) {
                current = speakers.front();
                speakers.pop_front();
            }
            air.push_back(current);
            if (air.size() > 6) { // the microphone queue overflows: the oldest one is lost
                air.pop_front();
                ++lost;
            }
            if (hiccups != 0 && speakers_stalled == 0 && g() % unsigned(hiccups) == 0) speakers_stalled = int(g() % 9);
            if (hiccups != 0 && listener_stalled == 0 && g() % unsigned(hiccups) == 0) listener_stalled = int(g() % 12);
            if (speakers_stalled > 0) {
                --speakers_stalled;
            } else {
                while (speakers.size() < kQueue) {
                    // The block written now plays after those already in the queue.
                    const uint32_t when = t + 1 + uint32_t(speakers.size());
                    skipped = when - written;
                    std::array<int16_t, kBlock> b;
                    for (size_t i = 0; i < kBlock; ++i) b[i] = value(written, i);
                    a.play(when, b.data());
                    speakers.push_back(b);
                    ++written;
                }
            }
            if (listener_stalled > 0) {
                --listener_stalled;
                continue;
            }
            while (!air.empty()) {
                const uint32_t when = read_count++ + lost;
                std::array<int16_t, kBlock> ref;
                a.take(when, ref.data());
                CHECK(ref == air.front(), "block %u, skipped %u, lost %u", when, skipped, lost);
                air.pop_front();
                ++compared;
            }
        }
        std::printf("   aligned %ld blocks, %u lost by the microphones\n", compared, lost);
    }
}

void measured_delay() {
    std::mt19937 g(5);
    std::normal_distribution<double> n(0, 1);
    std::vector<double> x(16000);
    double before = 0;
    for (double& v : x) v = before = 0.9 * before + n(g); // spectrum similar to music
    for (const int actual : {0, 3, 47, 200, 640}) {
        std::vector<int16_t> r(x.size()), m(x.size());
        for (size_t i = 0; i < x.size(); ++i) {
            r[i] = int16_t(2000 * x[i]);
            const double direct = i >= size_t(actual) ? x[i - size_t(actual)] : 0;
            const double wall = i >= size_t(actual + 90) ? x[i - size_t(actual + 90)] : 0;
            m[i] = int16_t(800 * (-direct + 0.4 * wall + n(g))); // speaker in opposite phase, echo and noise
        }
        const auto t = measure_delay(r.data(), m.data(), r.size(), 800);
        CHECK(t.samples == actual && t.confidence > 0.4f, "%d instead of %d (%.2f)", t.samples, actual, double(t.confidence));
    }
    std::vector<int16_t> zeros(2000);
    CHECK(measure_delay(zeros.data(), zeros.data(), zeros.size(), 100).confidence == 0);
}

// As from the bench: four microphones with known delay and level, one disconnected, and the reference.
void echo_from_bench() {
    std::mt19937 g(9);
    std::normal_distribution<double> noise(0, 1);
    constexpr size_t kFive = 5, kN = Recorder::kSamples;
    const int delays[4] = {5, 12, -7, 0};
    const double levels[4] = {0.5, 0.1, 0.25, 0.0};
    std::vector<double> x(kN + 400);
    for (double& v : x) v = 700 * noise(g);
    std::vector<int16_t> memory(kFive * kN), block(kFive * kBlock);
    Recorder r;
    r.block(block.data()); // not requested: touches nothing
    CHECK(!r.ready());
    r.begin(memory.data(), kFive);
    for (size_t b = 0; b < kN / kBlock; ++b) {
        CHECK(!r.ready());
        for (size_t i = 0; i < kBlock; ++i) {
            const int t = int(b * kBlock + i) + 200;
            for (size_t c = 0; c < 4; ++c) block[kFive * i + c] = int16_t(-levels[c] * x[size_t(t - delays[c])] + 20 * noise(g));
            block[kFive * i + 4] = int16_t(x[size_t(t)]);
        }
        r.block(block.data());
    }
    CHECK(r.ready());
    for (size_t c = 0; c < 4; ++c) {
        const MicEcho e = measure_echo(&memory[4 * kN], &memory[c * kN], kN);
        CHECK(e.heard == (c != 3), "microphone %zu", c);
        if (!e.heard) continue;
        CHECK(std::fabs(double(e.delay_ms) - delays[c] / 16.0) < 0.001, "%zu: %g ms", c, double(e.delay_ms));
        CHECK(std::fabs(double(e.attenuation_db) + 20 * std::log10(levels[c])) < 0.5, "%zu: %g dB", c, double(e.attenuation_db));
    }
    r.begin(memory.data(), kFive);
    r.quit();
    for (size_t b = 0; b < 100; ++b) r.block(block.data());
    CHECK(!r.ready());
}

void slices() {
    for (const size_t chunk : {size_t(1), size_t(100), size_t(160), size_t(512)}) {
        Slicer<512> f;
        std::vector<int16_t> x[kPaths];
        size_t sent = 0, read_count = 0;
        while (sent < 20000) {
            const int16_t* p[kPaths];
            for (size_t c = 0; c < kPaths; ++c) {
                x[c].resize(chunk);
                for (size_t i = 0; i < chunk; ++i) x[c][i] = int16_t((sent + i) * (c + 1));
                p[c] = x[c].data();
            }
            CHECK(f.add(p, kPaths, chunk));
            sent += chunk;
            std::array<const int16_t*, kPaths> b;
            while (f.next(b)) {
                bool correct = true;
                for (size_t c = 0; c < kPaths; ++c)
                    for (size_t i = 0; i < kBlock; ++i) correct &= b[c][i] == int16_t((read_count + i) * (c + 1));
                CHECK(correct, "chunks of %zu", chunk);
                read_count += kBlock;
            }
            CHECK(sent - read_count < kBlock);
        }
    }
}

// Controller notifications: some late, some lost during flash writes, clocks differing by 30 parts per million.
void counter() {
    std::mt19937 g(4);
    const auto dice = [&g](uint32_t n) { return g() % n; };
    for (const double period : {10000.0, 10000.3, 9999.7}) {
        BlockCounter c;
        c.start_at(1'000'000);
        int64_t counted = 0, wrong = 0, lost = 0;
        double held = 0; // until when the notifications wait
        int64_t last = 0;
        for (int64_t k = 1; k <= 2'000'000; ++k) { // more than five hours
            const double actual = 1e6 + period * double(k), ready = std::max(actual, held);
            if (dice(2000) == 0) held = actual + 100 + dice(60'000);
            if (std::max(actual + period, held) == ready) { // the next one arrives together: of the two only one notification is left
                ++lost;
                continue;
            }
            counted += c.notification(int64_t(ready) + dice(20));
            if (counted != k) ++wrong;
            last = k;
        }
        CHECK(counted == last && lost > 1000, "counted %lld of %lld, lost %lld", (long long)counted, (long long)last, (long long)lost);
        CHECK(wrong < 50, "%lld", (long long)wrong); // a moment before the correction
    }
}

void realtime() {
    const auto pass = [](Realtime& t, int n, Window f) {
        while (n-- > 0) t.update(f);
        return t.pace();
    };
    const Window healthy{{60, 70}, 0, 0, 0.9f}, full{{40, 90}, 0, 0, 0.8f}, losing{{70, 80}, 3, 0, 0.8f}, gaps{{50, 50}, 0, 1, 0.8f}, queue{{50, 50}, 0, 0, 0.05f};
    for (const Window& f : {losing, gaps, queue}) {
        Realtime t;
        CHECK(pass(t, 10, healthy) == Pace::Ok);
        CHECK(pass(t, 1, f) == Pace::Ok); // a single hiccup raises no alarm
        CHECK(pass(t, 1, healthy) == Pace::Ok && pass(t, 1, f) == Pace::Ok);
        CHECK(pass(t, 1, f) == Pace::Overrun);
        CHECK(pass(t, 5, healthy) == Pace::Overrun && pass(t, 1, healthy) == Pace::Ok);
    }
    Realtime t;
    CHECK(pass(t, 2, full) == Pace::AtLimit && pass(t, 2, losing) == Pace::Overrun && pass(t, 6, full) == Pace::AtLimit);
}

template <typename T>
std::vector<T> read_file(const std::string& name) {
    FILE* f = std::fopen(name.c_str(), "rb");
    CHECK(f != nullptr, "%s", name.c_str());
    std::fseek(f, 0, SEEK_END);
    std::vector<T> v(size_t(std::ftell(f)) / sizeof(T));
    std::rewind(f);
    CHECK(std::fread(v.data(), sizeof(T), v.size(), f) == v.size());
    std::fclose(f);
    return v;
}

// Four separated voices: the wake word is in only one, and that one must trigger.
void right_voice() {
    const std::string base = "../components/voice/";
    const auto model = read_file<uint8_t>(base + "models/okay_nabu.tflite"), human = read_file<uint8_t>(base + "models/human_voice.tflite");
    const auto clip = read_file<int16_t>(base + "sample/okay_nabu.pcm");
    constexpr size_t kPerChannel = 48 * 1024;
    alignas(16) static uint8_t memory[kChannels * kPerChannel];
    static WakeWords words;
    std::mt19937 g(8);
    for (size_t who = 0; who < kChannels; ++who) {
        CHECK(words.open({"p", "p", model.data(), 217, 5}, {"v", "v", human.data(), 128, 5}, memory, kPerChannel, kChannels));
        std::vector<int16_t> x[kChannels];
        int triggers = 0;
        for (size_t t = 0; t + kBlock <= 24000 + clip.size(); t += kBlock) {
            std::array<const int16_t*, kChannels> p;
            for (size_t c = 0; c < kChannels; ++c) {
                x[c].assign(kBlock, 0);
                for (size_t i = 0; i < kBlock; ++i) {
                    const int voice = t + i >= 24000 ? clip[t + i - 24000] : 0;
                    // A residue at -20 dB remains on the other channels: the real separation is not perfect.
                    x[c][i] = int16_t((c == who ? voice : voice / 10) + int(g() % 40) - 20);
                }
                p[c] = x[c].data();
            }
            const auto e = words.process(p);
            if (!e.triggered) continue;
            ++triggers;
            CHECK(e.channel == who, "%zu instead of %zu", e.channel, who);
            words.reset();
        }
        CHECK(triggers == 1, "%d", triggers);
    }
}

} // namespace

int main() {
    with_delays();
    measured_delay();
    slices();
    echo_from_bench();
    counter();
    realtime();
    right_voice();
    return passed();
}
