from filament_rack import *
p=Params()
for n,f in (("upright",upright),("frame",frame),("base",base)):
    v=f(p).volume/1000; print(f"{n}: {v:.1f} cm3  ~{v*1.27:.0f} g solid PETG")
for c,r in ((3,2),(2,3)):
    n=part_counts(c,r); v={"upright":upright(p).volume,"frame":frame(p).volume,"base":base(p).volume}
    print(c,"x",r,n,"solid:",round(sum(n[k]*v[k] for k in n)/1000*1.27),"g")
