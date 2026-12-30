# H-Buddy: a single design, 3D printable and mouldable

*This is the English translation of the original design.*

Saved version of the 3D design: `1798622161-2c6d`. Same parts, same joints, same screws and the same two SMD boards: only the way of making them changes.
**None of this has been built.** Dimensions, collisions and drafts come from the model; forces and heat are estimates. Before ordering a mould, or using it for a long time, a check by a qualified person is needed.

## Open doubts

1. **Heat.** Estimate, with a possible error of 30%: about 52 °C inside in normal use in a room at 30 °C, about 63 °C with light and volume at maximum without pauses. At 63 °C PETG softens. A limit in the firmware is needed (light at 50%); for intensive use print in ASA. At 55 °C the pull-off margin of the bottom drops to 1.6 (PETG) and 1.7 (ASA), below the 2 required cold.
2. **Tightness of the printed chambers.** The shells are glued: tightness depends on glue and print. Test `test_joint_*` in water before the real chambers, then each chamber.
3. **Poor print.** With badly bonded layers some margins fall below 1 (table further on). Test `test_base`, `test_bottom` and `test_upper_ring`.
4. **Threads in printed plastic.** Not calculated. Thread-forming screws in PETG or ASA stand few reopenings.
5. **Ceiling of the USB-C recess.** It prints as a bridge of about 37 mm without supports. If it sags, paint supports in the recess only: they come out from behind.
6. Force and durability of the closed-cell foam; true dimensions of the speaker and of the plug.
7. Mould: the six stretches of bead of the top disc require lifters, or a forced pull of about 1.5%. Tongue and groove of the chambers: to be reviewed by whoever welds them.
8. Boards: footprints to be confirmed before ordering (`board_fit.md`).

## Parts

| Part | n | Printing: face on the bed | Supports | Infill | Time* | Moulding, material |
|---|---|---|---|---|---|---|
| dome | 1 | upside down, on the mouth; brim of 4 mm | no | 20% | 8.3 h | PC-ABS |
| upper_ring | 1 | tabs up | no | 100% | 2.5 h | PC-ABS |
| lower_ring | 1 | flat face down | no | 100% | 2.8 h | PC-ABS |
| top_disc | 1 | visible face on the bed | no | 20% | 2.7 h | white PC-ABS |
| light_ring | 1 | visible face on the bed; natural PETG | no | 100% | 0.2 h | opal PC |
| button | 1 | visible face on the bed | no | 20% | 0.2 h | ABS |
| mic_cap | 4 | visible face on the bed; brim of 4 mm | no | 20% | 0.2 h | ABS |
| duct | 2 identical | speaker flange on the bed | yes: outside only, from the bed, 6 mm high | 100% | 0.5 h | ABS |
| chamber, front shell | L and R | speaker face on the bed | yes: outside only, from the bed, under the wing, 19 mm high | 100% | 2.1 h | ABS |
| chamber, rear shell | L and R | rear wall on the bed | no | 100% | 3.4 h | ABS |
| base | 1 | as it stands on the table | no | 100% | 4.3 h | PC-ABS |
| bottom | 1 | as it stands on the table | no | 100% | 6.7 h | PC-ABS |

*Each part, PrusaSlicer 2.7.2 at stock speeds. A Bambu usually takes less.

**Common settings:** 0.4 nozzle, 0.2 layers, 4 walls, 5 layers top and bottom, variable-width walls (Arachne). The widest part is 168 mm. Filament: about 450 g, plus supports.

| | PETG | ASA |
|---|---|---|
| nozzle / bed | 235-245 / 75-80 °C | 245-260 / 95-105 °C |
| fan | 30-50%, 60% on bridges | 0-20% |
| printer | any | **enclosed**, ventilated room |
| softens around | 70-75 °C | 95-100 °C |
| joint glue | epoxy, after 120 grit sandpaper | epoxy, or ASA dissolved in acetone (flammable) |
| when | first copy, normal use | intensive use, warm room, sun |

ASA shrinks by about 0.5%: compensate it in the slicer. Typical values: the filament label comes first.

## Joints

| Joint | How | Printing and moulding |
|---|---|---|
| fabric: upper and lower ring on the dome | 16 thread-forming screws 2.2 × 10, 2 spring hooks under the grilles | same |
| top disc - upper ring | 6 leaf tabs, bead on the top disc | same (**changed**) |
| control board - top disc | 4 thread-forming screws 2 × 6 | same |
| chamber shells | V tongue in a groove | printing: **glue**; moulding: **ultrasonic welding** |
| chambers - rings | 4 thread-forming screws 2.2 × 10, 2 of 2.2 × 8 at the top | same |
| speakers - chambers | 8 thread-forming screws 3 × 10, blind holes | same |
| base - lower ring | 5 snap arms | same |
| bottom - base | 6-hook bayonet, 6.3 degrees, snap tongue | same |
| main board - bottom | 4 pegs, 2 lips, 2 tabs | same |

34 thread-forming screws in all; no inserts, no nuts.

## What changed in the parts so that they can also be printed

No separate variant: every change applies to both ways.

