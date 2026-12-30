// Queue under load, stuttering network, volume without steps, fades, limit, sounds.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <memory>
#include <random>
#include <thread>
#include <vector>

#include "check.h"
#include "mixer.h"

using namespace voice;

namespace {

constexpr size_t kMemory = 18000;

struct Bench {
    std::vector<int16_t> memory = std::vector<int16_t>(kMemory);
    std::unique_ptr<Mixer> m = std::make_unique<Mixer>();
    Player* r = &m->voice();
    std::vector<int16_t> left, right;
    void blocks(int n) {
        int16_t s[2 * kOutputBlock];
        while (n-- > 0) {
            m->generate(s, nullptr);
            for (size_t i = 0; i < kOutputBlock; ++i) {
                left.push_back(s[2 * i]);
                right.push_back(s[2 * i + 1]);
            }
        }
    }
    int max_step(size_t from = 0) const {
        int x = 0;
        for (size_t i = std::max<size_t>(from, 1); i < left.size(); ++i) x = std::max(x, std::abs(left[i] - left[i - 1]));
        return x;
    }
    int peak(size_t from, size_t a) const {
        int x = 0;
        for (size_t i = from; i < a; ++i) x = std::max({x, std::abs(int(left[i])), std::abs(int(right[i]))});
        return x;
    }
};

std::vector<int16_t> tone(double hz, double amplitude, size_t n) {
    std::vector<int16_t> v(n);
    for (size_t i = 0; i < n; ++i) v[i] = int16_t(amplitude * 32767 * std::sin(2 * M_PI * hz * double(i) / 16000));
    return v;
}

// Two real tasks, chunks of random size: no sample lost, duplicated or out of place.
void queue_under_load() {
    RingBuffer queue;
    std::vector<int16_t> memory(997);
    queue.attach(memory.data(), memory.size());
    constexpr uint32_t kTotal = 5'000'000;
    std::thread writer([&] {
        std::mt19937 g(1);
        std::vector<int16_t> chunk;
        for (uint32_t n = 0; n < kTotal;) {
            chunk.resize(std::min<size_t>(1 + g() % 700, kTotal - n));
            for (size_t i = 0; i < chunk.size(); ++i) chunk[i] = int16_t(n + i);
            n += uint32_t(queue.write(chunk.data(), chunk.size()));
        }
    });
    std::mt19937 g(2);
    std::vector<int16_t> read_back(400);
    uint32_t n = 0;
    bool correct = true;
    while (n < kTotal) {
        const size_t k = queue.read(read_back.data(), 1 + g() % 400);
        for (size_t i = 0; i < k; ++i) correct &= read_back[i] == int16_t(n + i);
        n += uint32_t(k);
    }
    writer.join();
    CHECK(correct && queue.filled() == 0);
    queue.detach();
    const int16_t one = 1;
    CHECK(queue.write(&one, 1) == 0 && queue.room() == 0);
}

// The network delivers in 40 ms bursts with random delays; beyond the stock there must be no underruns.
void network(double max_delay_ms, bool underruns_allowed) {
    Bench b;
    b.m->volume(100, 100);
    b.r->open(b.memory.data(), kMemory);
    const auto voice = tone(400, 0.3, 16000 * 20);
    std::mt19937 g(3);
    std::uniform_real_distribution<double> u(0, max_delay_ms);
    size_t sent = 0;
    double next = 0;
    int t = 0;
    for (; !b.r->finished() && t < 10000; ++t) {
        // The sender respects the free space and catches up after every delay.
        if (t * 10 >= next && sent < voice.size()) {
            const size_t k = std::min<size_t>({b.r->space(), 640 * 8, voice.size() - sent});
            CHECK(b.r->write(&voice[sent], k) == k);
            sent += k;
            next = t * 10 + u(g);
            if (sent == voice.size()) b.r->end();
        }
        b.blocks(1);
    }
    CHECK(b.r->finished());
    b.blocks(20);
    CHECK((b.r->underruns() > 0) == underruns_allowed, "%u underruns with delays up to %g ms", b.r->underruns(), max_delay_ms);
    size_t played = 0;
    for (size_t i = 0; i + kOutputBlock <= b.left.size(); i += kOutputBlock) played += b.peak(i, i + kOutputBlock) > 0 ? kBlock : 0;
    CHECK(played >= voice.size() - 2 * kBlock && played <= voice.size() + 20 * kBlock, // the high-pass dies out in 0.1 s
         "%zu", played);
    // A 400 Hz tone at 0.3 changes by at most 458 per sample: more would be a click.
    CHECK(b.max_step() < 500, "step %d", b.max_step());
    std::printf("   network with delays up to %.0f ms: %u underruns, duration %.1f s for 20 s of voice\n", max_delay_ms, b.r->underruns(), t / 100.0);
}

void volume() {
    double before = 0;
    for (int v = 1; v <= 100; ++v) {
        const double g = double(gain_from_volume(uint8_t(v)));
        CHECK(g > before);
        if (v > 1) CHECK(std::fabs(20 * std::log10(g / before) - 0.45) < 0.01);
        before = g;
    }
    CHECK(gain_from_volume(0) == 0 && std::fabs(before - 1) < 1e-6);

    Bench b;
    b.r->open(b.memory.data(), kMemory);
    const auto voice = tone(300, 0.5, 16000 * 3);
    size_t m = 0;
    for (int t = 0; t < 280; ++t) {
        if (t % 10 == 0) b.m->volume(t % 20 ? 100 : 0, 100); // the worst case: all and nothing
        m += b.r->write(&voice[m], std::min(b.r->space(), voice.size() - m));
        b.blocks(1);
    }
    CHECK(b.max_step() < 640, "step %d", b.max_step()); // the tone alone reaches 573
}

void stop_and_limit() {
    Bench b;
    b.m->volume(100, 100);
    b.r->open(b.memory.data(), kMemory);
    auto voice = tone(200, 1.0, 16000);
    b.r->write(voice.data(), voice.size());
    b.blocks(20);
    b.r->play(Sound::Test); // voice at full plus sound: the limit must hold
    b.blocks(20);
    CHECK(b.peak(0, b.left.size()) < 29500, "peak %d", b.peak(0, b.left.size()));
    b.r->stop();
    CHECK(b.r->write(voice.data(), 10) == 0);
    b.blocks(1);
    CHECK(b.r->finished());
    const size_t here = b.left.size();
    b.r->close();
    b.blocks(200);
    CHECK(b.peak(here + 48000, b.left.size()) == 0);
    CHECK(b.max_step() < 1500, "step %d", b.max_step());

    // Very short answer and empty answer: they finish all the same.
    for (const size_t n : {size_t(0), size_t(50), size_t(200), size_t(500)}) {
        b.r->open(b.memory.data(), kMemory);
        b.r->write(voice.data(), n);
        b.blocks(3);
        CHECK(!b.r->finished());
        b.r->end();
        b.blocks(5);
        CHECK(b.r->finished(), "%zu samples", n);
        b.r->close();
    }
}

void sounds() {
    for (const Sound s : {Sound::Listening, Sound::Done, Sound::Error, Sound::Test}) {
        Bench b;
        b.m->volume(100, 100);
        b.blocks(20);
        b.r->play(s);
        float x[kBlock], y[kBlock];
        int n = 0;
        while (b.r->generate(x, y) && n < 1000) ++n;
        CHECK(n > 5 && n < 200, "%d", n);
        b.r->play(s);
        b.blocks(n);
        CHECK(b.peak(0, b.left.size()) > 9000 && b.max_step() < 1700, "%d", b.max_step());
    }
    Bench p; // the test sound plays first on the left, then on the right
    p.m->volume(100, 100);
    p.blocks(20);
    p.r->play(Sound::Test);
    p.blocks(60);
    const size_t from = 20 * kOutputBlock;
    const auto maximum = [&](const std::vector<int16_t>& v, size_t a, size_t b) { return *std::max_element(v.begin() + long(a), v.begin() + long(b)); };
    CHECK(maximum(p.left, from, from + 12000) > 9000 && maximum(p.right, from, from + 12000) <= 1);
    CHECK(maximum(p.right, from + 17000, from + 27000) > 9000 && maximum(p.left, from + 17000, from + 27000) <= 1);
}

} // namespace

int main() {
    queue_under_load();
    network(120, false);
    network(900, true);
    volume();
    stop_and_limit();
    sounds();
    return passed();
}
