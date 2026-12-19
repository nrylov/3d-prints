import tempfile, numpy as np, trimesh, pyvista as pv
from build123d import Pos, export_stl
from filament_rack import Params, upright, base
p = Params(); pv.OFF_SCREEN = True
def mesh(part):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        export_stl(part, f.name); m = trimesh.load(f.name)
    return pv.PolyData(m.vertices, np.c_[np.full(len(m.faces), 3), m.faces].ravel())
parts = [(mesh(base(p)), "#777777"), (mesh(Pos(0,0,p.base_h)*upright(p)), "#e8884a"),
         (mesh(Pos(0,0,p.base_h+p.pitch)*upright(p)), "#d9a066")]
for name, zc in (("latch_base", p.base_h), ("latch_upright", p.base_h + p.pitch)):
    pl = pv.Plotter(off_screen=True, window_size=(900, 900)); pl.set_background("white")
    for m, c in parts: pl.add_mesh(m, color=c, show_edges=True, edge_color="#333333", line_width=0.6)
    xc = p.xc + p.lw/2
    pl.camera_position = [(xc, -140, zc + 10), (xc, 0, zc + 10), (0, 0, 1)]
    pl.camera.parallel_projection = True; pl.camera.parallel_scale = 38
    pl.screenshot(f"out/{name}.png"); pl.close()
