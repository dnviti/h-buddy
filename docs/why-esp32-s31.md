# H-Buddy board and microphones: the decision

Decision of 30 December 2026. **Nothing has been tried yet.**

## Choice

- **Chip:** ESP32-S31. In the prototype it is the ESP32-S31-Function-CoreBoard-1 board, in the final version the module on the [SMD boards](../pcb/README.md).
- **Microphones:** four Infineon digital PDM, all the same.
  - Prototype: **IM72D128** (kits with the microphones already soldered).
  - SMD board: **IM73D122**.

## Why

- **ESP32-S31:** it can remove its own voice and music from the microphones, and sends music to a Bluetooth speaker. It converts the PDM signal of the four microphones by itself.
- **Four microphones:** they help when someone else is also talking. With a competing voice, Espressif measures 44% transcription errors with two
  microphones and 6.6% with four (on the P4 chip, not on the S31). If the chip cannot carry the load, the program can use three or two.
- **IM72D128:** 72 dB signal-to-noise ratio, part-to-part differences within 1 dB, 3.3 V, can be bought already soldered.
- **IM73D122:** same footprint and same pins, a little less noise and a 10 dB stronger signal. It could not be found as a kit.

## Rejected

| What | Why |
|---|---|
| ESP32 (HW-394) | It does not cancel echo. It remains only a test of the program, `hw394` |
| ESP32-S3 | It has no Bluetooth for music (A2DP) |
| Two or three microphones | Two make many more errors with a competing voice; for three there is no published data |
| INMP441 | 61 dB and ±3 dB: below Espressif's requirements (at least 62 dB, ±1 dB) |
| ICS-43434 | Discontinued |
| TDK T5848 and T5838 | 1.8 V only: more components needed |
| Infineon IM69D130 | Only in pairs on a large board |
| Knowles SPK0641 | About 64 dB, below the 65 required |
