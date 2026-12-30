# Do the two boards fit in the case?

**Yes: as far as the case is concerned, the boards can be ordered as they are.** Before printing the bottom and the base, two points **of the case** should be corrected (rows 2 and 5).
Check of 30 December 2026, on the computer only: nothing has been built or tested.

**How.** The true STEP files of `pcb/mechanical/` placed in the position of `step/assembly.step`. Collisions and distances measured on the solids, triangulated at 0.01-0.02 mm. Movements redone in steps of 0.25-1 mm and 0.2-0.5 degrees. Outlines, holes and tracks read from the KiCad files. The main figures are redone with `tools/board_fit.py`. Microphones, amplifiers, small buttons, USB-C socket and speaker connectors are simple solids of our own, with the same envelope as the parts (`pcb/models.py`).

## Result

| # | Point | Measure | Result |
|---|---|---|---|
| 1 | Boards at rest in place | no collision. Main: 2.5 mm from the base, 6.0 from the chambers. Control: 0.15 from the light ring, 0.8 from the high chamber screws, 1.1 from the chambers | OK |
| 2 | **Main board in the bottom: pegs, lips, tabs** | with rigid parts **it does not go in**: the two rear pegs block it under the lips | OK with a note, **correct the bottom** |
| 3 | Bottom going up and turning by 6.3 degrees | only the snap tongue touches, as intended. Minimum 0.21 mm between the corner of the board (USB, antenna side) and the base | OK |
| 4 | Top disc going down with the control board | only the snaps of the top disc touch. Board and ribbon-cable plug: at least 0.8 mm | OK |
| 5 | **USB-C plug** | window 13.8 × 8.2 mm with rounded corners of about 4 mm. A 13.6 × 8.0 overmould goes through **only if its short sides are semicircles**, with 0.06-0.09 mm of gap | OK with a note, **widen the base** |
| 6 | Antenna, 15 mm from metal required | screws 20.4 · ribbon cable 24.9 · USB plug 27.7 · speakers 55.6. The pegs are plastic | OK |
| 7 | Microphones | hole, foam and mic cap on axis within 0.01 mm. 2 mm foam squeezed to 1.4. The mic cap rests up to 4.49 mm from the center, the nearest track is at 4.62 | OK |
| 8 | LEDs | the 12 windows coincide. LED 0.9 mm under the ring, which covers 2.4 of the 3.4 mm of the window | OK |
| 9 | Button | gap at rest 0.1 mm; travel to the end stop 0.95; the button cap can rise by 0.69 | OK |
| 10 | Speaker connectors J4, J5 | 13.7 mm free in front of J4 and more at J5; 10 mm above | OK |
| 11 | Ribbon cable | see below: plug without a strain relief on top, at most 14.5 mm high from the board | OK with a note |
| 12 | Edge burrs up to 0.3 mm | they touch lips, tabs and, at the back, also the base | OK with a note: **file them** |

## The two corrections, both on the case side

**Bottom (row 2).** The instructions say: back edge under the lips, holes on the pegs, then press at the front. But the lips cover 1 mm of board and the pegs are 3.5 mm further forward, 2 mm high. Every position was tried in section:

| Bottom | 1.6 mm board |
|---|---|
| as it is, without bending anything | does not go in at any angle |
| as it is, lips yielding by 0.2-0.3 mm | goes in only tilted by 45-50 degrees |
| as it is, pushed straight down | the lips must yield by 0.8 mm |
| **lips 0.3 mm further back and the two rear pegs 1.2 mm lower (top at 10.7)** | **goes in at about 15 degrees without bending anything**; with a 1.76 board at about 25 |

- The force calculation in `design.md` concerns the tabs, not the lips. By hand: 0.8 mm means about 1.7% elongation at the root, across the print layers. Risk of breaking. With 0.2-0.3 mm it is 0.4-0.7%.
- After the correction the pegs still go in for half the thickness, and at the back the board has 0.35 mm of vertical play.
- Actual thickness 1.6 ± 10%. Today 0.03-0.05 mm remain above: a 1.76 board forces the lips by 0.1 mm, a 1.44 one rattles by 0.2.

**Base (row 5).** The overmould has to go into the wall: the mouth of the socket is 3.65 mm behind the outer face. If it stops outside, the plug does not seat fully. Take the window to about **14.6 × 9.0 mm with 1.5 corners**: it removes 0.06 cm³ and stays 2.3 mm from the board. If the base stays as it is, choose a plug with an overmould up to 12.4 × 7.0 and 2.5 corners (0.24 mm of gap).

## Simplified boards of the assembly against the real ones

The assembly **is already at the v1.1 layout** (main board v1.2 has the same copper): same components, no side connector. Outlines, 2.7 and 2.2 holes, antenna, microphone holes and windows coincide within 0.1 mm. The socket protrudes 0.95 mm instead of 1.05. Differences over 0.1 mm:

| What | Difference | Does it matter? |
|---|---|---|
| J2 and J1 of the control board, ribbon connector | pins 1.27 mm wider per side; body 9.64 high instead of 10.5 | no |
| J4, J5 | pins 0.95 mm longer, towards the center | no |
| USB-C socket | pins in the board (0.85 below the face) and 0.6 mm towards the inside; the two pairs of 1.2 and 1.7 slots are swapped | no |
| J6 | 9.3 mm instead of 8.6 | no |
| C3, D1, U2, U3, U4 and U1, U2 of the control board | pins 0.45-0.55 mm longer | no |
| LED1, ferrites, U1 of the control board | 0.2-0.3 mm taller | no |
| 12 LEDs | pins up to 1.3 mm outside the bounding box; body inside the window | no |
| Button | pins protruding 1.8 mm below; push button at 4.385 instead of 4.3 | no: see below |

## Details

- **Button.** Omron gives 4.3 ± 0.2 mm and actuation at 0.3 (from 0.2 to 0.5). High case, 4.5: the button cap rises by 0.1 and does not stay pressed. Low case, 4.1: it clicks at the latest at 0.8 out of 0.95. 0.15 mm remain for print errors.
- **Ribbon cable.** Between the two boards there are 68.4 mm and a well between the chambers of about 22 × 29 mm: the fold fits. What counts is the height of the plug when the bottom turns: 13 mm leaves 2.65 mm; 14.5 leaves 1.15; 15 only 0.65; **at 16 mm it hits the chambers**. Buy the cable without a plastic strain relief on top and measure it plugged in.
- **Speaker wires and ribbon cable** never towards the antenna: the wires are not in the model.
- **Burrs.** File flush above all the USB edge: the lips are at 11.9-15.8 and 54.4-57.8 mm from the antenna corner. The tabs are at 31.7-37.5 mm from the USB edge on the antenna side and at 45.8-50 on the other: there the burr only widens the snap. The front edge touches nothing.

## Not verified

- Real lips and tabs: force and breakage are estimates. Try the board on a printed bottom.
- The analysis of row 2 is in section: by twisting the board a few hundredths may be gained.
- True height of the ribbon-cable plug and size of the JST plugs: they depend on the ones bought.
- The module is drawn with the model of the ESP32-S3-WROOM-1, taken as identical; the S31 data sheet is preliminary.

**Conclusion: from the point of view of the case the boards can be ordered as they are. No point requires touching the copper.**
