# How to help

Issues and discussions in English or Italian, both are fine. Code and documents are in English.

- **An opinion, a question, a photo of your attempt:** [Discussions](https://github.com/dnviti/h-buddy/discussions).
- **A mistake or a part that does not fit:** open an [issue](https://github.com/dnviti/h-buddy/issues). Say which file, what you expected and what you measured.
- **A security problem in the firmware:** use [private reporting](https://github.com/dnviti/h-buddy/security/advisories/new), not a public issue.
- **A change:** open an issue first for anything big, then a pull request.

## Before a pull request

- **Say what you tested, and on which real hardware.** "Only on the computer" is a fine answer, if it is written.
- Firmware: `cd firmware && ./hb test` must pass. The first time, run `./hb prepare` (about 6 GB) and `./hb build hw394` before it.
- Case: [`case/design.md`](case/design.md) is the reference. STEP and STL are not edited by hand.
- Boards: do not regenerate the approved Gerbers together with other changes.
- If AI wrote part of it, say which part.
- Add only work you have the right to share. No vendor 3D models or datasheets without a licence that allows it.

Your contribution is published under the licence of the part it changes ([LICENSE.md](LICENSE.md)). Sign your commits with `git commit -s` to confirm the [Developer Certificate of Origin](https://developercertificate.org/).
