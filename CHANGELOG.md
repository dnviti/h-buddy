# Changelog

Versions follow [Semantic Versioning](https://semver.org/). Numbers below 1.0 mean: not proven on a real device.
The boards, the firmware and the manual also have a version of their own, listed for each release.

## Unreleased

- The Home Assistant integration is public: [ha-h-buddy](https://github.com/dnviti/ha-h-buddy), a HACS custom repository, **tried only with a simulated board**. It works with any Assist pipeline or with [Household Assistant](https://github.com/dnviti/ha-household-assistant).
- Documents and protocol describe it: pairing through Add speaker, English confirmation labels and phrase, switches only with assistants that support them, no confirmation with Assist.
- Web page of the board: new pairing and permission instructions. Firmware version unchanged.
- Build manual revision 9.

## [0.2.0] - 2026-12-30

Everything is now in English. **Still design only: nothing has been built.**

- Documents, code, comments, messages, web page, drawings and board texts are in English. The Italian README is removed.
- Files and folders are renamed (for example `documenti/` is now `docs/`, `scatola/` is `case/`, `./alto` is `./hb`).
- Firmware 0.5.0 with protocol 2. **Not compatible with the 0.1.0 names:** API paths, message and field names, MQTT topics, saved settings and the Home Assistant link changed. A board with the 0.1.0 firmware (0.4.1, HW-394) needs the new one written over the cable, then a new first setup (and pairing again).
- Boards: main v1.2 and control v1.1. Only the texts changed; the copper is the same as main v1.1 and control v1.0.
- Build manual in English, revision 8.

## [0.1.0] - 2026-12-30

First public version. **Design only: nothing has been built.**

- Case for 3D printing: STEP, STL, print plates, fabric and foam patterns.
- Two boards ready for JLCPCB or PCBWay: main v1.1, controls v1.0.
- Breadboard and perfboard prototype.
- Firmware 0.4.1, web page and tests. The assistant address is now empty by default: a board that relied on the old default needs it typed once.
- Build manual in Italian, revision 7.

Known problems: four weak points in the case ([list](case/README.md)), and no public Home Assistant integration yet.

[0.2.0]: https://github.com/dnviti/h-buddy/releases/tag/v0.2.0
[0.1.0]: https://github.com/dnviti/h-buddy/releases/tag/v0.1.0
