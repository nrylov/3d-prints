# Filament rack

Modular spool rack, three printed parts, no screws or glue.

| Part | Qty | Notes |
|---|---|---|
| Upright | (cols+1) x rows | ladder frame; pegs on top / sockets underneath stack levels; rail pockets on both faces |
| Rail | 2 x cols x rows | tenons seat in neighbouring uprights; two rails form a V-cradle per spool |
| Foot | 2 x (cols+1) | ground level only; plugs into the bottom socket of the legs |

Grow a row up by stacking uprights on the pegs and adding rails; grow a column by adding an upright and rails.

```bash
cd filament-rack
../.venv/bin/python filament_rack.py   # -> out/*.stl, out/*.step
../.venv/bin/python render.py 2 2      # -> out/preview_*.png + collision check
```

Edit `Params` in `filament_rack.py` (spool OD/width, clearance) to fit your spools.
The upright is 190 x 206 mm: print flat, rotated ~45 degrees on the MK3S+ bed if it is tight.
