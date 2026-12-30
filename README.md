# H-Buddy

**An open-source smart speaker you can build yourself: round, covered in fabric, with four microphones.**

[Build manual (PDF)](docs/H-Buddy-Manual.pdf) · [Licences](LICENSE.md) · [Changelog](CHANGELOG.md)

![Computer drawing of H-Buddy, closed](case/images/closed.png)

*Computer drawing, not a photo.*

> [!WARNING]
> **Design preview. No H-Buddy has been built yet.**
> Pictures, sizes and checks come from the computer. Do not order the boards or print the whole case expecting a working speaker.
> Heat, air tightness and strength are estimates. It is not a certified product.

## What it is meant to be

- **Sound:** two 45 mm speakers in sealed chambers. It can also play through a Bluetooth speaker.
- **Hearing:** four microphones, with software that removes its own voice and music from what it hears.
- **Privacy:** the wake word is recognised on the device. No audio leaves it until the wake word, the button or a remote "talk" command. Then it goes to your Home Assistant, and from there to the assistant you choose; with cloud speech engines, to their providers.
- **Light and button:** a ring of 12 LEDs and one button. Hold it for 3 seconds to mute the microphones.
- **Own firmware:** C++ on ESP-IDF, with a web page for the settings, MQTT and updates from the browser.
- **Case:** 168 × 92 mm, 3D printed, with stretched fabric and no glue in sight. Powered by USB-C, no battery.

![Exploded view, computer drawing](case/images/exploded.png)

## Where it stands

| Part | State |
|---|---|
| Case | Designed and checked in 3D. **Four weak points still open**, see [the case](case/README.md) |
| Two circuit boards | Designed, production files ready. Never made |
| Firmware | Compiles for the final board. An early version ran on a plain ESP32: Wi-Fi and web page only |
| Voice and music | Written, never tried on the real chip |
| Home Assistant | The [protocol](docs/protocol.md) and the [H-Buddy integration](https://github.com/dnviti/ha-h-buddy) (HACS custom repository) are public. It has been **tried only with a simulated board** |

If you need a voice assistant for Home Assistant that works today, look at [Voice Preview Edition](https://www.home-assistant.io/voice-pe/) or [Satellite1](https://futureproofhomes.net/products/satellite1-smart-speaker).

## What is in here

| Folder | Content |
|---|---|
| [`docs/`](docs/) | Build manual, protocol, notes on privacy and wake words |
| [`case/`](case/README.md) | The case: STEP, STL, [print plates](case/print/h-buddy_plates.3mf), fabric patterns. [`design.md`](case/design.md) is the reference |
| [`pcb/`](pcb/README.md) | The two boards: KiCad projects, Gerbers and assembly files for JLCPCB and PCBWay |
| [`prototype/`](prototype/README.md) | The same circuit on a breadboard, to try before paying for the boards |
| [`firmware/`](firmware/README.md) | The program, its web page and its tests |

**Cost:** about **€370 for the first one**, or about €216 each if you make five. Some shipping, and VAT and customs on the boards, are not included. Prices read on 30 December 2026.

## What comes next

1. Breadboard prototype: four microphones, echo removal, Bluetooth.
2. Fix the four weak points of the case and print the test pieces.
3. First real boards, first real H-Buddy, with photos and video.

A crowdfunding campaign may follow, only once a real one works.

## Would you build one?

That is what I would like to find out. Tell me in the [Discussions](https://github.com/dnviti/h-buddy/discussions): would you spend about €370 and a weekend or more on your first one? What stops you? If you find a mistake, open an [issue](https://github.com/dnviti/h-buddy/issues). See also [how to help](CONTRIBUTING.md).

## How it was made

H-Buddy is an idea by Daniele Viti, who chose what it should do and how it should look. **Much of the case, the boards, the firmware and the texts was made with AI (Claude), and most checks and reviews were done by AI too.** No qualified engineer has reviewed it. Please read it with that in mind.

## Licence

Open source, share alike: hardware under **CERN-OHL-S-2.0**, software under **GPL-3.0-or-later**, documents under **CC BY-SA 4.0**. You can build, change and sell it, but you must give credit and publish your changes under the same terms. The name H-Buddy is not included. Details in [LICENSE.md](LICENSE.md).
