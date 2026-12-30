# "voice" component

Microphones, wake word, dialogue, voice of the answer and music. Contract with the other modules: `docs/protocol.md` and `common.h`.

The `src/esp_*` files touch the board; all the others are pure code and are tested on a PC in `../../test_voice`.

| Part | Files |
|---|---|
| Dialogue states, maximum times | `dialogue` |
| Wake word, one search for each separated voice | `sound_features`, `wake_word`, `wake_words` |
| Voice, sounds, music, ducking, limit | `player`, `sounds`, `music`, `mixer`, `resample`, `ring_buffer` |
| Echo reference, block count, real time, measurement from the bench | `aligner`, `block_counter`, `realtime`, `echo_test` |
| Audio input | `input.h`: `esp_input_afe` (S31) or `esp_input_simple` + `chain`, `delay` (HW-394) |

## The two boards

| | ESP32-S31 | HW-394, test bench |
|---|---|---|
| Microphones | four PDM at 3.072 MHz, converted by the chip to 16-bit 48 kHz PCM; clock from the same APLL as the speakers | two I2S at 16 kHz |
| Echo | removed by ESP-SR, with the reference taken after mixer, volume and ducking | not removed |
| Interrupting by voice | yes, by saying the wake word | no, only with the button |
| Memory | model and answer separate | the same 40 kB block, in turn |
| Speakers | the same thing on the left and on the right: so a single reference describes all the echo | stereo |

Music that goes to a Bluetooth speaker stays stereo, but its echo is **not** removed: the delay is long and variable.

## Microphones and processing (S31)

`audio.mics_used`: 4 (default), 3 without the back one, 2 with left and front. `audio.processing`: automatic = separated voices (MIMO).
Changing them does not restart the board: only listening is reopened, never during a conversation.

Figures worked out from the data Espressif publishes for the S31 at 320 MHz. **They are their numbers, not our measurements.** The audio core also carries speakers and filters, estimated at 5%.

| Microphones | Mode | Audio core | Other core | Verdict |
|---|---|---|---|---|
| **4** | **separated voices (MIMO)** | 72 + 5 = **77%** | **42%** | default: 23% and 58% remain for the rest |
| 4 | far voice (AECNET1) | 95 + 5 = **100%** | 7% | does not keep up in real time |
| 3 | separated voices | 45 + 5 = 50% | 34% | first fallback |
| 3 | far voice | 68 + 5 = 73% | 7% | if too much echo remains with loud music |
| 2 | separated voices | 26 + 5 = 31% | 26% | last fallback |

- The other core also runs Wi-Fi, TLS, Bluetooth and the wake word on the four voices (6.7 million multiplications per second). That 42% includes
  WakeNet, which is off here: the real value should be lower.
- MIMO also wins on quality: in Espressif's tests with pink noise it gets 9% of the words wrong, AECNET1 54% (4 microphones, P4 chip).
- Its weak point: it removes the echo only linearly. With loud speakers it may not be enough: it is the first thing to measure.

**Real time.** Every 5 seconds the work of the two cores, the lost blocks, the gaps in the speakers and the front-end queue are checked. `realtime` becomes 1 above 85%,
2 if audio is lost twice in a row; the page shows it and the log gives the numbers. The board warns, it does not change by itself.

**Microphone clock.** `audio.mic_clock_reduced` takes it from 3.072 to 2.048 MHz: last resort if with the long breadboard wires the values jump.
The chip then gives 16 kHz instead of 48. On change the audio restarts and the music stops. The level may change a little: it must be compared.

**Sensitivity.** `geometry::MICROPHONE_DBFS` in `board.h`: -36 for the IM72D128, -26 for the IM73D122. The difference is recovered in the conversion to 16 bit.

## A confirmation never comes from what the board plays

Only the answer to a question, in a turn with origin "follow_up", counts as a confirmation. Before opening it the answer has finished, the music goes **to zero** (not just low),
300 ms pass, or 900 if the music comes out of Bluetooth, and the audio starts from there. Interrupting with the wake word opens a new turn, which confirms nothing.
There remains the case of a person or a TV in the room saying exactly the confirmation phrase (in the language of the integration; the reference one uses "sì, confermo", yes, I confirm) in those seconds.

