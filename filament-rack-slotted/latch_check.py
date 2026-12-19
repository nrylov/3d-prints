"""Latch sanity check: lifting the upper piece must be blocked by the barbs; seated pieces must not collide."""
import tempfile, trimesh
from build123d import Pos, export_stl
from filament_rack import Params, upright, base
p = Params()
def mesh(part):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        export_stl(part, f.name); return trimesh.load(f.name)
def ov(a, b):
    return trimesh.boolean.intersection([a, b], engine="manifold").volume
u, b = upright(p), base(p)
lower_u = mesh(u); lower_b = mesh(b)
for label, low, zj, up in (("upright on upright", lower_u, p.pitch, u), ("upright on base", lower_b, p.base_h, u)):
    for lift in (0.0, 0.1, 0.5, 1.0, 2.0):
        upper = mesh(Pos(0, 0, zj + lift) * up)
        print(f"{label}: lift {lift:>3} mm -> overlap {ov(low, upper):7.2f} mm3")
