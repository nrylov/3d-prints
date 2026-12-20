#!/usr/bin/env python3
"""Slice an STL for a Prusa MK3S+ using PrusaSlicer's bundled presets (no GUI).

usage: slice_mk3s.py PLATE.stl OUT.gcode [--layer 0.20|0.30] [--filament "Generic PETG"]
                     [--infill 10] [--perimeters 2] [--set key=value ...]
Resolves each preset's `inherits` chain from the installed PrusaResearch.ini, merges
printer + print + filament, applies overrides, and runs the PrusaSlicer CLI.
"""
import argparse, configparser, subprocess, sys, tempfile
from pathlib import Path

VENDOR = Path.home() / "Library/Application Support/PrusaSlicer/vendor/PrusaResearch.ini"
CLI = "/Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer"
PRINTER = "Original Prusa i3 MK3S & MK3S+"
PRINTS = {"0.20": "0.20mm QUALITY @MK3", "0.30": "0.30mm DRAFT @MK3", "0.15": "0.15mm QUALITY @MK3"}

def load():
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    cp.read(VENDOR, encoding="utf-8")
    return cp

def resolve(cp, kind, name):
    sec = f"{kind}:{name}"
    if sec not in cp: raise SystemExit(f"preset not found: {sec}")
    merged = {}
    for parent in [x.strip() for x in cp[sec].get("inherits", "").split(";") if x.strip()]:
        merged.update(resolve(cp, kind, parent))
    merged.update({k: v for k, v in cp[sec].items() if k not in ("inherits", "renamed_from")})
    return merged

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stl"); ap.add_argument("gcode")
    ap.add_argument("--layer", default="0.20"); ap.add_argument("--filament", default="Generic PETG")
    ap.add_argument("--infill", default="10"); ap.add_argument("--perimeters", default="2")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--arrange", action="store_true", help="let PrusaSlicer centre/arrange the objects (use for single parts)")
    a = ap.parse_args()
    cp = load()
    cfg = {}
    cfg.update(resolve(cp, "printer", PRINTER))
    cfg.update(resolve(cp, "print", PRINTS[a.layer]))
    cfg.update(resolve(cp, "filament", a.filament))
    for k in [k for k in cfg if k.startswith(("compatible_", "renamed"))] + ["print_settings_id", "filament_settings_id", "printer_settings_id"]:
        cfg.pop(k, None)
    cfg.update({"perimeters": a.perimeters, "fill_density": a.infill + "%", "fill_pattern": "gyroid",
                "brim_width": "0", "skirts": "1", "support_material": "0", "support_material_auto": "0"})
    for kv in a.set:
        k, v = kv.split("=", 1); cfg[k] = v
    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as f:
        f.write("\n".join(f"{k} = {v}" for k, v in cfg.items())); ini = f.name
    cmd = [CLI, "--export-gcode", "--load", ini, "--output", a.gcode, a.stl] + ([] if a.arrange else ["--dont-arrange"])
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    sys.exit(r.returncode)

if __name__ == "__main__":
    main()
