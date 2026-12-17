"""Modular, tool-free filament spool rack (build123d).

Three printed parts, no screws or glue:

  Upright  - ladder-shaped side frame. Two legs joined by a top and a bottom
             bar. Pegs on top of the legs / sockets underneath let uprights
             stack into columns. Each leg has rail pockets on BOTH faces, so
             one upright serves the cell on its left and the cell on its right.
  Rail     - spool support bar. Stepped tenons at both ends seat in the
             pockets of two neighbouring uprights. Two rails per spool form a
             V-cradle.
  Foot     - small base pad with a peg that plugs into the bottom socket of a
             leg (ground level only; widens the footprint so tall stacks do
             not tip).

Load path: spool -> rails -> pocket floor in the leg -> leg -> pegs -> down the
column -> foot -> table. Everything is compression/shear; no part relies on
friction or glue to carry the spools. The rails tie neighbouring uprights
together, the pegs tie levels together, so the grid cannot slide apart like a
house of cards.

Run:  python filament_rack.py   -> writes STL/STEP into ./out and previews.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import asin, degrees, sqrt
from pathlib import Path

from build123d import (
    Align,
    Axis,
    Box,
    Location,
    Part,
    Pos,
    Rot,
    chamfer,
    export_step,
    export_stl,
)

MIN = (Align.CENTER, Align.CENTER, Align.MIN)  # centred in XY, sitting on z=0


@dataclass(frozen=True)
class Params:
    # --- spool (measure yours!) -------------------------------------------
    spool_od: float = 200.0      # flange outer diameter
    spool_w: float = 72.0        # widest standard 1 kg spool (most are 55-70)
    side_gap: float = 2.0        # play between spool and each upright
    level_gap: float = 6.0       # air between a spool and the one above it
    contact_x: float = 70.0      # half-distance between the two rail contact lines

    # --- joints / printing ------------------------------------------------
    clr: float = 0.30            # per-side print clearance for PETG slip fits
    t: float = 14.0              # upright thickness (along the spool axis)
    leg_w: float = 24.0          # leg width
    bar_h: float = 14.0          # top/bottom bar height
    rail_bw: float = 22.0        # rail body width
    rail_bh: float = 24.0        # rail body height
    tenon_w: float = 16.0        # rail tenon width
    tenon_h: float = 16.0        # rail tenon height
    peg_h: float = 9.0           # stacking peg height
    peg_w: float = 16.0          # peg width (x)
    peg_t: float = 8.0           # peg thickness (y)
    rail_z: float = 40.0         # tenon centre height above upright bottom
    foot_len: float = 70.0       # foot length along the spool axis
    foot_w: float = 40.0         # foot width
    foot_h: float = 6.0

    # derived ---------------------------------------------------------------
    @property
    def pitch(self) -> float:    # vertical pitch of one level
        return self.spool_od + self.level_gap

    @property
    def leg_cx(self) -> float:   # leg centre-line x
        return self.contact_x + self.rail_bw / 2

    @property
    def pocket_depth(self) -> float:  # per side; leaves a web in the middle
        return 5.5

    @property
    def rail_span(self) -> float:     # distance between upright faces
        return self.spool_w + 2 * self.side_gap

    @property
    def cell_pitch(self) -> float:    # upright centre to upright centre
        return self.rail_span + self.t


def upright(p: Params = Params()) -> Part:
    """Ladder side frame in the XZ plane, thickness along Y, z from 0..pitch.
    Pegs stick out of the top (+peg_h); sockets sink into the bottom."""
    H, t = p.pitch, p.t
    parts = []
    for s in (-1, 1):
        parts.append(Pos(s * p.leg_cx, 0, 0) * Box(p.leg_w, t, H, align=MIN))
    inner = 2 * (p.leg_cx - p.leg_w / 2)
    for z0 in (0, H - p.bar_h):
        parts.append(Pos(0, 0, z0) * Box(inner + 0.2, t, p.bar_h, align=MIN))
    body = parts[0]
    for q in parts[1:]:
        body = body + q

    # pegs (top) and sockets (bottom) on each leg
    for s in (-1, 1):
        peg = Pos(s * p.leg_cx, 0, H) * Box(p.peg_w, p.peg_t, p.peg_h, align=MIN)
        peg = chamfer(peg.faces().sort_by(Axis.Z)[-1].edges(), 1.5)
        body = body + peg
        sock = Pos(s * p.leg_cx, 0, -0.01) * Box(
            p.peg_w + 2 * p.clr, p.peg_t + 2 * p.clr, p.peg_h + p.clr + 0.01, align=MIN
        )
        body = body - sock

    # rail pockets on both faces of each leg
    for s in (-1, 1):
        for side in (-1, 1):
            d = p.pocket_depth
            pocket = Pos(
                s * p.leg_cx, side * (t / 2 - d / 2 + 0.005), p.rail_z
            ) * Box(p.tenon_w + 2 * p.clr, d + 0.01, p.tenon_h + 2 * p.clr)
            body = body - pocket
    return Part(body.wrapped)


def rail(p: Params = Params()) -> Part:
    """Straight support bar. Axis along Y, body between the upright faces,
    one stepped tenon at each end. Origin: centre of the tenon axis."""
    L = p.rail_span
    body = Box(p.rail_bw, L, p.rail_bh)
    for side in (-1, 1):
        d = p.pocket_depth - 0.2  # stops 0.2 short of the pocket floor
        tenon = Pos(0, side * (L / 2 + d / 2), 0) * Box(p.tenon_w, d, p.tenon_h)
        body = body + tenon
    # hollow channel in the underside (rail is printed upside-down, so no overhang)
    chan_len = L - 2 * 6.0  # 6 mm solid at each end, at the tenon root
    body = body - Pos(0, 0, -p.rail_bh / 2 + (p.rail_bh - 7.0) / 2 - 0.01) * Box(p.rail_bw - 8.0, chan_len, p.rail_bh - 7.0 + 0.02)
    # round the top edges that touch the spool
    top = body.faces().sort_by(Axis.Z)[-1]
    body = chamfer(top.edges().filter_by(Axis.Y), 2.0)
    return Part(body.wrapped)


def foot(p: Params = Params()) -> Part:
    """Base pad with a peg. The peg plugs into the leg's bottom socket."""
    pad = Box(p.foot_w, p.foot_len, p.foot_h, align=MIN)
    peg = Pos(0, 0, p.foot_h) * Box(p.peg_w, p.peg_t, p.peg_h, align=MIN)
    res = pad + peg
    return Part(res.wrapped)


