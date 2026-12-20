"""One-plate fit test: 2 bases, 2 half-height uprights, 2 rails (same joints/latches as the real parts)."""
import tempfile, itertools
import numpy as np, trimesh
from build123d import Pos, Rot, export_stl
from filament_rack import Params, upright, rail, base

BED = (250.0, 210.0); MARGIN = 4.0
p = Params(spool_od=74.0)           # pitch 80 -> short upright, identical joints
def mesh(part):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        export_stl(part, f.name); return trimesh.load(f.name)
def flat(part):                      # lay flat, min corner at origin
    bb = part.bounding_box(); return Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * part
def place(part, x, y):
    return Pos(x, y, 0) * flat(part)

U = Rot(X=90) * upright(p); B = Rot(Z=90) * (Rot(X=90) * base(p)); R = Rot(Z=90) * (Rot(Y=90) * rail(p))
ub, bb_, rb = U.bounding_box(), B.bounding_box(), R.bounding_box()
uw, uh = ub.size.X, ub.size.Y; bw, bh = bb_.size.X, bb_.size.Y; rw, rh = rb.size.X, rb.size.Y
print(f"upright {uw:.0f}x{uh:.0f}  base {bw:.0f}x{bh:.0f}  rail {rw:.0f}x{rh:.0f}")

x0 = MARGIN
placed = [("upright1", place(U, x0, MARGIN)), ("upright2", place(U, x0, MARGIN + uh + 3))]
sx = x0 + uw + 6
placed += [("base1", place(B, sx, MARGIN)), ("base2", place(B, sx + bw + 3, MARGIN))]
# rails sit inside the first upright's opening (between its legs, above its bottom bar)
u1 = placed[0][1].bounding_box()
inner_x0 = u1.min.X + (p.lw + 2 * (p.xc - p.lw / 2) - 2 * (p.xc - p.lw / 2)) / 2  # not used
cx = (u1.min.X + u1.max.X) / 2
legs_in = p.xc - p.lw / 2                    # half-width of the opening
ry = u1.min.Y + 4
placed += [("rail1", place(R, cx - rw / 2, ry)), ("rail2", place(R, cx - rw / 2, ry + rh + 6))]

meshes = [(n, mesh(part)) for n, part in placed]
for n, m in meshes:
    lo, hi = m.bounds
    assert lo[0] >= MARGIN - 1e-6 and lo[1] >= MARGIN - 1e-6 and hi[0] <= BED[0] - MARGIN and hi[1] <= BED[1] - MARGIN, (n, lo, hi)
bad = []
for (a, ma), (b, mb) in itertools.combinations(meshes, 2):
    if (ma.bounds[0] < mb.bounds[1]).all() and (mb.bounds[0] < ma.bounds[1]).all():
        v = trimesh.boolean.intersection([ma, mb], engine="manifold").volume
        if v > 0.5: bad.append((a, b, round(v, 1)))
print("overlaps:", bad or "none"); assert not bad
allm = trimesh.util.concatenate([m for _, m in meshes])
allm.export("out/test_plate.stl")
print("plate bounds:", allm.bounds.round(1).tolist())
