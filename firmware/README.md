# H-Buddy firmware

C++ on ESP-IDF 6.1.1, without Arduino, PlatformIO or ESPHome (PlatformIO 9.0.0 does not support the ESP32-S31). The contract between modules,
page and Home Assistant is in [`../docs/protocol.md`](../docs/protocol.md); the fields of the APIs in
[`components/web/ui/FIELDS.md`](components/web/ui/FIELDS.md).

## Commands

```bash
./hb prepare              # only once: ESP-IDF in ~/.local/share/h-buddy (about 6 GB)
./hb build hw394          # bench for the program, lite voice
./hb build s31            # CoreBoard of the breadboard prototype, complete
./hb build s31_smd        # SMD boards, the final version
./hb flash hw394          # builds and writes over the cable; the settings stay
./hb test                 # logic tests on the PC: "prepare" and a "build hw394" are needed first
```

Before every S31 build `test/consistency.py` compares pins, microphone positions and axes with `../prototype/components.json`: if they do not match, the build stops.

The file to load from the page is `build/<board>-<voice>/h-buddy-<board>.bin`: the page refuses the file of a different board. Several people together: `HB_BUILD=/tmp/mine ./hb …`.

| Target | Board | What is there |
|---|---|---|
| `hw394` | ESP32, 4 MB, no PSRAM | Network, page, updates, MQTT, assistant, written questions. Voice is **lite**: no microphone and no sound, the audio received is consumed at the right pace. `./hb build hw394 voice` puts in the real voice |
| `s31_smd` | SMD board (`pcb/`) | Like `s31`, with 12 ring LEDs, IM73D122 microphones and log over the USB of the chip (`/dev/ttyACM0`). **Only compiled** |
| `s31` | ESP32-S31-Function-CoreBoard-1, 16 MB, 16 MB of PSRAM: the [breadboard prototype](../prototype/README.md) | Everything, with Bluetooth output. **Only compiled: no S31 board has been tested yet** |

A new board is a folder in `boards/`: `board.h` (pins), `partitions.csv`, `sdkconfig`. `s31_smd` reuses those of `s31` and writes only the differences.

## First power-on

1. Connect with the phone to the Wi-Fi `H-Buddy-XXXX` (open). If the page does not open by itself: `http://192.168.4.1`.
2. Choose the name, the home Wi-Fi and the page password.
3. From then on: `http://h-buddy-xxxx.local` or the address shown.

Until step 2 anyone nearby can enter the setup, and the Wi-Fi password travels over an open network: better to do it at once.
Without the home network for 5 minutes the access point comes back on, but the page asks for the password.

