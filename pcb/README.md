# H-Buddy: the SMD boards

**H-Buddy** is the home speaker. This is the professional version of the circuit: two boards already assembled by a factory, in place of the CoreBoard, the modules and the wires of the [bench prototype](../prototype/README.md).

**Status on 30 December 2026: designed and checked on the computer. Never built, never tested.** No order has been placed.

Main **v1.2** and control **v1.1**: they have the same copper as main v1.1 and control v1.0, both approved on 30 December 2026 by a second AI agent, which had not designed them. **No engineer has checked them.**

**What changed from the reviewed versions:** only texts and names, translated into English. Silkscreen, titles, net names, part and library names, file names. Copper, solder mask, paste, outline and drill files are identical line by line, comments aside; the CPL files are identical byte for byte; the BOMs have the same parts and quantities. On the main board the silkscreen labels of C11 and R25 moved and C12 now has one. This comparison was made by a script on the exported files; the new versions have not had a second review of their own.

| Main board, 65 × 55 mm | Control board, Ø 79 mm (seen from below) |
|---|---|
| ![](drawings/main_3d.png) | ![](drawings/control_3d.png) |

- **Main:** ESP32-S31, power, two amplifiers, connectors. Its outline, holes, USB-C and antenna are **in the same places as on the CoreBoard**: it takes its place.
- **Control:** four microphones, twelve lights, button. It replaces the microphone modules, the light and the button of the prototype.
- **They are joined** by an ordinary 10-way ribbon cable.
- **Same GPIOs** as the prototype.

## What changes compared with the modules

