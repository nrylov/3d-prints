"""Render previews of the assembled rack (with dummy spools) and run a collision check.
Usage: python render.py [cols] [rows]  -> out/preview_*.png"""
import sys, tempfile, itertools
from pathlib import Path
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from build123d import export_stl
from filament_rack import Params, assemble, upright, rail, foot

p = Params()
cols = int(sys.argv[1]) if len(sys.argv) > 1 else 2
rows = int(sys.argv[2]) if len(sys.argv) > 2 else 2
out = Path(__file__).parent / "out"; out.mkdir(exist_ok=True)

def mesh(part):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        export_stl(part, f.name); return trimesh.load(f.name)

# (name, colour, mesh)
items = []
for part in assemble(cols, rows, p):
    bb = part.bounding_box(); sz = (bb.size.X, bb.size.Y, bb.size.Z)
    kind = "foot" if sz[2] < 20 + 1 and sz[1] > 80 else ("rail" if sz[1] > 70 and sz[2] < 30 else "upright")
    items.append((kind, mesh(part)))
cols_ = {"upright": "#e8884a", "rail": "#4a90e8", "foot": "#8a8a8a"}
spools = []
R = p.spool_od / 2
for c in range(cols):
    for l in range(rows):
        cyl = trimesh.creation.cylinder(radius=R, height=p.spool_w, sections=64)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1,0,0]))
        zc = l*p.pitch + p.rail_z + p.rail_bh/2 + (R**2 - p.contact_x**2) ** .5
        cyl.apply_translation([0, (c+.5)*p.cell_pitch, zc]); spools.append(cyl)

# collision check: parts of the rack must not overlap each other, spools must not hit parts
def vol_overlap(a, b):
    if not a.bounds[0].__lt__(b.bounds[1]).all() or not b.bounds[0].__lt__(a.bounds[1]).all(): return 0
    try: return trimesh.boolean.intersection([a, b], engine="manifold").volume
    except Exception as e: return -1
bad = []
for (ka, a), (kb, b) in itertools.combinations(items, 2):
    v = vol_overlap(a, b)
    if v > 1: bad.append((ka, kb, round(v,1)))
for s in spools:
    for k, m in items:
        v = vol_overlap(s, m)
        if v > 1: bad.append(("spool", k, round(v,1)))
print("overlaps (mm^3):", bad or "none")

import pyvista as pv
pv.OFF_SCREEN = True
def pvm(m): 
    return pv.PolyData(m.vertices, np.c_[np.full(len(m.faces),3), m.faces].ravel())
def scene(views, fname, meshes, size=(1000,1000), spool_op=0.35):
    pl = pv.Plotter(off_screen=True, window_size=size); pl.set_background("white")
    for k, m in meshes:
        col = {"upright":"#e8884a","rail":"#2f6fd0","foot":"#777777","spool":"#35a85a"}[k]
        pl.add_mesh(pvm(m), color=col, smooth_shading=False, opacity=spool_op if k=="spool" else 1, specular=.2)
    allb = np.array([m.bounds for _, m in meshes]); c = (allb[:,0].min(0)+allb[:,1].max(0))/2; r = np.ptp(np.r_[allb[:,0],allb[:,1]],0).max()
    pos, up = views
    pl.camera_position = [tuple(c + np.array(pos)*r*1.6), tuple(c), up]
    pl.enable_anti_aliasing(); pl.screenshot(fname); pl.close()
V = {"iso": ((.9,-1,.6),(0,0,1)), "front": ((0,-1,0),(0,0,1)), "side": ((1,0,0),(0,0,1)), "top": ((0,0,1),(0,1,0))}
rack = items + [("spool", s) for s in spools]
for n, v in V.items(): scene(v, str(out/f"preview_{n}.png"), rack)
scene(V["iso"], str(out/"preview_rack_no_spools.png"), items)
# close-up of one joint: only one level, uprights + rails
for nm, part in (("upright", upright(p)), ("rail", rail(p)), ("foot", foot(p))):
    scene(((.9,-1,.7),(0,0,1)), str(out/f"preview_part_{nm}.png"), [(nm, mesh(part))], size=(700,700))
