# Licences

Copyright © 2026 Daniele Viti

H-Buddy is open source. Different parts use different licences, all of the "share alike" kind.

| Part | Folders | Licence |
|---|---|---|
| **Hardware**: case, boards, prototype, fabric patterns, bill of materials | `scatola/`, `pcb/`, `prototipo/` (except scripts) | [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt) |
| **Software**: firmware, web page, all `.py`, `.sh`, `.js` and `.mjs` scripts in any folder | `firmware/` and scripts | [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt), with the permission below |
| **Documents and pictures**: manual, guides, README, drawings, renderings | `documenti/`, `*.md`, `*.png` | [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) |

Where two rows match, documents and pictures (`.md`, `.png`, the manual) follow the third row and scripts follow the second. Data files (`.json`, `.csv`, `.svg`) follow the folder they are in.

Source Location: <https://github.com/dnviti/h-buddy>

## What this means

You may use, build, change, share and also sell H-Buddy. In return:

1. **Give credit.** Keep the copyright notices, name Daniele Viti and link to this repository.
2. **Share your changes.** If you distribute a modified version, or products made from it, you must offer its complete sources under the same licence.
3. **Say what you changed.**

This summary is only a help. The licence texts are what counts.

## Name and logo

The licences cover the design and the code, **not the name**. A modified or commercial version must not be called "H-Buddy" or suggest that it comes from, or is approved by, Daniele Viti. You may write "based on H-Buddy".

## Additional permission for the firmware (GPL version 3, section 7)

If you modify this program, or any covered work, by linking or combining it with ESP-IDF, ESP-SR or other libraries supplied by Espressif Systems (or a modified version of those libraries), including their parts that Espressif Systems supplies only in binary form, the licensors of this program grant you additional permission to convey the resulting work. The Corresponding Source for such a work need not include the source of the parts that Espressif supplies only in binary form.

## Parts by other people

They keep their own licence.

| What | Where | Licence |
|---|---|---|
| Wake-word models `okay_nabu`, `hey_jarvis`, the voice detector and the test recording | `firmware/components/voce/modelli/`, `firmware/components/voce/prova/okay_nabu.pcm` | Apache-2.0, see `LICENSE` and `NOTICE` there |
| Some footprints, symbols and 3D shapes of electronic parts, from the [KiCad libraries](https://www.kicad.org/libraries/license/) | `pcb/`, and inside the 3D assembly in `scatola/solidcraft/` | CC-BY-SA-4.0 with the KiCad exception |
| Font of the web page | `firmware/components/web/interfaccia/sorgenti/` | SIL Open Font License, see `OFL.txt` there |
| ESP-IDF, esp-tflite-micro, esp-nn, mdns, mqtt, led_strip and others | downloaded when building | mostly Apache-2.0 |
| ESP-SR (echo cancellation) and `esp_new_jpeg` | downloaded when building | Espressif's own licences: **only for use on Espressif chips** |

Product and company names belong to their owners. H-Buddy is an independent project, not affiliated with Home Assistant, the Open Home Foundation, Espressif, Infineon or anyone else named here.

## No warranty

Everything is provided as is. **H-Buddy has never been built or tested, and it is not a certified product.** Whoever builds, uses or sells one is responsible for its safety and for the rules that apply where they live.
