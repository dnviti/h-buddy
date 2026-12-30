// Connection to Home Assistant: what "web", "system" and "main" need. The dialogue is in common.h.
#pragma once

#include "esp_err.h"

struct AssistantData {
    bool connected, paired;
    int latency_ms; // round trip of the last ping, -1 if not measured
    char error[80]; // empty if all is well
};
void assistant_start();
AssistantData assistant_data();
esp_err_t assistant_pair(char code[7], int* expires_s);
void assistant_forget();

// ---- music (music.cpp)
struct MusicData {
    const char* state; // stopped loading playing paused finished error
    char title[124], artist[124];
    bool ducked;
};
MusicData music_data();
void music_pause(bool paused);
void music_stop();
