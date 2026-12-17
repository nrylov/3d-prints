# Filament rack

Modular, screw-free spool rack for a Prusa MK3S+ in PETG. Three printed parts:

| Part | Qty for cols x rows | Notes |
|---|---|---|
| Base | cols+1 | short ground piece with a wide plate; the lowest spool sits near the floor |
| Upright | (cols+1) x (rows-1) | open-topped U; pegs on top, sockets underneath |
| Frame | cols x rows | two rails + two end ties; one per spool; clamped between stacked pieces |

3 across x 2 high (6 spools): 4 bases, 4 uprights, 6 frames.

Grow a row up by stacking an upright on the pegs and laying a frame on its legs; add a column with a base + uprights + frames.

```bash
cd filament-rack
../.venv/bin/python filament_rack.py   # -> out/*.stl, out/*.step (print orientation)
../.venv/bin/python render.py 3 2      # -> out/preview_*.png + collision check
../.venv/bin/python vol.py             # volumes / solid weights
```

Edit `Params` in `filament_rack.py` for spool size and clearances. The upright (214 mm long) prints lying flat with its long axis along the bed X (250 mm).
