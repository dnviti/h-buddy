# H-Buddy: wake word, tests and privacy

Status on 30 December 2026: **nothing has been tried on an S31 board.** The program is described in [firmware/README.md](../firmware/README.md),
the link with Home Assistant and the permissions in [protocol.md](protocol.md).
Only the rest is here. The numbers in square brackets refer to the sources at the end.

**The voice needs a Home Assistant integration** that follows the protocol: [ha-h-buddy](https://github.com/dnviti/ha-h-buddy) (HACS custom repository).
It has been **tried only with a simulated board**, never with a real one.

## 1. Wake word

- The program includes "Okay Nabu" (default) and "Hey Jarvis". They are compared with the tests of section 2.
- **Ready-made Italian words,** not included: "Hey Luna", "Lucia", "sebastiano". The last one states 1.89 false activations per hour at threshold 0.5 [1]: too many.
- **Custom word:** it is trained with thousands of synthetic voices, on the website [2] or with open tools; the authors warn that a good model is
  hard [3]. Better 3–4 syllables that are rarely said at home, not the name of someone who lives there.

## 2. Tests and targets

The targets are ours, not manufacturer data.

| Test | Target |
|---|---|
| 50 sentences at 1, 3 and 5 metres, in silence and with the TV on | 9 out of 10 at 3 metres in silence |
| 24 hours with the TV on | at most one false activation |
| 50 questions in a row | no restart |
| 10 questions, timing transcription, answer and first sound | times to be noted |
| Confirmations: a correct "yes, I confirm" (in the user's language, with an assistant that asks for confirmation); after 2 minutes; without a question; silence; TV on | only the first case passes |

The first two must be repeated in the closed case, with the fabric: volume and sensitivity change.

## 3. Measurements still open

- Processor and memory with four microphones, Wi-Fi, music and Bluetooth together.
- How much echo is left, and whether the delay of the Bluetooth speaker is acceptable.
- The list of things to check on the board is in [voice/README.md](../firmware/components/voice/README.md), "Never tested on an S31 board".

## 4. Privacy and identity

What H-Buddy may do and read is decided in section 7 of [protocol.md](protocol.md). In addition:

- The wake word stays on the board. Only after it does the question go to Home Assistant, and from there to the assistant chosen for that speaker.
  With cloud speech engines **the audio goes to their providers**; with local engines in an Assist pipeline it stays at home.
- With a cloud provider, check its terms: whether it may use the audio to train models, and what it costs.
- **It does not recognise who is speaking:** it works for anyone in the room, guests and television included.

## Sources

1. "sebastiano" model: <https://microwakeword.com/library/7816>
2. Training on the website: <https://microwakeword.com/docs>
3. microWakeWord: <https://github.com/OHF-Voice/micro-wake-word>
