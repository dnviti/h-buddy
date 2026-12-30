# H-Buddy: contract between firmware, web page and Home Assistant (protocol 2)

Own firmware in C++ on ESP-IDF, without ESPHome. Board: ESP32-S31 (`s31_smd`; `s31` for the bench prototype). `hw394` (ESP32, 4 MB, no PSRAM)
is only the test bed for the program. Pins: `prototype/components.json` and `README.md`. Whoever changes this file tells the others.

**Anyone who wants to use the voice** needs a Home Assistant integration that follows this contract. The public one is
[ha-h-buddy](https://github.com/dnviti/ha-h-buddy) (HACS custom repository), **tried only with a simulated board, never with a real one**. It works with any Assist pipeline or with
another assistant, such as [Household Assistant](https://github.com/dnviti/ha-household-assistant), which adds confirmations, permissions and an archive.

## 1. Firmware modules (`firmware/components/`)

| Module | Job |
|---|---|
| `system` | NVS configuration, Wi-Fi, portal, clock, OTA, diagnostics, button, light, MQTT |
| `web` | HTTP server, API, live WebSocket, web page files compressed into the firmware |
| `assistant` | secure link to Home Assistant (section 4) |
| `voice` | I2S, filters, wake word, playback, dialogue state machine |

The modules talk to each other only through `firmware/components/common/include/common.h`: `esp_event` events and these functions.

```cpp
enum class State : uint8_t { Boot, Setup, Offline, Idle, Listening, Thinking, Speaking, Muted, Error, Updating };
// voice -> assistant
bool assistant_ready();
bool assistant_begin(const char* origin);              // "wake_word" | "button" | "web" | "follow_up"
bool assistant_audio(const int16_t* pcm, size_t n);    // 16 kHz mono; never blocks
void assistant_end_audio();
void assistant_cancel();
bool assistant_text(const char* question);             // from the web page
// assistant -> voice
void voice_answer_begin(uint32_t rate);                // 16000
size_t voice_answer_audio(const int16_t* pcm, size_t n); // samples accepted: flow control starts here
void voice_answer_end(bool listen_again);
void voice_thinking(); void voice_error(const char* code); void voice_stop();
// commands and metrics
void voice_volume(uint8_t percent); void voice_test_sound(const char* name);
struct VoiceMetrics { uint8_t mic_count; bool mics[4]; bool used[4]; float level_db[4]; float direction_deg; bool direction_valid;
                      bool muted; float wake_confidence; uint32_t dropped; uint8_t load[2]; uint8_t realtime; };
VoiceMetrics voice_metrics();
State state_current(); void state_set(State next);
```

## 2. Local web API (JSON, Shelly style)

Access with user and password (session in an `HttpOnly; SameSite=Strict` cookie), lockout after failed attempts, anti-CSRF token
on writes. Secrets never come back: only `"set": true`. In setup mode the first step
chooses the Wi-Fi network and the password of the page.

| Method and path | What |
|---|---|
| `POST /api/login` `{password}` · `POST /api/logout` | session; answers `{csrf}` |
| `GET /api/status` | `{name, model, version, state, uptime_s, time, network:{ssid,ip,rssi,mac}, assistant:{connected,paired,latency_ms}, mqtt:{enabled,connected}, audio:{volume,muted,microphones:[b,…]}, memory:{free,minimum,block}, temperature_c, cpu:[%,%], restart:{reason,count}, update:{…}}` |
| `GET/PATCH /api/config` | sections `general, network, assistant, mqtt, audio, wake_word, light, button, access`; PATCH accepts only the changed fields and answers `{restart_required, errors:{field:text}}` |
| `GET /api/networks` | Wi-Fi networks seen |
| `POST /api/assistant/pair` · `DELETE /api/assistant/pair` | starts or removes pairing; `{code, expires_s}` |
| `POST /api/ask` `{text}` | typed question: tests the whole round trip even without microphones |
| `POST /api/command` `{action}` | `volume`, `stop`, `test_sound`, `identify`, `restart`, `factory_reset` |
| `POST /api/update` (binary) | new firmware, with progress; rolls back by itself if it does not start properly |
| `GET /api/log` · `GET /api/diagnostics` | latest lines; file to download, without secrets |
| `WS /api/live` | every 100 ms, only while someone is watching: levels, direction, state, confidence; events `question_text`, `answer_text` |

The fields are listed in [FIELDS.md](../firmware/components/web/ui/FIELDS.md).

## 3. MQTT (optional, as on the thermometer)

Home Assistant discovery: state, volume, light, microphones (`switch`, section 10), signal, memory, chip temperature, version, restart, update.
No text of questions or answers goes through MQTT.

## 4. Link to the assistant

TLS WebSocket to the Home Assistant address, with the certificate **always verified**. The address is typed on the web page of the board
(`assistant.address`, for example `https://home.example.org`): **it has no default**, and while it is empty the board shows as not
configured and does not try to connect.
Path `/api/h_buddy/link`. No Home Assistant token on the board.

**Pairing.** The board opens the link and sends `{"type":"pair","id","name","version","code":"123456"}`. The administrator types
the code into Home Assistant (H-Buddy integration → Add speaker); the technical user is created automatically (section 7). The board receives
`{"type":"paired","key":"<32 bytes base64url>"}`. The code is valid for 5 minutes, 5 attempts. Home Assistant keeps only the fingerprint of the key.

**Login.** `{"type":"enter","id","key","version","protocol":2}` → `{"type":"ready","time":…}`. Only one link per board.

**Dialogue.** Text = JSON, binary = PCM 16 bit little endian, 16 kHz, mono, chunks of 20–40 ms.

| From | Message |
|---|---|
| board | `{"type":"begin","turn":n,"origin":"wake_word"}`, then audio, then possibly `{"type":"end_audio","turn":n}` |
| board | `{"type":"text","turn":n,"text":"…"}` instead of the audio |
| board | `{"type":"cancel","turn":n}` · `{"type":"credit","turn":n,"bytes":…}` (free space: HA never sends more than this) |
| HA | `{"type":"enough","turn":n}`: it has heard the end of the sentence · `{"type":"understood","turn":n,"text":"…"}` · `{"type":"thinking","turn":n}` |
| HA | `{"type":"speak","turn":n,"text":"…","rate":16000}`, then audio, then `{"type":"finished","turn":n,"listen_again":false}` |
| HA | `{"type":"error","turn":n,"code":"…","message":"…"}` |

`turn` always increases; anything that arrives with an old turn is discarded. Ping every 20 s, reconnection with a growing, random delay.
If the connection drops during a dialogue, the turn is cancelled and no pending command stays valid.

**Error codes.** `code` is at most 23 characters. The board compares only `silence`; any other code is reported as an error, with its `message`.

| Sent by | Codes |
|---|---|
| board (its own errors, not sent on the link) | `network` `format` `timeout` `error` `no_microphones` |
| HA, link and pairing | `invalid_message` `access_denied` `protocol` `unsuitable_user` `outside_home` `too_many_pairings` `invalid_code` `wrong_token` `different_certificate` `key_missing` |
| HA, dialogue | `silence` `permissions_changed` `too_many_questions` `internal_error` `board_stalled` `timeout` `service_unreachable` `listening_unavailable` `voice_unavailable` `invalid_answer` |
| HA, passed on from the service | `invalid_request` `conversation_busy` `not_found` `configuration_missing` `spending_limit` `invalid_key` `model_not_allowed` `model_error` `agent_interrupted` `interrupted` `busy`; anything else becomes `service` |

**Limits of the speaker, in the code of Home Assistant and of the service, never in the model:** those of section 7 apply.

## 5. Robustness rules

- Audio on one core, network and web on the other; no waiting for the network in the audio tasks.
- Memory: at least 30 kB free and a 16 kB block during the answer. No allocations in the audio path.
- Two-partition OTA with automatic rollback; the configuration survives.
- **Never write eFuses** (secure boot, flash encryption): there is no way back.
- The board must also work with no microphones and amplifiers connected, and say so.

## 6. Music

**How it arrives.** H-Buddy is a Home Assistant player (`media_player`): play, pause, stop, next, volume, announcements, `media_source`
sources and addresses. Home Assistant converts and sends PCM 16 bit stereo at 48 kHz on a **second** connection, separate from the dialogue:
`GET /api/h_buddy/music/{id}` with a single-use 60 s token received on the WebSocket. TCP sets the pace: HA does not run ahead beyond its buffer.

| From | Message on the WebSocket |
|---|---|
| HA | `{"type":"music","action":"play","id":"…","token":"…","title":"…","artist":"…","rate":48000,"channels":2}` |
| HA | `{"type":"music","action":"pause"\|"resume"\|"stop"}` · `{"type":"volume","percent":n}` |
| board | `{"type":"music_state","id":"…","state":"loading"\|"playing"\|"paused"\|"finished"\|"error","position_ms":n}` · `{"type":"volume","percent":n}` |

**Mixer.** The speakers always run at 48 kHz. The 16 kHz voice is upsampled 3 times with a filter. Music and voice have separate gains.

**Ducking during a dialogue.** On the wake word (or the button) the music goes down within 150 ms to the `audio.music_during_dialogue` level
(default 10%), stays low while listening, waiting, answering and listening again, and comes back up within 800 ms **only when the conversation is closed**.
This applies to every way out: error, cancellation, silence, lost network. The music is not lost and does not stop. If it is paused, it stays paused.
The volume chosen by the person is never changed by ducking, not even in Home Assistant.

**Outputs.** `speakers` or `bluetooth` (A2DP source, SBC 44.1 kHz, to an external speaker; music only, the voice stays on the built-in speakers).
With Bluetooth the music gain is lowered before sending; the delay of the chain is measured and stated.
**Bluetooth is kept only if the measurements on the board hold up** together with Wi-Fi, TLS and the wake word (limits of section 5).

**Web API:** `GET /api/status` adds `music:{state,title,artist,output,ducked}` and `bluetooth:{available,connected,name}`; commands `music_pause`,
`music_resume`, `music_stop`; `GET/POST/DELETE /api/bluetooth` to search, pair and forget, present only if `available`.

## 7. Permissions and identity (replaces the limits of section 4 and of section 4 of [software.md](software.md))

**One rule: H-Buddy may do everything that is enabled for it in Home Assistant, and nothing that is not enabled.** What an assistant always refuses, or
asks a confirmation for, is its own rule. The house thermostat is controlled like any other object.

- **Objects:** those exposed under Voice assistants → Expose, of every kind: lights, door, gate, garage, locks, alarm, cameras, scenes, scripts, roller shutters.
- **Assistant:** chosen for each speaker, in the H-Buddy integration: an Assist pipeline, or an assistant from another integration.
  **With Assist, what is exposed runs without confirmation** and there are no permission switches.
- **Confirmation** (assistants that support it; Household Assistant described here): the same rules as its chat, with the labels `assistant: no confirmation`,
  `assistant: ask` and `assistant: never`. Actions with an impact ask for the confirmation phrase in the user's language ('yes, I confirm') on the same
  connection, within 2 minutes. Locks and the house door always ask, as in the chat. Scenes, scripts and groups count as the riskiest action they contain.
- **Switches for each speaker**, only when the chosen assistant supports them: `commands`, `cameras`, `archive: read`, `archive: edit`, `private data aloud`,
  `internet search`. They are set in the H-Buddy integration, even while the board is connected, with immediate effect. If a turn is in progress at that
  moment, HA stops it and sends `{"type":"error","turn":n,"code":"permissions_changed","message":"…"}`: the link stays open, just ask again.
- **After something has been read from the internet** (Household Assistant), in the same message, no cameras and no private data, and the archive can only be added to; after reading those, no internet. In that chat every command asks for confirmation, except lights and music.
- **Identity:** no speaker recognition, for now. The board presents itself as "H-Buddy" (section 9) with its MAC address (`id` = lower-case MAC with colons).
  In Home Assistant it is a device with that MAC; chat, action log and revocation are tied to it. The log reads "H-Buddy aa:bb:cc:dd:ee:ff".
  The MAC identifies, it **does not authenticate**: the proof remains the pairing key. An optional `voice` field is reserved for a future voiceprint and is ignored today.
- **Still applies:** access only from the home network, audio only to the assistant chosen for the speaker, key can be revoked.

## 8. Virtual button

The physical button and the virtual one call **the same function**, `button_press(origin)`, with `origin` = `button` | `web` | `ha` | `mqtt`. Short press:
when idle it starts listening (ducking the music), while listening it cancels, while thinking or speaking it stops. No duplicated logic in the channels.

| Channel | How |
|---|---|
| Web page | `POST /api/command` `{"action":"button"}`; large button on the main screen, with session and CSRF like the others |
| Home Assistant, integration | `button` entity "Talk" on the speaker device; on the WebSocket HA sends `{"type":"button"}`, the board answers `{"type":"button_result","result":"listening"\|"cancelled"\|"stopped"\|"muted"\|"no_microphones"\|"offline"\|"busy"}` |
| MQTT | `button` with discovery, `PRESS` command on `<base>/button/command`; result on `<base>/button/result`. *Retained* messages on the command topic are ignored |

- **Mute always wins** (section 10): when muted no button, real or virtual, listens, and it says so.
- A remote start can always be seen and heard: ring lit and start-of-listening sound, which cannot be turned off for `web`, `ha` and `mqtt`.
- Factory reset (long press) stays **only** on the physical button.
- Limit: one virtual press every 500 ms. The "Talk" action cannot be triggered by the assistant itself (it would call itself).

## 9. Product name

The project and the device are called **H-Buddy** (written like this, with a hyphen). It is the proper name in everything people read.
"speaker" remains a common word ("the speakers of the device") and appears in internal identifiers.

| Where | Name |
|---|---|
| Default name of the board, web page, manual, device in Home Assistant | `H-Buddy` |
| Technical user and action log | `H-Buddy aa:bb:cc:dd:ee:ff` |
| Setup Wi-Fi network | `H-Buddy-XXXX` |
| Network name (mDNS) | `h-buddy-xxxx.local` |
| Default MQTT base | `h-buddy/<mac without colons>` |

A name chosen by the person is left alone.

## 10. No side switch, software mute

**No version** (perfboard, breadboard, SMD, case, firmware, documents) has a side switch. The microphone data lines go straight to the ESP32
with the series resistors provided for them, and mute is not read from the wires. To switch the device off, unplug the cable.

**Software mute:** stops the microphone clock and discards the audio; the wake word does not listen. It persists across a restart. Ring steady dim red while it is on.

| How | Command |
|---|---|
| Button on the device | held 3 s: mute on/off, with a different sound (held 10 s: factory reset, light warning first; never mutes by mistake on release) |
| Web page | `POST /api/command` `{"action":"mute","enabled":true\|false}`; `audio.muted` in `GET /api/status` |
| Home Assistant, integration | `switch` "Microphones" (on = listening); WebSocket HA → board `{"type":"mute","enabled":…}`, board → HA `{"type":"mute_state","enabled":…}` at every change and at login |
| MQTT | `switch` with discovery, *retained* state, command not *retained* |

- When muted, the short press and "Talk" do not listen: result `muted`, the ring flashes red.
- The assistant can mute when asked, it **cannot** unmute: with the microphones off, nobody can have asked for it by voice. From the chat it is possible, with confirmation.
- The documents must say it honestly: it is a command of the program, not an electrical disconnection.
