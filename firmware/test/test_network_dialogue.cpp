// The dialogue with Home Assistant, with fake network, voice and clock.
#include <cstring>
#include <deque>
#include <string>
#include <vector>

#include "check.h"
#include "common.h"
#include "internal.h"

static int64_t s_now = 1000000;
int64_t esp_timer_get_time() { return s_now; }
void advance_clock(int64_t us) { s_now += us; }
std::atomic<uint32_t> g_turn{0}, g_busy{0};

// ---- fake network: remembers what is sent
static std::vector<std::string> s_sent;
static size_t s_audio_sent = 0;
static bool s_network_up = true;
bool Link::send_json(const JsonDocument& d) {
    std::string t;
    serializeJson(d, t);
    s_sent.push_back(t);
    return s_network_up;
}
bool Link::send_audio(const int16_t*, size_t n) { return s_audio_sent += n, s_network_up; }

// ---- fake microphone
static size_t s_microphone = 0;
static bool s_closed = false;
size_t output_take(uint32_t, int16_t*, size_t max) {
    const size_t n = s_microphone >= max || s_closed ? std::min(max, s_microphone) : 0;
    s_microphone -= n;
    return n;
}
bool output_finished(uint32_t) { return s_closed && !s_microphone; }

// ---- fake voice: accepts a little at a time and checks that the samples arrive whole and in order
static std::string s_voice;
static size_t s_space = 0;
static int16_t s_expected = 0;
static bool s_in_order = true;
void voice_answer_begin(uint32_t) { s_voice += "begin ", s_expected = 0; }
size_t voice_answer_audio(const int16_t* pcm, size_t n) {
    n = std::min(n, s_space);
    for (size_t i = 0; i < n; i++) s_in_order &= pcm[i] == s_expected++;
    s_space -= n;
    return n;
}
size_t voice_answer_space() { return s_space; }
void voice_answer_end(bool r) { s_voice += r ? "end+ " : "end "; }
void voice_thinking() { s_voice += "thinking "; }
void voice_error(const char* c) { s_voice += std::string("error:") + c + " "; }
bool event_text(HbEvent, const char*) { return true; }
bool event_error(const char*, const char*) { return true; }

static bool deliver(Dialogue& d, const char* json) {
    JsonDocument j;
    deserializeJson(j, json);
    return d.message(j);
}
static Request request(Request::Type t, uint32_t turn) {
    Request r{};
    r.type = t;
    r.turn = turn;
    if (t == Request::Begin) strcpy(r.origin, "button");
    return r;
}
static uint32_t reserve() { return g_busy = ++g_turn; }
static bool was_sent(const char* chunk) {
    for (const auto& m : s_sent)
        if (m.find(chunk) != m.npos) return true;
    return false;
}
static void start_over() { s_sent.clear(), s_voice.clear(), s_audio_sent = s_microphone = 0, s_closed = false, s_in_order = true; }

static void full_turn() {
    start_over();
    Link c;
    Dialogue d(c);
    CHECK(d.request(request(Request::Begin, reserve())));
    CHECK(s_sent.back() == R"({"type":"begin","turn":1,"origin":"button"})");
    s_microphone = 1500;
    d.loop(s_now);
    CHECK(s_audio_sent == 1280); // the leftover waits
    s_closed = true;
    d.loop(s_now);
    CHECK(s_audio_sent == 1500 && was_sent("end_audio"));
    deliver(d, R"({"type":"thinking","turn":1})");
    s_space = 8000;
    deliver(d, R"({"type":"speak","turn":1,"text":"hello","rate":16000})");
    d.loop(s_now);
    CHECK(s_sent.back() == R"({"type":"credit","turn":1,"bytes":16000})");
    // Chunks of odd length, as TLS can split them, and a speaker that fills up halfway.
    std::vector<int16_t> pcm(3000);
    for (size_t i = 0; i < pcm.size(); i++) pcm[i] = i;
    s_space = 100;
    const auto* b = reinterpret_cast<const uint8_t*>(pcm.data());
    for (size_t p = 0; p < 6000;) {
        const size_t n = std::min<size_t>(777, 6000 - p);
        d.audio(b + p, n);
        p += n;
        for (int i = 0; d.is_holding(); i++) {
            CHECK(i < 100);
            s_space = 50;
            d.loop(s_now);
        }
    }
    CHECK(s_in_order && s_expected == 3000);
    deliver(d, R"({"type":"finished","turn":1,"listen_again":true})");
    CHECK(s_voice == "thinking begin end+ " && g_busy == 0);
}

static void interruption() { // cancel and a new turn right after, with the old answers still in transit
    start_over();
    Link c;
    Dialogue d(c);
    const uint32_t old = reserve();
    d.request(request(Request::Begin, old));
    g_busy = 0; // assistant_cancel()
    const uint32_t next = reserve();
    char m[96];
    snprintf(m, sizeof m, R"({"type":"error","turn":%u,"code":"x"})", old);
    deliver(d, m);
    CHECK(s_voice.empty()); // an old error must not disturb the new turn
    d.request(request(Request::Cancel, old));
    CHECK(was_sent("cancel") && g_busy == next);
    d.request(request(Request::Begin, next));
    d.request(request(Request::Cancel, old)); // late: ignored
    CHECK(d.is_listening() && g_busy == next);
    snprintf(m, sizeof m, R"({"type":"enough","turn":%u})", old);
    deliver(d, m);
    CHECK(d.is_listening());
    d.audio(reinterpret_cast<const uint8_t*>("abcd"), 4); // tail of the old answer
    CHECK(!d.is_holding());
}

static void failures() {
    start_over();
    Link c;
    Dialogue d(c);
    d.request(request(Request::Begin, reserve()));
    d.dropped();
    CHECK(s_voice == "error:network " && g_busy == 0);
    start_over();
    d.dropped(); // with the dialogue closed nothing is said
    CHECK(s_voice.empty());

    d.request(request(Request::Begin, reserve()));
    deliver(d, R"({"type":"enough"})"); // without a turn
    deliver(d, R"({"type":7,"turn":"x"})");
    CHECK(d.is_listening());
    s_now += 120 * 1000000LL;
    d.loop(s_now);
    CHECK(s_voice == "error:timeout " && g_busy == 0 && was_sent("cancel"));

    start_over();
    const uint32_t g = reserve();
    d.request(request(Request::Begin, g));
    char m[96];
    snprintf(m, sizeof m, R"({"type":"speak","turn":%u,"rate":24000})", g);
    deliver(d, m);
    CHECK(s_voice == "error:format " && g_busy == 0);
    s_network_up = false;
    CHECK(!d.request(request(Request::Begin, reserve()))); // network down: the caller must know
    s_network_up = true;
}

void test_network_dialogue() {
    full_turn();
    interruption();
    failures();
}
