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
