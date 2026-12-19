"""Slotted flat-plate filament rack (build123d). No screws, glue, pegs or supports.

Every part is an 8 mm thick 2D profile that prints FLAT on the bed:
holes/slots are vertical cuts, there are no overhangs, and loads run in the
plane of the layers (the strong direction for PETG).

  Upright - U-shaped plate (XZ plane): two legs + a bottom bar. Each leg has an
            open slot at its top AND at its bottom edge.
  Rail    - blade (YZ plane) a spool rolls on, with a short "neck" at each end.
            The neck drops into the slot of the upright below AND the slot of
            the upright above (the joint is sandwiched), and the blade's
            shoulders trap the upright's plate between two neighbouring rails.
  Base    - short ground plate with two slots; the lowest rails sit on it.

Rails lock the uprights in x (slot walls) and y (shoulders); uprights lock the
rails the same way. Stacking is leg-on-leg, so the load path is straight down.
Run: python filament_rack.py  -> STL/STEP in ./out (print orientation)
"""
from __future__ import annotations
from dataclasses import dataclass
from math import asin, degrees, sqrt
from pathlib import Path
from build123d import (Align, Axis, Box, BuildPart, BuildSketch, Part, Plane, Polygon, Pos, Rot,
                       chamfer, export_step, export_stl, extrude, fillet)

MIN = (Align.CENTER, Align.CENTER, Align.MIN)


@dataclass(frozen=True)
class Params:
    spool_od: float = 200.0
    spool_w: float = 72.0
    side_gap: float = 2.0
    level_gap: float = 6.0
    contact_x: float = 55.0     # half the distance between the two rail contact lines
    floor_gap: float = 3.0
    clr: float = 0.25           # per-side print clearance (PETG slip fit)
    tu: float = 8.0             # upright / base plate thickness (y)
    tr: float = 8.0             # rail thickness (x)
    lw: float = 20.0            # leg width
    ds: float = 9.0             # slot depth (each of top and bottom)
    hb: float = 24.0            # rail blade height
    bar_h: float = 10.0         # upright bottom bar height
    base_h: float = 20.0        # base plate height  (= rail junction height)
    foot_ext: float = 20.0      # base overhang past the legs
    win_w: float = 8.0          # leg lightening window width
    win_len: float = 40.0
    win_rib: float = 14.0
    win_margin: float = 26.0
    rib_r: float = 1.5          # corner radius
    # snap latches between stacked pieces (flex in the plate plane)
    arm_gap: float = 1.0        # slit between arm and leg
    arm_t: float = 3.5          # arm thickness
    arm_root: float = 18.0      # arm root this far below the junction plane
    arm_top: float = 13.5       # arm tip this far above the junction plane
    barb_z: float = 9.0         # barb underside above the junction plane
    barb_h: float = 3.5
    barb_p: float = 1.5         # how far the barb sticks past the leg face
    barb_tip: float = 1.0
    notch_d: float = 1.7
    notch_z0: float = 8.8
    notch_z1: float = 13.0

    @property
    def xc(self): return self.contact_x + self.tr / 2
    @property
    def pitch(self): return self.spool_od + self.level_gap
    @property
    def rail_span(self): return self.spool_w + 2 * self.side_gap
    @property
    def cell(self): return self.rail_span + self.tu
    @property
    def slot_w(self): return self.tr + 2 * self.clr
    @property
    def neck_h(self): return 2 * self.ds - 0.4
    def z_j(self, k): return self.base_h + k * self.pitch      # junction height of level k
    def contact_z(self, k): return self.z_j(k) + self.hb / 2


def _round(body, p, axis):
    try:
        return fillet(body.edges().filter_by(axis), p.rib_r)
    except Exception:
        return body



def _barb(p: Params, s: int, zj: float) -> Part:
    xf = p.xc + p.lw / 2                 # leg outer face (positive side)
    xo = xf + p.arm_gap                  # arm inner face
    xt = xf - p.barb_p                   # barb tip
    zb = zj + p.barb_z
    pts = [(xo, zb), (xt, zb), (xt, zb + p.barb_tip), (xo, zb + p.barb_h)]
    pts = [(s * x, z) for x, z in pts]
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon(*pts, align=None)
        extrude(amount=p.tu / 2, both=True)
    return Part(bp.part.wrapped)


def _arm(p: Params, s: int, zj: float) -> Part:
    """Flexible latch arm rising past the junction plane zj on the outside of a leg."""
    xf = p.xc + p.lw / 2
    xo = xf + p.arm_gap
    z0, z1 = zj - p.arm_root, zj + p.arm_top
    col = Pos(s * (xo + p.arm_t / 2), 0, z0) * Box(p.arm_t, p.tu, z1 - z0, align=MIN)
    # bridge from the leg face across the slit at the root (3 mm tall)
    bw = p.arm_gap + p.arm_t + 0.02
    bridge = Pos(s * (xf - 0.01 + bw / 2), 0, z0) * Box(bw, p.tu, 3.0, align=MIN)
    return Part((col + bridge + _barb(p, s, zj)).wrapped)


