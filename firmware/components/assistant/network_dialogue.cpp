#include <algorithm>
#include <cstring>

#include "common.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "internal.h"

static const char* TAG = "assistant";
static constexpr int64_t S = 1000000;
static constexpr int64_t ANSWER_TIMEOUT = 90 * S; // the search in the archive and the models can take very long
static constexpr int64_t LISTENING_TIMEOUT = 25 * S;

void Dialogue::release() {
    phase_ = Phase::Free;
    pending_n_ = 0;
    credit_.reset();
    dialogue_release(turn_);
}

void Dialogue::dropped() {
    if (phase_ != Phase::Free && g_turn == turn_) voice_error("network");
    release();
}

static JsonDocument envelope(const char* type, uint32_t turn) {
    JsonDocument d;
    d["type"] = type;
    d["turn"] = turn;
    return d;
}

bool Dialogue::request(const Request& r) {
    const int64_t now = esp_timer_get_time();
    switch (r.type) {
    case Request::Begin:
    case Request::Text: {
        turn_ = r.turn;
        pending_n_ = 0;
        end_sent_ = false;
        credit_.reset();
        const bool spoken = r.type == Request::Begin;
        JsonDocument d = envelope(spoken ? "begin" : "text", turn_);
        if (spoken) d["origin"] = r.origin;
        else d["text"] = static_cast<const char*>(r.text);
        phase_ = spoken ? Phase::Listening : Phase::Waiting;
        expires_ = now + (spoken ? LISTENING_TIMEOUT : ANSWER_TIMEOUT);
        const bool ok = c_.send_json(d);
        if (!spoken) {
            event_text(HbEvent::QuestionText, r.text);
            voice_thinking();
        }
        return ok;
    }
    case Request::Cancel:
        if (phase_ == Phase::Free || r.turn != turn_) return true;
        release();
        return c_.send_json(envelope("cancel", r.turn));
    default: return true;
    }
}

void Dialogue::flush_pending() {
    const size_t samples = pending_n_ / 2;
    if (!samples) return;
    const size_t taken = voice_answer_audio(reinterpret_cast<const int16_t*>(pending_), samples) * 2;
    pending_n_ -= taken;
    memmove(pending_, pending_ + taken, pending_n_);
}

void Dialogue::audio(const uint8_t* data, size_t n) {
    if (phase_ != Phase::Answer) return; // tail of an old or cancelled turn
    credit_.arrived(n);
    expires_ = esp_timer_get_time() + ANSWER_TIMEOUT;
    // The caller reads nothing more while is_holding(): here there is room for one chunk plus the odd byte.
    n = std::min(n, sizeof pending_ - pending_n_);
    memcpy(pending_ + pending_n_, data, n);
    pending_n_ += n;
    flush_pending();
}

bool Dialogue::message(JsonDocument& d) {
    const char* type = d["type"] | "";
    const uint32_t turn = d["turn"] | 0u;
    if (phase_ == Phase::Free || turn != turn_ || g_turn != turn_) return true; // old stuff
    const int64_t now = esp_timer_get_time();
    expires_ = now + ANSWER_TIMEOUT;
    if (!strcmp(type, "enough") || !strcmp(type, "thinking")) {
        if (phase_ == Phase::Answer) return true;
        phase_ = Phase::Waiting;
        voice_thinking();
    } else if (!strcmp(type, "understood")) {
        phase_ = Phase::Waiting;
        event_text(HbEvent::QuestionText, d["text"] | "");
    } else if (!strcmp(type, "speak")) {
        const uint32_t rate = d["rate"] | 0u;
        if (rate != 16000) {
            ESP_LOGE(TAG, "unexpected rate %lu", rate);
            voice_error("format");
            release();
            return c_.send_json(envelope("cancel", turn));
        }
        event_text(HbEvent::AnswerText, d["text"] | "");
        voice_answer_begin(rate);
        credit_.reset();
        phase_ = Phase::Answer;
    } else if (!strcmp(type, "finished")) {
        const bool listen_again = d["listen_again"] | false;
        voice_answer_end(listen_again);
        release();
    } else if (!strcmp(type, "error")) {
        const char* code = d["code"] | "error";
        event_error(code, d["message"] | "Something went wrong.");
        voice_error(code);
        release();
    }
    return true;
}

bool Dialogue::loop(int64_t now) {
    if (phase_ == Phase::Free) return true;
    if (phase_ == Phase::Listening && !end_sent_) {
        int16_t pcm[640]; // 40 ms
        for (int i = 0; i < 4; i++) {
            const size_t n = output_take(turn_, pcm, 640);
            if (!n) break;
            if (!c_.send_audio(pcm, n)) return false;
        }
        if (output_finished(turn_)) {
            end_sent_ = true;
            expires_ = now + ANSWER_TIMEOUT;
            if (!c_.send_json(envelope("end_audio", turn_))) return false;
        }
    }
    if (g_turn != turn_) return true; // cancelled: the request is in the queue
    if (phase_ == Phase::Answer) {
        flush_pending();
        const size_t free_bytes = voice_answer_space() * 2;
        const size_t fresh = pending_n_ < 2 ? credit_.to_send(free_bytes) : 0;
        if (fresh) {
            JsonDocument d = envelope("credit", turn_);
            d["bytes"] = fresh;
            if (!c_.send_json(d)) return false;
        }
    }
    if (now > expires_) {
        ESP_LOGW(TAG, "turn %lu without an answer", turn_);
        event_error("timeout", "The assistant did not answer in time.");
        voice_error("timeout");
        release();
        return c_.send_json(envelope("cancel", turn_));
    }
    return true;
}
