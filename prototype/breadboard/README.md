# H-Buddy: breadboard prototype

The H-Buddy test bench: it is for trying four microphones, echo cancellation and Bluetooth **before** ordering the [SMD boards](../../pcb/README.md).
It uses the same GPIOs as the SMD boards, so what you learn here is still valid afterwards. It has no case.

Status on 30 December 2026: **a design, nothing has been assembled.** The connections are checked by a script against `components.json`. The test commands are compiled but have never been used on a board.

## In short

- **One 830-point breadboard** is enough.
- It is assembled in **five blocks**, with a test after each one. If a test does not come out right, stop there.
- Some soldering is needed: the microphone wires, the amplifier pins and the light.
- Keep the volume **low**: breadboard contacts are not made for the full current.
- Only the speakers and the power supply are reused in the final version.

![Complete prototype](drawings/breadboard.svg)

## What you need

The main parts and their prices are in the [prototype list](../README.md): do not buy them twice.

| Part | Quantity |
|---|---|
| CoreBoard ESP32-S31 | 1 |
| Infineon IM72D128V01 microphone kit (5 strips) | 1 |
| MAX98357A amplifier | 2 |
| DMA45-8 speaker | 2 |
| 12 × 12 button, WS2812B light | 1 of each |
| JST-PH 4-wire leads, in pairs | 5 |
| 470 µF 16 V capacitors | 2 |
| Resistors: 2 of 47 Ω, 1 of 330 Ω, 1 of 300 kΩ | 4 |
| 1N4007 diode | 1 |
| USB-C power supply 5 V 3 A | 1 |
| 40-pin male header, to be snapped | 2 |
| [10 cm female-male leads](https://www.otronic.it/it/cavi-jumper-dupont-40-pezzi-male-female-ponticelli-da-10cm-per-breadboard), €1.70 | 40 |
| [Rigid jumper wires, 140 pieces](https://www.robotstore.it/Confezione-ponticelli-per-breadboard-Kit-da-140-pezzi), €2.90 | 1 |
| 830-point breadboard | 1 |

For the jumpers: about €4.60 plus shipping. If you do not have a breadboard, [a new one costs €2.39](https://www.otronic.it/it/breadboard-830-fori-per-prototipazione).

You also need a multimeter, a fine-tipped soldering iron and card.

## How to read the holes

- `f23` = row f, column 23. The five holes a–e of a column are joined together, and so are f–j.
- `T+` and `T-` = the supply rails at the **top**. `B+` and `B-` = the ones at the **bottom**. The number only says which column you are near: any hole of the same rail will do.
- **Follow the + and − signs printed on your breadboard:** the order of the two rails may differ from the drawing.
- `J2.13` = pin 13 of connector J2 on the CoreBoard.
- **The top carries 3.3 V, the bottom 5 V.** Never swap them: 5 V on the microphones destroys them.
- The wires starting from `J2` are female-male leads; the others are jumpers, with the length including the tips. The colours apply to the leads.
- If the coloured line is broken in the middle, add a bridge: on many breadboards the two halves are not joined.

## First: the parts to solder

**Microphones.** Each strip has five pads with printed letters. Infineon intends the wires to be soldered to them directly.

1. Cover the sound hole, on the side without the chip, with a small piece of paper tape. Remove it at the end.
2. On **M1 and M3** join `S` to `G`. On **M2 and M4** join `S` to `V`. Write the name on the strip straight away.
3. Solder half a 4-wire JST lead: wire 1 to `V`, 2 to `G`, 3 to `C`, 4 to `D`. Little solder, a couple of seconds per joint.
4. Check with the multimeter that `V`, `D`, `C` and `G` do not touch each other. Hold the wires with a drop of glue.
5. On the other half of the lead solder 4 male pins, in the same order. From the microphone to the pins **no more than 15 cm**.

**Light.** With the 4-wire lead: 3 to `DIN`, 4 to `5V`, 2 to `GND`. Wire 1 stays free. At the end, 3 pins in the order DIN, 5V, GND.

**Amplifiers.** Solder the 7 pins under the module and the two speaker wires into the `+` and `−` holes. Do not fit the screw terminal block.

## The test program

From the computer, in the `firmware` folder: `./hb flash s31 bench`. Then open the terminal at 115200 and type one command per line. Every reply starts with `TEST`. Wi-Fi is not needed. The full list is in `firmware/README.md`, "Bench commands".

Flash the program **before** assembling: that way the test of block 1 already tells you whether the board is fine.

## Assembly

Rules for every block: unplug the USB before touching a wire. Place the parts first, then the wires in the order of the table. Check every hole again before turning the power back on.

### Block 1: power

Parts: C1 and C2. The side with the light stripe, the minus, goes on the `B-` rail.

![Block 1](drawings/block-1.svg)

<!-- wires 1: written by generate.py -->

| No. | From | To | Colour | Length | Net |
|---|---|---|---|---|---|
| 1 | J2.39 | B+46 | red | 10 cm | 5V |
| 2 | J2.40 | B+48 | red | 10 cm | 5V |
| 3 | J2.37 | B-46 | black | 10 cm | GND |
| 4 | J2.38 | B-48 | black | 10 cm | GND |
| 5 | J2.33 | B-25 | black | 10 cm | GND |
| 6 | J2.34 | B-27 | black | 10 cm | GND |
| 7 | J2.35 | a38 | orange | 10 cm | 3V3 |
| 8 | J2.36 | b38 | orange | 10 cm | 3V3 |
| 9 | d38 | T+39 | orange | 3.5 cm | 3V3 |
| 10 | T-24 | B-24 | black | 5.5 cm | GND |
| 11 | T-46 | B-45 | black | 5.5 cm | GND |

<!-- end wires 1 -->

**Test, without power.** With the multimeter in ohms, between `B+` and `B-`, between `T+` and `T-`, between `T+` and `B+`: the value may rise slowly, but it must not stay near zero.

**Test, with the USB.**

| Do | Expected | If it is not right |
|---|---|---|
| Measure between `B+` and `B-` | 4.75–5.25 V | Zero: wires 1–4 or the power supply. Below 4.7: poor USB cable |
| Measure between `T+` and `T-`, at **both ends** | 3.2–3.4 V | Zero on one side only: rail broken in the middle, add the bridge |
| Type `board` | `TEST board: … esp32s31, flash 16 MB, PSRAM 16 MB, models yes` | No reply: use the "UART" socket and check the 115200 speed. `models no`: flash the program again |

If something gets hot or the 5 V collapses, unplug at once: there is a short.

### Block 2: one microphone

Parts: lead M1 and R1 (47 Ω).

![Block 2](drawings/block-2.svg)

<!-- wires 2: written by generate.py -->

| No. | From | To | Colour | Length | Net |
|---|---|---|---|---|---|
| 12 | J2.13 | f23 | blue | 10 cm | CLK_ESP |
| 13 | T+17 | j17 | orange | 1.5 cm | 3V3 |
| 14 | T-18 | j18 | black | 2 cm | GND |
| 15 | J2.18 | i20 | purple | 10 cm | MIC_A |

<!-- end wires 2 -->

| Do | Expected | If it is not right |
|---|---|---|
| `levels 10` in silence, then speaking from half a metre | M1 rises by at least 15 dB when you speak | Always still: wires 12–15, then the solder joints on the strip |

Look only at M1. **M2 may copy M1 and that is normal:** they share the same wire and M2 is not there yet. M3 and M4 stay still.

Indicative values, computed from the datasheet and without any gain from the program: about −90 dBFS in a quiet room, −70 when speaking. The difference matters, not the number.

### Block 3: four microphones

Parts: leads M2, M3 and M4. Mount the strips on the template on the last page.

![Block 3](drawings/block-3.svg)

<!-- wires 3: written by generate.py -->

| No. | From | To | Colour | Length | Net |
|---|---|---|---|---|---|
| 16 | T+12 | j12 | orange | 1.5 cm | 3V3 |
| 17 | T-13 | j13 | black | 2 cm | GND |
| 18 | T+7 | j7 | orange | 1.5 cm | 3V3 |
| 19 | T-9 | j8 | black | 2 cm | GND |
| 20 | T+3 | j2 | orange | 1.5 cm | 3V3 |
| 21 | T-4 | j3 | black | 2 cm | GND |
| 22 | g19 | g14 | blue | 2 cm | MIC_CLK |
| 23 | h14 | h9 | blue | 2 cm | MIC_CLK |
| 24 | g9 | g4 | blue | 2 cm | MIC_CLK |
| 25 | h20 | h15 | purple | 2 cm | MIC_A |
| 26 | h10 | h5 | grey | 2 cm | MIC_B |
| 27 | J2.20 | i10 | grey | 10 cm | MIC_B |

<!-- end wires 3 -->

| Do | Expected | If it is not right |
|---|---|---|
| `levels 10`, speaking from one metre above the centre | four close values, within about 3 dB | One still: its wires 1–4. One lower: tape left on the hole |
| Scratch the card gently next to a hole, one at a time | the right microphone rises more | Two of the same pair rise equally: `S` soldered the same way on both |
| `mute on`, then `mute off` | `TEST mute: muted`, then `TEST mute: live` | `disconnected`: no microphone gives a signal, look at wires 12, 15 and 27. `mute not confirmed`: restart and try again |

Pairs: M1 with M2, M3 with M4. If a whole pair is missing look at its data wire: 15 for the first, 27 for the second.

### Block 4: one amplifier

Parts: U2 with the left speaker, R2 (47 Ω).

![Block 4](drawings/block-4.svg)

<!-- wires 4: written by generate.py -->

| No. | From | To | Colour | Length | Net |
|---|---|---|---|---|---|
| 28 | J2.14 | a45 | green | 10 cm | BCLK_ESP |
| 29 | J2.16 | a48 | yellow | 10 cm | WS |
| 30 | J2.22 | a50 | brown | 10 cm | AMP_DIN |
| 31 | B+49 | a51 | red | 2 cm | 5V |
| 32 | B+51 | a52 | red | 1.5 cm | 5V |
| 33 | B-53 | a53 | black | 2 cm | GND |
| 34 | B+54 | a54 | red | 1.5 cm | 5V |

<!-- end wires 4 -->

Before the sound, measure the `SD` pin of U2: about 5 V.

| Do | Expected | If it is not right |
|---|---|---|
| `tone left` | a clean note for 3 seconds | No sound: wires 28–30, then `SD`. It crackles: CoreBoard ground or wire 28 |
| `tone right` | silence | It plays anyway: `SD` of U2 is not at 5 V |
| `levels 10` while it plays | the microphones rise and then go back to where they were | They stay high: interference, see "Real limits" |

### Block 5: everything

Parts: U3 with the right speaker, R7 (300 kΩ), button, light, R6 (330 Ω), D1. The white band of D1 goes in `a40`.

![Block 5](drawings/block-5.svg)

<!-- wires 5: written by generate.py -->

| No. | From | To | Colour | Length | Net |
|---|---|---|---|---|---|
| 35 | d48 | d56 | yellow | 3 cm | WS |
| 36 | c49 | c57 | green | 3 cm | BCLK |
| 37 | b50 | b58 | brown | 3 cm | AMP_DIN |
| 38 | B+59 | a59 | red | 1.5 cm | 5V |
| 39 | B-61 | a61 | black | 2 cm | GND |
| 40 | B+61 | a62 | red | 1.5 cm | 5V |
| 41 | T+61 | e63 | orange | 3.5 cm | 3V3 |
| 42 | J2.10 | a34 | white | 10 cm | BUTTON |
| 43 | T-36 | j36 | black | 2 cm | GND |
| 44 | J2.12 | a43 | yellow | 10 cm | LED_ESP |
| 45 | B-41 | a41 | black | 2 cm | GND |

<!-- end wires 5 -->

Before the sound, measure `SD` of U3: **between 0.95 and 1.25 V**. If it is outside, check R7 and wire 41.

| Do | Expected | If it is not right |
|---|---|---|
| `tone right`, then `tone both` | only the right one, then both | Right one silent: wires 35–40. It plays on the left: `SD` of U3 |
| `light red`, `light green`, `light blue` | that colour for 5 seconds | Off: D1 reversed, or `DIN` and `5V` swapped |
| `button`, then press twice | `pressed` and `released`, at the end `2 presses` | Always pressed or never: wires 42 and 43 must touch two opposite corners of the button |
| `echo` | for each microphone a delay of a few ms, similar for all, and an attenuation | `M3 not heard` and `(incomplete)` at the end: look at that microphone; if it is all of them, the speakers |

If everything is right, flash the real program with `./hb flash s31` and pair it in Home Assistant. Then try mute: hold the button until the light turns red, after 3 seconds, and **release it at once**. The wake word no longer answers. Do it again to go back to listening. It is a command of the program, not an electrical disconnection.

**Warning:** beyond 6 seconds the light flashes red. **At 10 seconds it erases all settings.**

## Real limits

- **Microphone clock.** It runs at 3 MHz. Infineon has tested wires up to 15 cm; here, between lead, breadboard and strip, M4 reaches about 30. **It may not hold.** Signs: crackling, values that jump, a microphone that comes and goes. Remedies, in order: shorter microphone wires, wire `C` twisted with `G`, then the command `clock reduced` (2 MHz instead of 3). It answers `TEST clock: reduced` and stays saved; `clock normal` goes back. The change stops the music and may shift the levels a little: run `levels 10` again and compare the four microphones again.
- **Ground.** The six black wires to J2 and the two between top and bottom are all needed. With only one, the speakers disturb the microphones.
- **Volume.** Stay below half. A breadboard contact carries about 1 A, and a bad contact makes the 5 V drop until the board restarts.
- **Long wires near the antenna.** Keep the left side of the CoreBoard clear.
- **Sound.** Bare speakers have almost no bass. Put each one in a closed jar of about 0.14 litres (like the chambers of the case), sealed with tape.
- **Echo.** It tells you whether the chain works, not how good it will be: in the real case the boards, plastic, distances and sealing change. The test must be repeated there.
- **It does not decide the purchase of the speakers:** final quality and volume can only be judged in the case.

## After the prototype

If microphones, echo and Bluetooth hold up, the [SMD boards](../../pcb/README.md) are ordered.

If you want a test bench that does not come loose there is the optional [perfboard](../README.md): you cut the male pins off the leads and solder the same wires,
with the same numbers (J1–J4 microphones, J6 controls).

## Files

- `h-buddy-breadboard.pdf`: this document, to be printed **at 100%**.
- `drawings/`: the complete drawing, the five blocks and the template.
- `generate.py`: checks the connections, then rebuilds drawings, table and PDF.

![Template](drawings/mic-template.svg)
