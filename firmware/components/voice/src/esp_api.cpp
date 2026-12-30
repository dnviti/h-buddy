// The functions of common.h that concern the voice.
#include <cmath>
#include <cstring>

#include "common.h"
#include "esp_voice.h"

namespace {
voice::Voice s_voice;
}

using voice::Event;

esp_err_t voice_start(const VoiceConfig& c) { return s_voice.start(c); }
void voice_configure(const VoiceConfig& c) { s_voice.configure(c); }
void voice_volume(uint8_t percent) { s_voice.volume(percent); }
void voice_test_sound(const char* name) { s_voice.test_sound(name); }
void voice_updating(bool in_progress) { s_voice.updating(in_progress); }
VoiceMetrics voice_metrics() { return s_voice.metrics(); }

ButtonResult voice_button(bool remote) {
    using P = voice::Press;
    static_assert(int(ButtonResult::Muted) == int(P::Muted) && int(ButtonResult::Busy) == int(P::Busy) && int(ButtonResult::Offline) == int(P::Offline));
    return static_cast<ButtonResult>(s_voice.button(remote)); // same values, same order
}
void voice_mute(bool enabled) { s_voice.mute(enabled); }
void voice_stop() { s_voice.post(Event::Stop); }
void voice_thinking() { s_voice.post(Event::Thinking); }

void voice_error(const char* code) {
    s_voice.post(std::strcmp(code, "silence") == 0 ? Event::HeardNothing : Event::Error);
}

void voice_answer_begin(uint32_t rate) {
    // The contract only provides for 16 kHz: at another rate the voice would be distorted.
    s_voice.post(rate == 16000 ? Event::AnswerBegin : Event::Error);
}
size_t voice_answer_audio(const int16_t* pcm, size_t n) { return s_voice.player().write(pcm, n); }
size_t voice_answer_space() { return s_voice.player().space(); }
void voice_answer_end(bool listen_again) { s_voice.post(listen_again ? Event::AnswerEndListenAgain : Event::AnswerEnd); }

bool voice_music_begin(uint32_t rate, uint8_t channels) { return rate == 48000 && channels == 2 && s_voice.music_begin(); }
size_t voice_music_audio(const int16_t* pcm, size_t frames) { return s_voice.music_audio(pcm, frames); }
size_t voice_music_space() { return s_voice.music_space(); }
void voice_music_end() { s_voice.music_end(); }
void voice_music_pause(bool paused) { s_voice.music_pause(paused); }
void voice_music_stop() { s_voice.music_stop(); }
MusicMetrics voice_music_metrics() { return s_voice.music_metrics(); }
void voice_music_output(bool external) { s_voice.music_output(external); }
size_t voice_music_pull(int16_t* stereo48k, size_t frames) { return s_voice.music_pull(stereo48k, frames); }

bool voice_test_echo([[maybe_unused]] EchoMeasurement& m) {
#if CONFIG_VOICE_AFE
    std::array<voice::MicEcho, voice::kMics> e;
    if (!s_voice.test_echo(e)) return false;
    m.valid = true;
    for (size_t c = 0; c < e.size(); ++c) {
        m.valid &= e[c].heard;
        m.delay_ms[c] = e[c].heard ? e[c].delay_ms : NAN;
        m.attenuation_db[c] = e[c].heard ? e[c].attenuation_db : NAN;
    }
    return true;
#else
    return false;
#endif
}