# --------------------------------------------------------------------------
# Assembly (for preview + interference checks)
# --------------------------------------------------------------------------
def assemble(cols: int = 2, rows: int = 2, p: Params = Params()) -> list[Part]:
    items: list[Part] = []
    u, r, f = upright(p), rail(p), foot(p)
    for c in range(cols + 1):
        y = c * p.cell_pitch
        for lvl in range(rows):
            items.append(Pos(0, y, lvl * p.pitch) * u)
        for s in (-1, 1):
            items.append(Pos(s * p.leg_cx, y, -p.foot_h) * f)
    for c in range(cols):
        y = (c + 0.5) * p.cell_pitch
        for lvl in range(rows):
            for s in (-1, 1):
                items.append(Pos(s * p.leg_cx, y, lvl * p.pitch + p.rail_z) * r)
    return items


def spool_clearances(p: Params = Params()) -> dict:
    """Geometry sanity numbers for the V-cradle."""
    R = p.spool_od / 2
    drop = sqrt(R**2 - p.contact_x**2)
    contact_z = p.rail_z + p.rail_bh / 2
    centre = contact_z + drop
    return {
        "spool_centre_z": centre,
        "spool_bottom_z": centre - R,
        "spool_top_z": centre + R,
        "next_spool_bottom_z": centre - R + p.pitch,
        "gap_to_next_spool": (centre - R + p.pitch) - (centre + R),
        "cradle_half_angle_deg": degrees(asin(p.contact_x / R)),
        "print_footprint_upright_mm": (2 * (p.leg_cx + p.leg_w / 2), p.pitch),
    }


def export_all(out: Path, p: Params = Params()) -> None:
    out.mkdir(exist_ok=True)
    # print orientation: upright lies flat (Y -> Z); rail lies on its side
    u = Rot(X=90) * upright(p)
    u = Pos(0, 0, -u.bounding_box().min.Z) * u
    r = Rot(Z=90) * (Rot(X=180) * rail(p))  # upside-down so the hollow channel opens upward; long axis along X
    r = Pos(0, 0, -r.bounding_box().min.Z) * r
    f = foot(p)
    for name, part in (("upright", u), ("rail", r), ("foot", f)):
        export_stl(part, str(out / f"{name}.stl"))
        export_step(part, str(out / f"{name}.step"))


if __name__ == "__main__":
    here = Path(__file__).parent
    export_all(here / "out")
    print(spool_clearances())