## Mute

`voice_mute(enabled)` takes effect at once in every state: it closes a listening in progress, but not the answer or the music. The microphone clock stops and its pin stays
low, the processing is closed and the voice memories are zeroed. `VoiceConfig.muted` counts at start: when muted the clock never starts. Changing the mute always plays a sound,
with two different sounds. Listening again takes about a second (estimate). It is a software command, **not an electrical disconnection**: the microphones stay powered.

On the S31 the data wires have no external resistors: the internal pull-down is switched on before `app_main` and stays also when muted and with the audio closed.
This is checked by `test_voice/audio_s31.cpp`, which runs the real `esp_audio_pdm.cpp` on a fake board. During reset and firmware loading the pins are floating.

The microphones are switched back on while the speakers play: they start at the beginning of a speaker block and take its number, so the echo reference stays right.
The first 100 ms are discarded. Blocks are counted with the clock, because during flash writes the controller's notifications are lost.

## Button

`voice_button(remote)` asks the state machine and reports its real result. Physical button, page, Home Assistant and MQTT follow the same path. A listening started
remotely always plays a sound, even with sounds off or volume at zero.

## Choices made with measurements (PC simulations)

| Choice | Numbers |
|---|---|
| Noise reduction in the simple chain: **discarded** | the wake word triggers 47 times out of 126 with it, 50 without |
| Aligned sum of the two microphones: kept, but helps little | 50 out of 126, against 45 with one microphone and 49 with the plain average |
| Direction with correlation on the onsets, not GCC-PHAT | in a room with echo 23° of error against 30°, and it costs much less; with the final threshold 19° |
| The echo has to be removed | without that, with music as loud as the voice the wake word never triggers (0 out of 9; in silence 7 out of 9, with a single microphone) |

## Wake word: microWakeWord or WakeNet

| | microWakeWord (chosen) | WakeNet, inside ESP-SR |
|---|---|---|
| Ready-made words | Okay Nabu, Hey Jarvis, Hey Mycroft, Alexa and others | Alexa, Jarvis, Mycroft, Computer, Sophia, Hi ESP and many Chinese ones |
| Italian | "Okay Nabu" trained also on Italian voices | no Italian word among those included |
| Own word | you train it yourself, with open tools | Espressif trains it, on request |
| Licence | Apache 2.0, any chip | Espressif products only |
| Size | 52–81 kB | 0.3 MB (WakeNet9), 0.8–1.6 MB (WakeNet10) |

The comparison is on paper: it could not be made on the same audio, because WakeNet runs only on Espressif chips.

## Tests

- From the bench: `voice_test_sound("tone_left" | "tone_right" | "tone_both")`, 1 kHz for 3 s; `voice_test_echo()`, S31 only, gives delay and attenuation of the echo in each microphone.
- Echo alignment on the S31: with `CONFIG_VOICE_TEST` and music playing the log writes every 5 s "echo: delay N samples".
- On a PC: `cd ../../test_voice && ./prepare.sh && make test`.
- On the HW-394 without microphones: `test_voice/board/prepare_board.sh`.
- MIMO against FAR_FIELD on the S31, without microphones: firmware with `CONFIG_VOICE_TEST`, then `test_voice/compare_afe.py <folder> <address>`.

## Never tested on an S31 board

- PDM reading, ESP-SR, processor and memory use.
- **Order of the microphones in the data:** documented for the ESP32-S3, not for the S31. It is checked by tapping gently on one microphone at a time and watching the levels on the page.
  If it is swapped, `kSlot` in `esp_audio_pdm.cpp` must be corrected; until it is right, direction and voice separation are wrong.
- **Offset between the two I2S controllers:** to be measured with `echo` before and after a mute with music playing; it must stay almost the same and never negative.
- **Mute:** clock stopped on pin 47, to be seen with an oscilloscope or from the levels at -90 dB.