**Assistant.** The voice part needs a Home Assistant integration that speaks the [protocol](../docs/protocol.md): [ha-h-buddy](https://github.com/dnviti/ha-h-buddy)
(HACS custom repository), **tried only with a simulated board**. The Home Assistant address is entered in the page, under "Home assistant";
as long as it is empty H-Buddy shows as not configured and does not try to connect.

**From a firmware earlier than 0.5.0** the names of the saved settings have changed: write 0.5.0 over the cable, then do the first setup and the pairing again.

## Button and light

The short press can also be given from the page, from Home Assistant and from MQTT (`<base>/button/command`, `PRESS`): same function, at most one
every half second, and whoever presses gets the result. From a distance the light and the start sound of listening are always there. The factory reset stays only on the real button.

| Held for | On release |
|---|---|
| less than 3 s | "talk" or "stop", as chosen in the page |
| 3 to 6 s | microphones off or back on; the light turns red (turns them off) or green (turns them back on) when it is time to release |
| 6 to 10 s | nothing: the light flashes red as a warning |
| 10 s | erases everything, without waiting for the release |

**Mute.** It stops the microphone clock and stays after a restart; it can also be controlled from the page, Home Assistant and MQTT. Written questions and music
work all the same. It is a command of the program, **not an electrical disconnection**: to be certain, unplug the cable. The factory reset and a return to a
firmware earlier than 0.5.0 clear it.

| Light | Meaning |
|---|---|
| breathing blue | setup |
| slow orange | offline or assistant not connected |
| off | idle |
| steady blue / purple / green | listening / thinking / speaking |
| steady dim red | microphones off: visible also with the light disabled |
| flashing red | listening was requested with the microphones off |
| bright red | error |
| fast white | update |

## Robustness

- **Update in two copies.** The new firmware starts on trial: it is confirmed after at least 30 seconds, if voice, page, network and memory are fine. If it
  crashes, or is not healthy within 5 minutes, the previous one comes back and the page says so. The file is checked (board, project, SHA-256) but **not signed**:
  whoever has the page password can load any firmware.
- **Recovery.** After 4 crashes in a row only network, page and update start.
- **Log** in RTC memory (6 kB): it stays after a crash, it is lost by removing power. The downloadable diagnostics contain no passwords or copies of the memory.
- **Page password** kept as a PBKDF2 fingerprint; 5 errors lock that address out for 1 minute, then 2, 4… up to 32. The lockout remembers only
  **8 addresses**: whoever is in the home network and uses more can get around it. The Wi-Fi and MQTT passwords are saved in clear in the flash, because encrypting it means
  writing the eFuses: whoever has the board in hand can read them.
- The page is **http**: the password travels in clear in the home network. The connection to Home Assistant is instead TLS with a verified certificate.
- **MQTT** (off by default) is **plain TCP**: its password and the commands travel in clear in the network. Whoever can write to the MQTT server can turn
  muted microphones back on and start listening.
- **Fallback network.** After 5 minutes without the home Wi-Fi the access point comes back on, **open**: there the page password travels in clear for
  anyone nearby. Do not open the page with strangers around.
- The chip temperature on the ESP32 is not calibrated: it is only good for seeing whether it changes.

## Modules

`common` (contract), `system` (settings, network, light, button, MQTT, update, health), `web`, `assistant` (WebSocket and music), `voice`,
`voice_lite`, `bluetooth`. Network and web are on core 0, audio on core 1.

A new setting is a row in the table of `components/system/config.cpp`: JSON, memory and checks read it from there.

`bench` (`./hb flash hw394 bench`) adds serial commands for the tests: raw web requests, fake button, faults. It is not the firmware for the home.
With it, `python3 test/board/board_tests.py` tests malformed requests, button, broken update, crashes, recovery and factory reset.
**As of 29 December 2026 this sequence has not been run yet:** the board was unplugged.

## Bench commands

To assemble a prototype: `./hb flash s31 bench` (or `hw394 bench`), terminal at 115200, one command per line. Every reply starts with `TEST `.
For now they are only compiled: none has been tested on a board yet.

| Command | Reply |
|---|---|
| `board` | `TEST board: H-Buddy S31, firmware …, chip esp32s31, flash 16 MB, PSRAM 16 MB, models yes` |
| `button` | for 15 seconds, at every change, `TEST button: pressed` or `released`; then `TEST button: end, N presses` |
| `light red`, `green`, `blue`, `off` | `TEST light: red`; lasts 5 seconds |
| `levels 10` | every second `TEST levels: M1 … M2 … M3 … M4 … dBFS` |
| `mute`, `mute on`, `mute off` | `TEST mute: live`, `muted` or `disconnected`; with `on` or `off` it changes it first |
| `tone left`, `right`, `both` | `TEST tone: left, 1000 Hz, 3 s`, low volume |
| `echo` | `TEST echo: M1 … ms … dB M2 …`: delay and attenuation relative to the digital signal. A microphone that does not hear gives `not heard`. Good if the delays are positive, of a few ms and similar to each other |
| `clock reduced`, `clock normal` | `TEST clock: reduced`: microphones at 2.048 MHz instead of 3.072, a remedy for long wires. It stays saved |
