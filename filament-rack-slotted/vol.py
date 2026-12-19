from filament_rack import *
p=Params(); v={"upright":upright(p).volume,"rail":rail(p).volume,"base":base(p).volume}
for k,x in v.items(): print(f"{k}: {x/1000:.1f} cm3  ~{x/1000*1.27:.0f} g solid PETG")
for c,r in ((3,2),(2,3)):
    n=part_counts(c,r); print(c,"x",r,n,"solid:",round(sum(n[k]*v[k] for k in n)/1000*1.27),"g")
