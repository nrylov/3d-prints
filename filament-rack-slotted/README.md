# Filament rack (slotted flat-plate design)

No screws, glue, pegs or supports. Every part is an 8 mm thick flat profile that prints lying on the bed.

| Part | Qty for cols x rows | Notes |
|---|---|---|
| Base | cols+1 | short ground plate with two slots |
| Upright | (cols+1) x rows | U-shaped plate, slot at each leg top and each leg bottom |
| Rail | 2 x cols x rows | blade with a neck at each end; the neck is sandwiched between the upright below and the one above |

3 across x 2 high (6 spools): 4 bases, 8 uprights, 12 rails (about 0.9 kg solid PETG).

**Snap latches.** Each leg has a flexible arm that rises past the joint and clicks into a notch on the leg above (base to first upright, and upright to upright), so the whole rack lifts as one piece. Press the pieces together to latch; pry the arm outward with a fingertip to release. Rails are carried by the slot floors. `latch_check.py` verifies the barbs catch a lifted piece.

```bash
cd filament-rack-slotted
../.venv/bin/python filament_rack.py   # -> out/*.stl, out/*.step (print orientation)
../.venv/bin/python render.py 3 2      # -> out/preview_*.png + collision check
../.venv/bin/python vol.py
```

## Printing (Prusa MK3S+, PETG)

- `python make_test_plate.py` builds a one-plate fit test (2 bases, 2 half-height uprights, 2 rails) -> `out/test_plate.stl`.
- `python ../tools/slice_mk3s.py out/test_plate.stl out/test_plate.gcode --layer 0.30 --set top_solid_layers=3 --set bottom_solid_layers=3`
  slices with PrusaSlicer's own MK3S+ presets (Generic PETG, 2 perimeters, 10% gyroid, no supports). Use `--arrange` for single parts.
- Layer height only affects vertical resolution; all joints are in-plane profiles, so 0.30 mm is fine for fit.
- Estimates at those settings: upright 1 h 54 min / 37 g, base 46 min / 15 g, rail 23 min / 7 g -> 3x2 rack about 23 h / 440 g.