| What | Modules | SMD | Why |
|---|---|---|---|
| ESP32 module | WROOM-3 on the CoreBoard | **WROOM-1-N16R16V** | Same chip and same memory, but [DigiKey had 2,461](https://nexteverything.io/guides/esp32-s31-vs-esp32-s3-price-availability) on 28 December; the WROOM-3 was at zero |
| Microphones | IM72D128 | **IM73D122** | Same footprint, same pins. Signal 10 dB stronger and 1 dB less noise. It handles 122 dB: about 100 reach it. ["Active and preferred"](https://www.infineon.com/part/IM73D122) |
| Right channel | 300 kΩ | **220 kΩ** | On the bare chip 300 kΩ gives 0.83 V, right on the threshold. With 220 kΩ it is 1.03 V. The module already has another resistor: there it stays 300 |
| Light | 1 | 12 in a ring | With a level shifter to 5 V, as the datasheet asks |
| Microphone supply | shared 3.3 V | dedicated regulator | Removes the noise of Wi-Fi and lights |
| USB input | nothing | limit at 1.6–1.8 A, reverse blocking, protection against discharges | |

**As in the prototype, there is no microphone switch:** mute is done by the firmware (button held for 3 seconds, web page, Home Assistant). To really turn them off, unplug the cable.

## Ordering from JLCPCB

There are **two orders**, one per board. The files are in `production/main/` and `production/control/`.

Files of the current versions. Check them with `sha256sum production/*/gerber.zip`: if a number is different, the files have been rebuilt and must be reviewed before ordering.

```text
5ef2e22ed761ad5fa4fffa2344fd337ff9c9b03031d9fcd24bd8a307e83165a9  main v1.2
084012de20f6435b2b6fcecb24a4992fdc71806703e9d76db2fc8747d3857d6f  control v1.1
```

The files reviewed on 30 December 2026, with Italian texts and the same copper, were:

```text
3031429ff1f2c35409d8c75c864a6a79efc8a3d2e5513087e7307880a993746d  main v1.1
99a4a01c3c5280ea23905cb3c49282db77dc085658e4f4b14b060e97a133a79a  control v1.0
```

### 1. First the ESP32-S31 module

JLCPCB lists it (C55371224) but with **zero pieces**. Two ways:

1. **Global Sourcing (recommended).** *Parts Manager → Order Parts → Global Sourcing Parts*, search for `ESP32-S31-WROOM-1-N16R16V`, take one more than the boards to assemble. JLCPCB buys it from a distributor: [9–15 working days](https://jlcpcb.com/features/global-sourcing-parts). Order the board only when it has arrived.
2. **You buy it and ship it** (*Consigned Parts*). They handle customs and Chinese VAT, but it is not worth it for a few pieces.

### 2. The board

Upload `gerber.zip` and check these fields. The ones not mentioned stay as they are.

| Field | Main | Control |
|---|---|---|
| Layers | **4** | 2 |
| Dimensions | 65 × 55 mm | 79 × 79 mm |
| PCB Qty | 5 | 5 |
| PCB Thickness | 1.6 | 1.6 |
| PCB Color | Green | Green |
| Surface Finish | **ENIG** | **ENIG** |
| Outer / Inner Copper | 1 oz / 0.5 oz | 1 oz |
| Specify Stackup | **JLC04161H-7628** | – |
| Impedance Control | No | – |
| Via Covering | Tented | Tented |
| Min via hole | 0.3 mm | 0.3 mm |
| Mark on PCB | Remove Mark | Remove Mark |

### 3. The assembly

| Field | Value |
|---|---|
| PCB Assembly | on |
| PCBA Type | **Standard** (module, lights and ribbon connector are not allowed in Economic) |
| Assembly Side | **Top Side** for both |
| PCBA Qty | 5, or 2 to try |
| Edge Rails / Fiducials | Added by JLCPCB |
| Confirm Parts Placement | **Yes** |
| BOM File · CPL File | `bom_jlcpcb.csv` · `cpl_jlcpcb.csv` |
| PCBA Remark, main | `The ESP32 module antenna overhangs the LEFT edge by 6 mm and the USB-C overhangs the BOTTOM edge by 1 mm. Please keep the rails clear of both. U1: pin 1 is at the BOTTOM LEFT, antenna outside the LEFT edge. Please confirm U1 orientation and position in writing before assembly.` |
| PCBA Remark, control | `MK1-MK4 are bottom-port MEMS microphones: no board wash, no vacuum or cleaning on the port holes. LED1-LED12 are reverse-mount: the lens goes DOWN into the slot.` |

### 4. The parts preview: look at it before paying

The rotations come from the comparison with the footprints of the JLCPCB catalogue, pad by pad ([the data is not included](#the-jlcpcb-footprints)). **U1, the module, is the exception:** JLCPCB does not publish its footprint, so it is not verified. It may appear rotated, or shifted by about 3.8 mm. The preview remains the last check. Main board with the USB at the bottom, control board with the connector at the top.

| Parts | Where pin 1 (or the mark) must be |
|---|---|
| **Main** | |
| U1 module | antenna on the **left**, pin 1 bottom left |
| U2, U3, U4, U5, U6 | top left |
| D1, LED1 | cathode line on the left |
| C3 | **+ on the left**; the black band on the can on the right |
| J1 · J2 | mouth facing down · notch facing down |
| J4, J5 | mouth on the right, pin 1 at the bottom |
| **Control** | |
| MK1 · MK2 · MK3 · MK4 | sound port towards the edge of the board |
| U1 · U2 | bottom left · top right |
| J1 | notch towards the centre of the board |
| LED1–LED12 | the pin with the **cut corner** (ground) on the small triangle; LED1 top left |

If a part is rotated: *Rotate* in the preview, until the pin 1 dot matches.

### 5. The rails

The main board measures 65 × 55 mm and Standard assembly asks for [at least 70 × 70](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). JLCPCB adds two 5 mm rails, and **the boards arrive with the rails attached**.

- Simplest: ask in the notes to have them removed (`Please remove the edge rails before shipping`). It may cost a little more.
- If you remove them: hold the board close to the cut, bend the rail **downwards**, a little at a time. Do not lever on the antenna or on the USB-C. File the residue flush with the edge.

### 6. The button

It is on the other face of the control board, so **it is not in the JLCPCB file**. Buy one per board: [Omron B3F-4000](https://jlcpcb.com/partdetail/C87494), 12 × 12, **4.3 mm high**. Do not take a taller one: it stays pressed against the cap.
It is inserted from the face marked "BACK" and soldered at 4 points on the other.

## Ordering from PCBWay

They do everything, button included: for the module it is the simplest way. *PCB Instant Quote* with the same values as in the table, then *Assembly Service*:

| Field | Value |
|---|---|
| Turnkey or Kitted | Turnkey |
| Board type | Single pieces |
| Assembly Side(s) | Top for the main board, **Both** for the control board |
| Contains sensitive components | Yes, MEMS microphones |
| BOM · Centroid | `bom_pcbway.csv` · `cpl_pcbway.csv` |
| Notes | the two sentences above, plus `SW1 is through-hole on the bottom side` |

`cpl_pcbway.csv` has the KiCad rotations, `cpl_jlcpcb.csv` the JLCPCB ones: **do not swap them**.

## What it costs

Estimate for 5 pairs of boards from JLCPCB, US dollars, 30 December 2026. `python3 costs.py` computes it again.

| Item | Main | Control |
|---|---|---|
| 5 bare boards, ENIG | $25 | $19 |
| Setup and stencil, Standard assembly | $34 | $34 |
| Loading, $1.53 per part type | $44 | $15 |
| Solder joints | $2 | $1 |
| Components | $66 | $59 |
| **Total** | **$172** | **$128** |

**$300 in all, about €281: €56 for each H-Buddy.** Assembling only 2 of them: $223.

Exchange rate of 29 December: $1 = €0.938. Not in the estimate: shipping, VAT, customs, rails, a possible X-ray inspection and the Global Sourcing surcharge. **The quote on the site is what counts.**

Sources: [JLCPCB assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price); part prices read on jlcpcb.com; bare boards from [a quote for 72 × 56 mm](https://github.com/johnf/esphome-beehive/issues/62); module at $8.43 from DigiKey.
PCBWay advertises [$29 of assembly](https://www.pcbway.com/blog/PCB_Assembly/How_to_Get_29_PCB_Assembly_and_Meet_the_Requirements_e334dbde.html) per order, parts and boards not included, with monthly limits.

**To buy separately, for each H-Buddy**

| Part | Note |
|---|---|
| 2×5 ribbon cable, pitch 2.54, female-female, 15–20 cm | The common one of AVR programmers. Without a plastic strain relief on top; mated plug at most 14.5 mm high above the board |
| 2 JST-PH 2-pin leads, pitch 2.0 | For the speakers. **Look at the numbers, not the colours** |
| 2 Dayton DMA45-8 speakers, USB-C power supply 5 V 3 A | The same as in the prototype |

## Connections

| Connector | Pins |
|---|---|
| J4 left speaker, J5 right speaker | 1 = +, 2 = − (from the listener's side, in front). Neither goes to ground |
| J2, ribbon cable | Goes in one way only |
| J6, service | GND, TX, RX, EN, BOOT, 3V3. At 3.3 V: **never 5 V** |

- **Do not connect the 3V3 of an adapter to J6** with the USB plugged in. Without USB, the current from there also climbs back onto the 5 V: for the log GND, TX and RX are enough.
- **Keep the ribbon cable away from the antenna**, on the opposite side of the board.

## First test, bare board

No ribbon cable and no speakers. You need a multimeter and, better, a bench power supply. At the first value outside the table, stop.

**A. Without power.** Multimeter in ohms, black probe on `GND`.

| Point | Right | Wrong |
|---|---|---|
| `USB` | over 1 kΩ | below 100 Ω |
| `5V` | rises and passes 1 kΩ (the capacitor is charging) | stuck below 100 Ω |
| `3V3` | over 500 Ω | below 50 Ω |
| J4 and J5, each pin | not shorted | below 10 Ω |

The thresholds are cautious estimates, not measurements: write down the values of the first good board and use them for the others.

**B. With limited current.** 5.0 V, limit **0.2 A**, + on `USB` and − on `GND`.

| Point | Expected |
|---|---|
| Current | below 0.15 A; if it goes to 0.2 A and the voltage drops, switch off |
| `5V` | 4.9–5.0 V |
| `3V3` | **3.23–3.43 V**. Above 3.6 V switch off at once: it ruins the module |
| LED1 | on, dim |
| R23 · R24, on the side towards the amplifier | about 3.0 V · **0.97–1.09 V** |

**C. The rest, one part at a time.** Limit at 1 A.

1. Cable from the computer: `/dev/ttyACM0` must appear.
2. Control board: `3V3` of the control board between 3.2 and 3.4 V. Only then flash the firmware.
3. **Microphones.** Power off, ribbon cable plugged in: between `A` on the main board and `A` on the control board the multimeter shows about 47 Ω. The same between `B` and `B`.
4. Speakers last, at low volume.
5. One hour at medium volume: U4, L1 and the module must stay touchable.

## Flashing the firmware

From the USB-C alone, without adapters: the chip has its own internal programmer.

```bash
cd ../firmware
./hb flash s31_smd          # normal firmware
./hb flash s31_smd bench    # with the test commands from the terminal
```

If the port does not appear or the board is blank: hold `BOOT`, press and release `RESET`, release `BOOT`.

`s31_smd` is the version for these boards: same pins, 12 lights at 30% at most, microphones at −26 dBFS. GPIO45 always stays an input, because it is joined to GPIO48. **For now it is only compiled, never tested.** The test commands are in [firmware/README.md](../firmware/README.md).


## Case

`mechanical/*.step` are the boards with their components, `mechanical/*.json` the dimensions. The case is described in [design.md](../case/design.md).

**Check on the computer of 30 December 2026** ([board_fit.md](../case/board_fit.md)): as far as the case is concerned **the boards can be ordered as they are**, nothing requires touching the copper. Nothing has been built or tested.

Whoever orders and assembles must know:

- **Ribbon cable:** without a plastic strain relief on top, and the mated plug must not rise **more than 14.5 mm above the board**. At 16 mm it hits the speaker chambers.
- **Burrs of the rails:** file them flush, above all on the USB-C edge. They touch the lips and tabs of the bottom.
- **Main board:** it is held by the plastic pegs, lips and tabs of the bottom. **No metal screws**, least of all near the antenna.
- **Control board:** it is screwed to the disc with 4 thread-forming screws 2 × 6. The four holes are symmetrical: the text "BACK" goes on the USB-C side, "FRONT" towards the listener.
- **Microphones:** in front of each one, on the smooth face, a foam ring Ø 6.4 with a Ø 2.5 hole. There the board is flat within a Ø 9 circle. **Never compressed air or suction** on the ports.

## Risks

| Risk | What to do |
|---|---|
| **The module datasheet is provisional** (v0.5, "pre-release"): pins, footprint and currents may change | Download it again before paying. `checks.py` compares footprint and pins with v0.5 |
| **GPIO48 is under the module**, where the solder joint cannot be seen | The same wire also reaches GPIO45, on the edge: if it does not work, a number is changed in the firmware |
| **Microphone level:** Infineon guarantees 2.3 V, the ESP32 asks for 2.5. Usually the output gets almost to 3.3. This applies to the prototype too | Measure with an oscilloscope on `A`, `B` and `CLK` on the first board |
| **Four PDM microphones** on the S31: never tested | Try the [bench prototype](../prototype/README.md) first: it uses the same pins |
| **Hot plugging:** a spike may get close to the 7 V that U3 withstands | Measure it with the oscilloscope on the first board |
| **Mute is only in software:** no contact disconnects the microphones | If you need certainty, unplug the cable |
| First revision, no radio test | Assemble **2** of them, test them, then the others |
| It is not a certified product (CE, radio) | Personal use only |

## Alternatives, without touching the board

Footprint and pins compared on the JLCPCB catalogue. Stock of 30 December 2026.

| Part | Fitted | If missing |
|---|---|---|
| Module | N16R16V | WROOM-1 **N16R32V** or **N32R16V**. **Never** WROOM-3, WROOM-1U or ESP32-S3 |
| Microphones | IM73D122 (7,375) | IM72D128, C5119248 (6,035). All four the same, and −36 in the firmware |
| Amplifiers | MAX98357AETE+T (28,397) | No equal. **Not** version B |
| Current limiter | TPS2553DBVR (21,591) | TPS2553DBVR-1, C111738: after a short the plug must be pulled out |
| Converter | TLV62569DBVR (501,359) | SY8089AAAC, C78988 |
| USB protection | USBLC6-2SC6 ST (33,270) | C2827654 or C2687116 |
| Microphone regulator | ME6211C33M5G-N (114,261) | TP6211C33M5G, C3021094 |
| Lights | SK6812MINI-E (189,486) | SK6812MINI-EA, C5378731: **different pin numbers, must be rotated by 180°** |
| Level shifter | SN74LV1T34DBVR (97,682) | C47117565 |
| JST connectors | S2B-PH-SM4-TB | CJT C225233 |
| Ribbon connector | BH254VS-10P (17,799) | C54803513 |
| Button | B3F-4000 (13,280) | GT-TC152B-H043-L1, C2834994 |

With an alternative the rotation in the CPL may change: look at the preview again.

## Stackup and USB

Main board, JLC04161H-7628, 1.6 mm:

| Layer | Thickness | What it is for |
|---|---|---|
| F.Cu | 35 µm | components and signals |
| 7628, εr 4.4 | 0.2104 mm | |
| In1 | 15.2 µm | **solid ground, no tracks** |
| core | 1.065 mm | |
| In2 | 15.2 µm | 5 V and 3.3 V, no tracks |
| 7628, εr 4.4 | 0.2104 mm | |
| B.Cu | 35 µm | signals and ground |

The USB pair is made of two 0.50 mm tracks on the top layer, without vias: **88 Ω** computed, against 90 ± 10%. It is 12 Mbit/s USB over about 2 cm: there is no need to pay for impedance control.
The control board has 2 layers: signals below, ground above.

## Files

| Where | What |
|---|---|
| `main/`, `control/` | KiCad 10 projects |
| `production/` | Gerbers and drill files, BOM and CPL for the two manufacturers |
| `drawings/` | Schematics as PDF, 3D views, rendered Gerbers, `*_assembly.pdf` with the reference of every part (four among capacitors and ferrites do not have it on the board: there was no room) |
| `mechanical/` | STEP and dimensions |
| `checks/result.txt` | Result of the checks; in `checks/sources/` the data taken from the datasheets |
| `library/`, `models.py` | Symbols, footprints and 3D models that the KiCad library does not have; `models.py` rebuilds the models with SolidCraft |
| `generate.py` | Rebuilds everything. It stops if ERC, DRC or a check does not pass |

**Before the order do not rebuild anything:** `generate.py` rewrites the Gerbers listed above, and their hash no longer matches.

```bash
python3 generate.py             # everything, with the saved tracks
python3 generate.py --route     # redoes the tracks too: FREEROUTING_JAR=/path/to/freerouting-2.6.0.jar
python3 generate.py --export    # Gerbers and drawings from the boards as they are: the copper does not change
python3 checks.py               # only the checks
```

The rendered Gerbers are redone only with `GERBONARA=` followed by a Python that has the gerbonara library.

**3D models.** Those of microphones, amplifiers, buttons, USB-C socket and speaker connectors are simple solids made by us: size, origin and orientation are right, the details are not, and they are not drawings of the manufacturers. The others come from the KiCad library (CC BY-SA 4.0, with an exception for the projects that use them). For the module it is the one of the ESP32-S3-WROOM-1, which has the same dimensions.

## The JLCPCB footprints

One check compares the JLCPCB rotation file with the footprints of their catalogue, the EasyEDA one. That data **cannot be redistributed**, so it is not here. Without it:

- `checks.py` marks the check "skipped: JLCPCB data cannot be redistributed", one line per board;
- `generate.py` does not rewrite `cpl_jlcpcb.csv`: the approved one stays, made with that data. If you change the parts or the positions, that file is no longer valid.

Whoever has their own copy puts it in `checks/sources/jlcpcb_footprints.json`, without publishing it:

```json
{"parts": {"C0000": {"pads": [["1", -1.0, 0.0, 0.8, 0.9], ["2", 1.0, 0.0, 0.8, 0.9]]}}}
```

`C0000` is the LCSC code of the part. Each pad is `[number, x, y downwards, width, height]`, in mm. One code is needed for each line of `bom_jlcpcb.csv`; module, resistors and capacitors may be missing.