| Part | Change | Why |
|---|---|---|
| upper ring | the six vertical 7 mm fingers became tabs 13 mm long along the edge, root filleted 0.8 mm | vertically the layers came apart (margin 0.9). The 0.5 fillet asked for earlier is included |
| upper ring | flat tooth underneath for 0.4 mm only, then at 45 degrees; boss under the key | no overhangs in mid-air |
| top disc | bead protruding 0.15 mm more | 0.5 mm grip instead of 0.35: it holds the print tolerances |
| bottom | hooks with a longer root, taller reinforcement ring and an outer one, feet seats flared and reinforced, board tabs of 2.2, wider chamber rests | pull-off margin from 0.84 to 2.6 in PETG |
| base | rib behind the arms 3 mm lower | longer arms, less stress |
| chamber shells | step underneath at 45 degrees | no supports in the rear shell |
| chamber shells | 0.6 mm groove and V tongue of 0.36 | centers the shells and holds the glue; also suited to welding |
| light ring | chamfered shoulder | no overhang |

External appearance, fabric, grilles, microphones and boards do not change.

## Snaps and hooks: estimates

Finite element calculation by the program, one part at a time. For the snaps the load is the one that gives the needed travel. Required: 1.2 for the snaps, 2 for pull-off. **The true strength of a print can be from half to more than double.** In brackets the estimate with badly bonded layers.

| Test | load and travel (PETG) | printed PETG | printed ASA | moulded PC-ABS |
|---|---|---|---|---|
| pull-off on the bottom, 6 hooks | 80 N in all | 2.6 (0.90) | 2.3 (0.71) | 3.8 |
| top disc tab | 1.35 N, 0.5 mm | 4.3 | 3.7 | 2.8* |
| base arm | 1.8 N, 1.3 mm | 2.0 (0.66) | 1.7 (0.54) | 3.6* |
| bottom tongue | 2.5 N, 1.3 mm | 2.9 | 2.5 (0.87) | 3.0* |
| board tab | 1.2 N, 0.7 mm | 2.5 (0.83) | 2.2 (0.69) | 4.7 |
| fabric hook | 1.36 N, 1.1 mm | 3.9 | 3.4 | 3.1 |

\* uncertain at a sharp inner corner: in the mould, fillet to 0.3-0.5 mm.

- The bottom tongue and board tab in ASA, and the moulded values of everything except pull-off, come from one pass before the last touch to the chamber rests, which does not affect those areas.
- Bottom held only at the center instead of by the feet: between 1.2 and 1.9 depending on where I put the constraint, with the weak point always on its edge. I consider it **uncertain, not passed**.
- Not tested: drop, repeated use, threads, gluing.

## Sound

| | Now | Before | Required |
|---|---|---|---|
| net volume per chamber | 140.9 cm³ | 141.3 | 150, minimum 120 |
| front flange - grille | 16.3 mm | same | about 17 |
| duct, inlet | 41 × 41.2 mm | same | at least 41 × 41 |
| grille holes, all inside the duct | 50 conical, 4.6 / 4.55 | same | |
| space in front of the surround / beside the cone | 5.2 / 4.35 mm | same | 5 |
| duct gaskets | 3 mm squeezed to 1.7 | same | |

Volume -0.3%: the estimates of the sound report remain valid. Condition: **tight chambers and ducts.** For this reason, when printing, shells and ducts go at 100% infill, with the grille holes cleaned of strings.

## Mould

Walls 2.4-2.5, ribs 1.3-1.9, minimum 0.8. Draft 0.5-1 degree; the chamfered edge of the front shell has 0.5.

| Part | undercut now, mm² | before | what remains |
|---|---|---|---|
| upper ring | 34 | 60 | edges, less than 0.05 mm |
| bottom | 60 | 58 | edges, inaccuracy of the calculation |
| base | 85 | 87 | under the teeth, forced pull |
| top disc | 381 | 359 | six stretches of bead: lifters or forced pull |
| lower ring | 1973 | 1973 | little fabric teeth, forced pull (intended) |
| front / rear chamber | 0.3 / 0 | 0 / 0 | - |
| dome, duct, light ring, button, mic cap | 5, 3, 9, 10, 0 | same | inaccuracy of the calculation |

The upper ring is simpler than before: no windows under the fingers, the tooth is formed from below. No filling or shrinkage simulation.

## Checks done

- Overlaps: none, apart from threads, fabric and intended preloads (87 bodies).
- Assembly simulated in order: only the snaps touch. The top disc goes in one way only.
- Walls: all about 0.8 mm or more, including the grille dividers.
- STLs all closed and sliced. A single kind of warning, "long bridges", on the base (USB-C recess) and the upper ring (under the crown, hidden).
- Try it: two scenes, without errors; sound and light are only illustrated.
- The program cannot judge press-fit or snap steps.

## Files

- `print/stl/`: ready on the bed, left and right separate. `_x4` and `_x2`: one part per file, to be repeated. An STL does not contain the settings: use the table.
- `print/bambu/h-buddy_bambu_petg-plate-1..5.3mf`: the same parts on five 256 mm plates, with walls, infill and supports.
- `print/test-pieces/`: test pieces, cut from the real ones.
  - snaps: `test_upper_ring` with `test_disc`; `test_base` inside `test_lower_ring`; `test_bottom` inside `test_base`;
  - fabric: `test_dome` with `test_lower_ring`, two 2.2 × 10 screws;
  - microphone: `test_mic` with `mic_cap_x1`;
  - tightness: `test_joint_tongue` and `test_joint_groove` glued; `test_seal_a` and `test_seal_b` with the 3 mm foam and four 3 × 10 screws. Blow through the 4 mm hole.
- `step/`: one file per part and the assembly.
- `origin/scripts/`: generator and checks.