def upright(p: Params = Params()) -> Part:
    """XZ plane, thickness along y centred on 0, z = 0..pitch."""
    H = p.pitch
    body = None
    for s in (-1, 1):
        leg = Pos(s * p.xc, 0, 0) * Box(p.lw, p.tu, H, align=MIN)
        body = leg if body is None else body + leg
    body = body + Box(2 * (p.xc - p.lw / 2) + 0.2, p.tu, p.bar_h, align=MIN)
    for s in (-1, 1):
        body = body - Pos(s * p.xc, 0, H - p.ds) * Box(p.slot_w, p.tu + 2, p.ds + 1, align=MIN)
        body = body - Pos(s * p.xc, 0, -1) * Box(p.slot_w, p.tu + 2, p.ds + 1, align=MIN)
    for s_ in (-1, 1):
        body = body + _arm(p, s_, H)
        xf = p.xc + p.lw / 2
        body = body - Pos(s_ * (xf - p.notch_d / 2 + 0.005), 0, p.notch_z0) * Box(
            p.notch_d + 0.01, p.tu + 2, p.notch_z1 - p.notch_z0, align=MIN)
    n = int((H - 2 * p.win_margin + p.win_rib) // (p.win_len + p.win_rib))
    used = n * p.win_len + (n - 1) * p.win_rib
    z = (H - used) / 2
    for _ in range(n):
        for s in (-1, 1):
            body = body - Pos(s * p.xc, 0, z) * Box(p.win_w, p.tu + 2, p.win_len, align=MIN)
        z += p.win_len + p.win_rib
    return Part(_round(body, p, Axis.Y).wrapped)


def rail(p: Params = Params()) -> Part:
    """YZ plane, thickness along x, z centred on the junction plane z=0."""
    bl = p.rail_span / 2 - 0.2            # blade half length
    nl = p.cell / 2 - 0.2                 # neck end (just short of plate mid-plane)
    body = Box(p.tr, 2 * bl, p.hb)
    for e in (-1, 1):
        nk = Pos(0, e * (bl + nl) / 2, 0) * Box(p.tr, nl - bl + 0.02, p.neck_h)
        body = body + nk
    # lightening windows in the blade (keep 6 mm flanges, ribs at ends and middle)
    wh = p.hb - 12
    wl = (2 * bl - 2 * 8 - 12) / 2
    for e in (-1, 1):
        yc = e * (6 + wl / 2)
        body = body - Pos(0, yc, 0) * Box(p.tr + 2, wl, wh)
    body = _round(body, p, Axis.X)
    top = body.faces().sort_by(Axis.Z)[-1]
    try:
        body = chamfer(top.edges().filter_by(Axis.Y), 1.2)
    except Exception:
        pass
    return Part(body.wrapped)


def base(p: Params = Params()) -> Part:
    w = 2 * (p.xc + p.lw / 2 + p.foot_ext)
    body = Box(w, p.tu, p.base_h, align=MIN)
    for s in (-1, 1):
        body = body - Pos(s * p.xc, 0, p.base_h - p.ds) * Box(p.slot_w, p.tu + 2, p.ds + 1, align=MIN)
    # latch arms: cut a slit on each side of the arm column and let the column rise
    xf = p.xc + p.lw / 2
    root = p.base_h - 10.0
    for s in (-1, 1):
        for x0 in (xf, xf + p.arm_gap + p.arm_t):
            body = body - Pos(s * (x0 + p.arm_gap / 2), 0, root) * Box(
                p.arm_gap, p.tu + 2, p.base_h - root + 1, align=MIN)
        xo = xf + p.arm_gap
        ext = Pos(s * (xo + p.arm_t / 2), 0, p.base_h - 0.01) * Box(
            p.arm_t, p.tu, p.arm_top + 0.01, align=MIN)
        body = body + ext + _barb(p, s, p.base_h)
    return Part(_round(body, p, Axis.Y).wrapped)


def assemble(cols: int = 3, rows: int = 2, p: Params = Params()):
    items, u, r, b = [], upright(p), rail(p), base(p)
    for c in range(cols + 1):
        y = c * p.cell
        items.append(("base", Pos(0, y, 0) * b))
        for k in range(rows):
            items.append(("upright", Pos(0, y, p.z_j(k)) * u))
    for c in range(cols):
        y = (c + 0.5) * p.cell
        for k in range(rows):
            for s in (-1, 1):
                items.append(("rail", Pos(s * p.xc, y, p.z_j(k)) * r))
    return items


def part_counts(cols, rows):
    return {"base": cols + 1, "upright": (cols + 1) * rows, "rail": 2 * cols * rows}


def spool_clearances(p: Params = Params()):
    R = p.spool_od / 2
    centre = p.contact_z(0) + sqrt(R**2 - p.contact_x**2)
    return {
        "spool_bottom_above_floor": round(centre - R, 1),
        "gap_to_next_spool": p.pitch - 2 * R,
        "cradle_half_angle_deg": round(degrees(asin(p.contact_x / R)), 1),
        "upright_mm": (round(2 * (p.xc + p.lw / 2), 1), p.pitch, p.tu),
        "base_mm": (round(2 * (p.xc + p.lw / 2 + p.foot_ext), 1), p.base_h, p.tu),
        "rail_mm": (p.cell - 0.4, p.hb, p.tr),
    }


def export_all(out: Path, p: Params = Params()):
    out.mkdir(exist_ok=True)
    for f in out.glob("*"):
        if f.suffix in (".stl", ".step"):
            f.unlink()
    parts = {
        "upright": Rot(Z=90) * (Rot(X=90) * upright(p)),   # lie flat, long axis along bed X
        "base": Rot(X=90) * base(p),
        "rail": Rot(Y=90) * rail(p),                        # thickness -> z, lies on its side
    }
    for name, part in parts.items():
        part = Pos(0, 0, -part.bounding_box().min.Z) * part
        export_stl(part, str(out / f"{name}.stl"))
        export_step(part, str(out / f"{name}.step"))


if __name__ == "__main__":
    export_all(Path(__file__).parent / "out")
    print(spool_clearances())
