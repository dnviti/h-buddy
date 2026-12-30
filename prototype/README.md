# H-Buddy: the bench prototype

H-Buddy is the home speaker. This is its **tabletop test version, without a case**: the ESP32-S31-Function-CoreBoard-1 board, four microphones
already soldered on flex strips and two speakers, on a [breadboard](breadboard/README.md) or, if you like, on a perfboard.

**What it is for:** trying **four microphones, echo cancellation and Bluetooth** before ordering the [two SMD boards](../pcb/README.md).
Only those go into the [case](../case/design.md).

Status on 30 December 2026: **a design, nothing has been assembled or tested.** Why this board: [why-esp32-s31.md](../docs/why-esp32-s31.md).

**Start from the [breadboard](breadboard/README.md):** five blocks, one test after each.

![Schematic](schematic.svg)

## What to buy

Prices with Italian VAT, read on 29 and 30 December 2026 on the linked pages. The prototype costs **about €175 in parts**, plus €24–27 of shipping.

**Kamami** (Poland, ships to Italy; €1 = 4.43 zł)

| Part | Quantity | Total |
|---|---|---|
| [ESP32-S31-Function-CoreBoard-1](https://kamami.pl/en/esp32/1210213-espressif-esp32-s31-function-coreboard-1-plytka-rozwojowa-esp32-s31-z-ethernet-1gbs-wifi-6-i-usb-c.html) | 1 | €29.31 |
| [Shipping](https://kamami.pl/en/content/6-delivery-and-payment) | | about €8.25 |

**Farnell**

| Part | Quantity | Total |
|---|---|---|
| [KIT_IM72D128V01_FLEX kit](https://ie.farnell.com/infineon/kitim72d128v01flextobo1/evaluation-kit-mems-microphone/dp/3973644): 5 microphones already soldered on flex strips, 4 plus a spare | 1 | €74.73 |

Price from the Irish page (€61.25 plus VAT), 4 pieces available. The Italian site could not be read: check there the price and whether it sells to private customers.
As an alternative, [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/KITIM72D128V01FLEXTOBO1/16343836), $80.25, 35 pieces.

**Otronic** (Netherlands)

| Part | Quantity | Total |
|---|---|---|
| [MAX98357A amplifier](https://www.otronic.it/it/dac-i2s-con-amplificatore-da-3w-max98357a) | 2 | €10.70 |
| [40-pin male header](https://www.otronic.it/it/header-maschio-a-40-pin-2-54mm-nero): for amplifiers, microphone wires and perfboard | 2 | €1.30 |
| [Pair of JST-PH 4-wire leads](https://www.otronic.it/it/set-di-connettori-pigtail-micro-jst-ph-4-pin-maschio-femmina), for microphones and controls | 5 | €6.75 |
| [WS2812B light on a round board](https://www.otronic.it/it/led-con-chip-ws2812b-su-mini-pcb) | 1 | €0.85 |
| [White 12 × 12 button](https://www.otronic.it/it/pulsante-momentaneo-impulso-12x12x7-bianco) | 1 | €0.75 |
| [470 µF 16 V capacitors](https://www.otronic.it/it/10x-condensatore-470uf-16v-elettrolitico-elco-nero), 2 are needed | 10 | €2.99 |
| [Resistor assortment](https://www.otronic.it/it/set-di-600-resistori-30-tipi-1-4-watt-1): 47 Ω, 330 Ω, 300 kΩ | 1 | €3.49 |
| [1N4007 diodes](https://www.otronic.it/it/10x-diodo-1n4007-1000v-1a), 1 is needed | 10 | €1.99 |
| [Red-black cable, 1 m](https://www.otronic.it/it/cavo-a-2-conduttori-22awg-o1-3mm-rosso-nero-1-metro), for the speakers (back in stock on 12 January) | 1 | €0.95 |
| [USB-C power supply 5 V 3 A](https://www.otronic.it/it/adattatore-di-alimentazione-5v-3a-con-connessione-usb-c-15w) (back in stock on 12 January) | 1 | €7.49 |
| **Total**, plus shipping between €6.95 and €10.65 | | **€37.26** |

**SoundImports:** 2 [Dayton Audio DMA45-8 speakers](https://www.soundimports.eu/en/dayton-audio-dma45-8.html), €29.30, plus €8.45 of shipping.

**Jumpers for the breadboard:** about €4.60, from Otronic and Robotstore: see [the list](breadboard/README.md).

**Not counted, to have at hand:** AWG30 wire, soldering iron, multimeter and an 830-point breadboard. Another 5 V 3 A USB-C charger is fine too.

**Only if you also build the perfboard**, €3.70 more:

| Part | Quantity | Total |
|---|---|---|
| [2×20 female-female ribbon cable, 15 cm](https://kamami.pl/en/raspberry-pi-prototyping/565625-ribbon-cable-with-female-idc-2-54mm-40-wire-connectors-5906623473465.html) | 1 | €1.20 |
| [6 × 8 cm perfboard](https://www.otronic.it/it/piastra-sperimentale-per-prototipazione-6x8cm-verde) | 1 | €1.60 |
| [3 × 7 cm perfboard](https://www.otronic.it/it/scheda-sperimentale-per-prototipazione-3x7cm-verde), half of it for the controls; skip it if you have one left over | 1 | €0.90 |

**In the final version** only the speakers and the power supply are reused. The SMD boards have their own microphones and amplifiers.

**If a part is missing**

| Part | Alternative |
|---|---|
| CoreBoard | [Mouser](https://lv.mouser.com/en/ProductDetail/Espressif/ESP32-S31-Function-Coreboard-1?qs=bDnubaabCY98bT%252BEdlsY2g%3D%3D), €17.52 plus VAT, zero pieces today |
| Microphones | Twin kit KIT_IM73D122V01_FLEX: same shape, same wires, a little better. Today it is at zero at [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/KITIM73D122V01FLEXTOBO1/16999573). If you find it, the program must be told |
| Amplifier | [Adafruit 3006](https://www.adafruit.com/product/3006), same shape |

The four microphones must be of the same type.

## Why these parts

**Microphones.** Espressif asks for [at least 62 dB of signal-to-noise ratio and differences within 1 dB](https://docs.espressif.com/projects/esp-sr/en/latest/audio_front_end/Espressif_Microphone_Design_Guidelines.html).

| Model | Status | Noise | Why, or why not |
|---|---|---|---|
| **[Infineon IM72D128V01](https://www.infineon.com/part/IM72D128)** | active and preferred | 72 dB, ±1 dB | **chosen for the prototype:** 3.3 V, 4 wires, already soldered, can be bought today |
| [Infineon IM73D122V01](https://www.infineon.com/part/IM73D122) | active and preferred | 73 dB, ±1 dB | **chosen for the SMD board;** not here, because the kit cannot be found |
| [TDK T5848](https://invensense.tdk.com/products/digital/t5848), T5838 | in production | 68 dB, ±1 dB | 1.8 V only: other components would be needed |
| Infineon IM69D130 | active | 69 dB | only in pairs on a large board |
| [Knowles SPK0641](https://soldered.com/products/mems-microphone-spk0641ht4h-breakout), €6.95 | | about 64 dB | cheap, but below the required 65 |
| TDK ICS-43434 | out of production | 65 dB | excluded |

An honest limit: the converter of the ESP32-S31 works at 16 bits and this microphone has a low signal. In practice, in the voice band, about 66 dB remain (computed).

**Two clocks from the same source.** One clock wire goes to the four microphones, another to the speakers. The ESP32-S31 [converts the microphone signal by itself](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s31/api-reference/peripherals/i2s.html),
two for each data wire. The four stay aligned and the program always knows what it is playing while it listens.

**Speakers and music: the real limits.** The speakers can take 10 W and here they get 0.8 each.

- **Bass:** below about 200 Hz it falls off quickly: that is the limit of a 45 mm speaker. No power supply changes it.
- **Volume:** about 76 dB per speaker at 1 metre. Fine for listening in the kitchen, not for a party.
- **To get a little more** you cut the `GAIN` wire of the two amplifiers: about 3 dB more, but at maximum the sound distorts and the echo
  is cancelled less well. Try it as it is first.
- **For real bass** there is the Bluetooth output to a large speaker.
- **Stereo:** with the speakers close together the effect is hardly noticeable.

## Power

**Verdict:** it works even at full volume, with a 5 V 3 A power supply.

- On the [official schematic](https://dl.espressif.com/schematics/esp32-s31-function-coreboard-1-schematics.pdf) the 5 V passes through a single component, the LM66200, which handles [2.5 A and loses about 0.03 V](https://www.ti.com/lit/ds/symlink/lm66200.pdf).
  Then it goes to pins 39 and 40 of J2.
- Both USB-C sockets have the right resistors: a USB-C to USB-C cable works too.
- Use the **"USB-UART"** socket: it powers and programs. The other one is not needed.

| Part | Peak on the 5 V |
|---|---|
| Two amplifiers, continuous tone at maximum | 0.37 A |
| ESP32-S31 transmitting | 0.28 A (computed from [375 mA at 3.3 V](https://documentation.espressif.com/esp32-s31-wroom-3_datasheet_en.pdf)) |
| Light, wired network, microphones | 0.2 A (estimate) |
| **Total** | **about 0.85 A**, out of 2.5 available |

Do not plug anything into the USB-A socket: it can draw another 0.5 A.

## Pins

Number = pin of J2 on the CoreBoard and of H1 on the perfboard: they are the same.

| GPIO | J2 | Net | Goes to |
|---|---|---|---|
| 47 | 13 | CLK_ESP | R1, then the clock of the four microphones |
| 48 | 14 | BCLK_ESP | R2, then the clock of the amplifiers |
| 46 | 16 | WS | channel of the amplifiers |
| 44 | 18 | MIC_A | data of microphones M1 and M2 |
| 42 | 20 | MIC_B | data of microphones M3 and M4 |
| 38 | 22 | AMP_DIN | DIN of the two amplifiers |
| 3 | 10 | BUTTON | button to ground |
| 1 | 12 | LED_ESP | R6, then the light |
| – | 39, 40 | 5V | amplifiers, C1, C2, D1 |
| – | 35, 36 | 3V3 | microphones, R7 |
| – | 33, 34, 37, 38 | GND | ground |

They all work at 3.3 V and none of them decides the boot: the delicate ones are [36, 37, 60 and 61](https://documentation.espressif.com/esp32-s31_datasheet_en.pdf). GPIO45 stays free. The codec and the amplifier of the CoreBoard use other pins and are left alone.

Nets that do not touch the board: **MIC_CLK** (R1, the four microphones), **BCLK** (R2, amplifiers), **SD_RIGHT** (R7, SD of U3), **LED** (R6, J6.3), **5V_LED** (D1, J6.4).

## Wires of microphones, controls and speakers

| Group | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| J1, J2, J3, J4: microphones M1, M2, M3, M4 | V (3.3 V) | G (ground) | C (clock) | D (data) |
| J6: button and light | button | ground | light data | light 5 V |

J5 no longer exists: it belonged to the side switch. The other numbers have stayed the same, for the resistors too.

The wires have an inline connector halfway. Follow the number, not the colour.

- **Where the microphones are** (from the listener's side): M1 on the left, M2 on the right, M3 at the front, M4 at the back. The sound hole is 35 mm from the centre.
- **Channel:** on the flex strip join `S` to `G` for M1 and M3, `S` to `V` for M2 and M4. Two alike on the same wire disturb each other.
- **Soldering the strips:** the wires go on the lettered pads, as [Infineon intends](https://community.infineon.com/t5/Knowledge-Base-Articles/FAQs-XENSIV-MEMS-microphone-flex-kit/ta-p/1035567). Fine tip, sound hole covered with paper tape.
- **Length:** no more than 15 cm between board and microphone, connector included. It is the length tested by Infineon.
- **Speakers:** the one on the listener's left goes to U2, the right one to U3. Neither of the two wires goes to ground.

**How to turn the microphones off.** Hold the button until the light turns red, after 3 seconds, and release it within 6. If it flashes red release it at once: **at 10 seconds it erases all settings.** It can also be done from the web page and from Home Assistant, and it stays that way after a restart.
The program stops the microphone clock and discards the audio. **It is a command of the program, not an electrical disconnection.** To be certain, unplug the power cable.

## Perfboard (optional)

The same connections soldered on a board, for a test bench that does not come loose. **It has no case.** It is not needed for the tests: the breadboard is enough.

![Perfboard](perfboard.svg)

The wires on the back are insulated: **solder them at the ends and at the marked joints** (filled dots), six of which are in free holes: `G17`, `H16`, `J13`, `K11`, `V01`, `Y13`.
Where two wires cross, in 23 points, they are not soldered and do not touch.

1. Solder the resistors and D1, lying flat. The white band of D1 goes in `D09`.
2. Solder the amplifiers **without the screw terminal block**, with the seven pins towards H1. The speaker wires are soldered into the `+` and `−` holes.
3. Solder the two 20-pin rows of H1, long tips up. Plug in the ribbon cable only to keep them aligned, then pull it off.
4. Solder C1 and C2 and lay them flat as in the drawing. The `−` sign goes in `AA08` and in `L18`.
5. Solder the leads J1–J4 and J6 from the component side and hold them with a drop of hot glue.
6. **The wires on the back come last:** first 5V and GND with thick wire, then the others.
7. With the multimeter check that `5V`, `3V3` and `GND` are not shorted to each other.
8. Fit the ribbon cable: **the red wire goes on pin 1 at both ends.** Reversed, it shorts the 5 V. Before turning the power on check that
   pin 1 of J2 has continuity with `D02` and pin 40 with `W03`.
9. Turn the power on. On the `SD` pin measure about 5 V on U2 and **between 0.95 and 1.25 V on U3**. If it is outside, stop: the right channel is not selected properly.
10. Connect microphones, controls and speakers. Test at low volume.

## What is still uncertain

- The datasheet of the ESP32-S31 is still provisional.
- Reading four microphones together with the speakers is allowed by the documentation but **has not been tested**. It is the first thing to verify.
- Four microphones need a lot of computing. If the ESP32 cannot cope with Wi-Fi and music as well, the program can use three or two: the loss shows mostly when several people speak.

## Files

- `generate.py` rebuilds `schematic.svg`, `perfboard.svg` and `components.json` (it uses `shared_parts.json`); it stops if a net is incomplete or two wires overlap.
- [breadboard/](breadboard/README.md): the complete circuit on a breadboard, with step-by-step tests and a PDF to print.
- Program: [firmware/README.md](../firmware/README.md). Link to the assistant: [protocol.md](../docs/protocol.md) and [software.md](../docs/software.md).
