"""Modular, tool-free filament spool rack (build123d) - U-upright design.

Three printed parts, no screws or glue:

  Upright  - open-topped U: two legs joined by a bottom bar. A peg on each leg
             top, a socket under each leg bottom, so uprights stack in columns.
  Frame    - flat rectangular frame: two long rails (the spool cradle) joined by
             a tie at each end. Its ends rest on the leg tops, notched around the
             pegs. The next upright's legs sit on top and clamp it in place.
             One frame per spool.  Neighbouring frames share a leg: each takes
             half of the leg top, both notch around the same peg.
  Base     - short, wide ground-level piece (flat plate with leg-top blocks and
             pegs) so the lowest spool sits near the floor and the rack has a
             wide, tip-resistant footprint.

Load path: spool -> frame rails -> leg tops -> legs -> pegs/sockets -> down the
column -> base -> floor. Everything is compression; the pegs through the frame
notches lock every level and column together laterally.

Run:  python filament_rack.py   -> writes STL/STEP into ./out
"""
from __future__ import annotations

from dataclasses import dataclass
from math import asin, degrees, sqrt
from pathlib import Path

from build123d import Align, Axis, Box, Part, Pos, Rot, chamfer, export_step, export_stl

MIN = (Align.CENTER, Align.CENTER, Align.MIN)  # centred in XY, sitting on z=0


@dataclass(frozen=True)
class Params:
    # --- spool ---------------------------------------------------------------
    spool_od: float = 200.0      # flange outer diameter
    spool_w: float = 72.0        # overall width (widest standard 1 kg spool)
    side_gap: float = 2.0        # play between spool and each upright leg
    level_gap: float = 6.0       # air between a spool and the one above it
    contact_x: float = 55.0      # half-distance between the two rail contact lines
    floor_gap: float = 3.0       # min air under the lowest spool

    # --- parts -----------------------------------------------------------------
    clr: float = 0.30            # per-side print clearance (PETG slip fit)
    lw: float = 16.0             # leg width (x) = rail width
    ld: float = 20.0             # leg depth along the spool axis (y)
    bh: float = 14.0             # upright bottom-bar height
    rt: float = 8.0              # frame thickness
    peg_x: float = 7.0
    peg_y: float = 7.0
    sock_d: float = 8.0          # how far a peg goes into the socket above
    foot_ext: float = 40.0       # base plate overhang beyond the legs (each side)
    base_plate: float = 6.0
    base_top: float = 14.0       # top of the base's leg blocks
    slot_w: float = 8.0          # lightening slots through the legs (along y): width (x)
    slot_len: float = 40.0       # ... length (z)
    slot_rib: float = 14.0       # ... solid rib left between slots
    slot_margin: float = 28.0    # ... solid at each end of a leg (pegs, bar, sockets)

    # --- derived -------------------------------------------------------------
    @property
    def peg_h(self) -> float:           # peg passes through the frame, then into the socket
        return self.rt + self.sock_d

    @property
    def pitch(self) -> float:           # vertical pitch between spool levels
        return self.spool_od + self.level_gap

    @property
    def h_u(self) -> float:             # upright height without pegs
        return self.pitch - self.rt

    @property
    def cx(self) -> float:              # leg / rail centre-line x
        return self.contact_x + self.lw / 2

    @property
    def rail_span(self) -> float:       # clear distance between upright faces
        return self.spool_w + 2 * self.side_gap

    @property
    def cell_pitch(self) -> float:      # upright centre to upright centre
        return self.rail_span + self.ld

    @property
    def c0(self) -> float:              # top of the lowest frame (spool contact plane)
        return self.base_top + self.rt


def upright(p: Params = Params()) -> Part:
    """U in the XZ plane, thickness along Y centred on 0, z from 0..h_u (+pegs)."""
    body = None
    for s in (-1, 1):
        leg = Pos(s * p.cx, 0, 0) * Box(p.lw, p.ld, p.h_u, align=MIN)
        body = leg if body is None else body + leg
    body = body + Box(2 * p.contact_x + 0.2, p.ld, p.bh, align=MIN)
    # lightening slots: through-holes along y (vertical when the part lies flat to print)
    z = p.slot_margin
    while z + p.slot_len <= p.h_u - p.slot_margin + 1e-6:
        for s in (-1, 1):
            body = body - Pos(s * p.cx, 0, z) * Box(p.slot_w, p.ld + 2, p.slot_len, align=MIN)
        z += p.slot_len + p.slot_rib
    for s in (-1, 1):
        peg = Pos(s * p.cx, 0, p.h_u) * Box(p.peg_x, p.peg_y, p.peg_h, align=MIN)
        peg = chamfer(peg.faces().sort_by(Axis.Z)[-1].edges(), 1.0)
        body = body + peg
        sock = Pos(s * p.cx, 0, -0.01) * Box(
            p.peg_x + 2 * p.clr, p.peg_y + 2 * p.clr, p.sock_d + 0.6 + 0.01, align=MIN
        )
        body = body - sock
    return Part(body.wrapped)


