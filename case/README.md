# The case: index

The case is described in [design.md](design.md): **it is the source of truth.** Nothing has been built.

## Four weak points, to be decided before printing the bottom and the base

They were found by the checks done here, with the [real boards](board_fit.md) and with the slicer. The 3D model in here **has not been modified**.

- **Lips of the bottom:** with rigid parts the main board does not go in. They must be moved 0.3 mm further back, and the two rear pegs lowered by 1.2 mm.
- **USB-C window:** it is too narrow for many plugs. It should be widened to about 14.6 × 9.0 mm, with 1.5 corners. Otherwise you need a plug with an overmould
  up to 12.4 × 7.0 mm and 2.5 corners.
- **Teeth of the base:** those that hold the bottom stick out 6.9 mm into mid-air at 2.7 mm from the bed (9.1 the one of the tongue), and the design provides no supports.
  `test_base`, on plate 1, tells whether they come out well. If not, enable supports on the base: 61 g and 2 h 16 instead of 53 g and 1 h 43.
- **The top disc cannot be removed** after snapping in, if the chambers are fitted: the six tabs cannot be reached. Test all the electronics first.

## Open doubts of the design

Heat inside the case, tightness of the glued chambers, margins that drop with a poor print, threads in plastic, the ceiling of the USB-C
recess, foam, speaker and plug still to be measured. The numbers are in [design.md](design.md#open-doubts).

## What there is

**Originals.** They come from the 3D design made with the Claude assistant: **they are not edited by hand.**

| Where | What |
|---|---|
| [design.md](design.md) | The design: parts, printing, joints, estimates |
| [step/](step/) | One file per part and the [assembly](step/assembly.step) |
| [print/stl/](print/stl/) · [print/test-pieces/](print/test-pieces/) | The parts and the test pieces, to be sliced |
| [print/bambu/](print/bambu/) | Five plates for Bambu printers |
| [origin/scripts/](origin/scripts/) | The original generator, **kept for reference. It does not run here:** it needs the tools of the environment where it was written |

The STEP files and the Bambu plates are kept byte for byte as delivered: **the part names stored inside them are still in Italian**
(for example `Cupola` dome, `Anello alto` upper ring, `Fondo` bottom, `Cassa` speaker). The scripts in `tools/` translate them when they read the STEP.

**Derived.** They can be remade; they are not corrected by hand.

| Where | What | Remade with |
|---|---|---|
| [solidcraft/h-buddy_assembly.sc](solidcraft/h-buddy_assembly.sc) | Assembly with the two real boards | `assembly.py` |
| [print/h-buddy_plates.3mf](print/h-buddy_plates.3mf) and [preview](print/plates_preview.png) | All the plates for ElegooSlicer | `plates.py` |
| [print/plate_times.json](print/plate_times.json) | Times, grams and warnings of each plate | `slice.py` |
| [bom.json](bom.json) | Parts, screws, foams and fabric, with weights and times | `bom.py` |
| [fabric/](fabric/) | 1:1 patterns of fabric and gaskets, [PDF to print](fabric/pattern_A4.pdf) | `pattern.py` |
| [images/](images/) | Drawings of the case and of the assembly | `images.py` |
| [board_fit.md](board_fit.md) | Check of the boards in the case | main figures with `board_fit.py` |

## How it is remade

The scripts are in [tools/](tools/); at the top of each one it says how to use it and what it needs (`solidcraft-cli`, Blender, ElegooSlicer).

```bash
cd tools
python3 assembly.py          # SolidCraft assembly, then checks it (--check for the check only)
python3 plates.py            # plates and preview
python3 slice.py             # times and grams
python3 pattern.py           # fabric and gaskets
python3 bom.py               # list of parts, after slice.py and pattern.py
python3 images.py            # all the pictures
python3 check_assembly.py    # tries the assembly step by step
```

`board_fit.py` wants a Python environment of its own: the commands are at the top of the file.
