#pragma once

#include <ArduinoJson.h>

#include <atomic>

#include "assistant.h"
#include "esp_transport.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "logic.h"

// ---- requests from the other modules, carried out by the network task
struct Request {
    enum Type : uint8_t { Begin, EndAudio, Cancel, Text, Pair, Forget, Config } type;
    uint32_t turn;
    union {
        char origin[12];
        char* text; // Text: to be freed
        char code[8];
    };
};

// ---- pairing key (key.cpp)
bool key_load(char output[48]);
esp_err_t key_save(const char* key);
void key_erase();

// ---- WebSocket over TLS (link.cpp). Everything from the network task only.
class Link {
public:
    bool open(const Address& a, const char*& error);
    void close();
    bool is_open() const { return ws_ != nullptr; }
    bool send_json(const JsonDocument& d);
    bool send_audio(const int16_t* pcm, size_t samples);
    bool send_ping();
    enum class Incoming : uint8_t { None, Text, Audio, Pong, Closed };
    // Waits at most wait_ms. Text: whole message in text(). Audio: chunk in audio(), possibly partial.
    Incoming read(int wait_ms);
    char* text() { return buffer_; }
    size_t length() const { return n_; }
    int close_code() const { return code_; }

private:
    static constexpr size_t BUFFER = 2304;
    bool send(int opcode, const char* data, size_t n);
    esp_transport_handle_t ssl_ = nullptr, ws_ = nullptr;
    char* buffer_ = nullptr;
    size_t n_ = 0, partial_ = 0, frame_ = 0; // bytes of the message and of the chunk being received
    int code_ = 0;
};

// ---- dialogue (network_dialogue.cpp)
class Dialogue {
public:
    explicit Dialogue(Link& c) : c_(c) {}
    // Return false if the connection dropped.
    bool request(const Request& r);
    bool message(JsonDocument& d);
    void audio(const uint8_t* data, size_t n);
    bool loop(int64_t now); // outgoing audio, credit, deadlines
    void dropped();         // the connection is gone
    bool is_holding() const { return pending_n_ > 1; } // answer not yet accepted by the speakers: do not read more
    bool is_listening() const { return phase_ == Phase::Listening; }

private:
    enum class Phase : uint8_t { Free, Listening, Waiting, Answer };
    void release();
    void flush_pending();
    Link& c_;
    Phase phase_ = Phase::Free;
    uint32_t turn_ = 0;
    bool end_sent_ = false;
    int64_t expires_ = 0;
    Credit credit_;
    alignas(2) uint8_t pending_[2304]; // a chunk received and not yet accepted, plus the odd byte
    size_t pending_n_ = 0;
};

// ---- microphone -> network (output.cpp)
bool output_prepare();
void output_open(uint32_t turn); // empties and accepts the audio of this turn
size_t output_take(uint32_t turn, int16_t* pcm, size_t max);
bool output_finished(uint32_t turn); // true if "voice" has closed and nothing is left to send
extern std::atomic<uint32_t> g_turn; // last turn requested
extern std::atomic<uint32_t> g_busy; // turn that holds the dialogue, 0 = free
inline void dialogue_release(uint32_t turn) { g_busy.compare_exchange_strong(turn, 0); } // does not touch a newer turn

// ---- music (music.cpp)
void music_prepare();
void music_message(JsonDocument& d);
bool music_state_json(JsonDocument& d); // true if there is a state to send to Home Assistant
void music_repeat_state();              // after a reconnection