def frame(p: Params = Params()) -> Part:
    """Rectangular frame centred on (0,0), z 0..rt. Rails along Y at x=+-cx."""
    L = p.cell_pitch - 0.4          # leave 0.4 mm between neighbouring frames
    body = None
    for s in (-1, 1):
        rail = Pos(s * p.cx, 0, 0) * Box(p.lw, L, p.rt, align=MIN)
        body = rail if body is None else body + rail
    tie_y = p.ld / 2 - 0.2          # half a leg top
    for e in (-1, 1):
        y = e * (p.rail_span / 2 + tie_y / 2)
        body = body + Pos(0, y, 0) * Box(2 * p.contact_x + 0.2, tie_y, p.rt, align=MIN)
    # notches around the shared pegs at the four corners
    nd = p.peg_y / 2 + p.clr
    for s in (-1, 1):
        for e in (-1, 1):
            notch = Pos(s * p.cx, e * (L / 2 - nd / 2 + 0.005), -0.01) * Box(
                p.peg_x + 2 * p.clr, nd + 0.01, p.rt + 0.02, align=MIN
            )
            body = body - notch
    # soften the edge the spool rolls on
    edges = [
        e
        for e in body.edges().filter_by(Axis.Y)
        if abs(e.center().Z - p.rt) < 0.01 and abs(abs(e.center().X) - p.contact_x) < 0.01
    ]
    if edges:
        body = chamfer(edges, 1.5)
    return Part(body.wrapped)


def base(p: Params = Params()) -> Part:
    """Ground piece: wide flat plate, a block under each leg, a peg on each block."""
    w = 2 * p.cx + p.lw + 2 * p.foot_ext
    body = Box(w, p.ld, p.base_plate, align=MIN)
    for s in (-1, 1):
        blk = Pos(s * p.cx, 0, p.base_plate - 0.01) * Box(
            p.lw, p.ld, p.base_top - p.base_plate + 0.01, align=MIN
        )
        peg = Pos(s * p.cx, 0, p.base_top) * Box(p.peg_x, p.peg_y, p.peg_h, align=MIN)
        peg = chamfer(peg.faces().sort_by(Axis.Z)[-1].edges(), 1.0)
        body = body + blk + peg
    return Part(body.wrapped)


# ------------------------------------------------------------------------------
# Assembly (preview, interference checks, counts)
# ------------------------------------------------------------------------------
def level_contact_z(p: Params, k: int) -> float:
    return p.c0 + k * p.pitch


def assemble(cols: int = 3, rows: int = 2, p: Params = Params()) -> list[tuple[str, Part]]:
    items: list[tuple[str, Part]] = []
    u, f, b = upright(p), frame(p), base(p)
    for c in range(cols + 1):
        y = c * p.cell_pitch
        items.append(("base", Pos(0, y, 0) * b))
        for k in range(1, rows):
            items.append(("upright", Pos(0, y, level_contact_z(p, k - 1)) * u))
    for c in range(cols):
        y = (c + 0.5) * p.cell_pitch
        for k in range(rows):
            items.append(("frame", Pos(0, y, level_contact_z(p, k) - p.rt) * f))
    return items


def part_counts(cols: int, rows: int) -> dict:
    return {"base": cols + 1, "upright": (cols + 1) * (rows - 1), "frame": cols * rows}


def spool_clearances(p: Params = Params()) -> dict:
    R = p.spool_od / 2
    drop = sqrt(R**2 - p.contact_x**2)
    centre = p.c0 + drop
    return {
        "spool_bottom_above_floor": centre - R,
        "gap_to_next_spool": p.pitch - 2 * R,
        "cradle_half_angle_deg": round(degrees(asin(p.contact_x / R)), 1),
        "upright_print_mm": (p.h_u + p.peg_h, 2 * p.cx + p.lw, p.ld),
        "base_print_mm": (2 * p.cx + p.lw + 2 * p.foot_ext, p.ld, p.base_top + p.peg_h),
        "frame_print_mm": (2 * (p.cx + p.lw / 2), p.cell_pitch, p.rt),
    }


def export_all(out: Path, p: Params = Params()) -> None:
    out.mkdir(exist_ok=True)
    for old in out.glob("*"):
        if old.suffix in (".stl", ".step"):
            old.unlink()
    u = Rot(Z=90) * (Rot(X=90) * upright(p))   # lie flat, long axis along bed X (250 mm)
    parts = {
        "upright": u,
        "frame": frame(p),
        "base": base(p),
    }
    for name, part in parts.items():
        part = Pos(0, 0, -part.bounding_box().min.Z) * part
        export_stl(part, str(out / f"{name}.stl"))
        export_step(part, str(out / f"{name}.step"))


if __name__ == "__main__":
    export_all(Path(__file__).parent / "out")
    print(spool_clearances())
