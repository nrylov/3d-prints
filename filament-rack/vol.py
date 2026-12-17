from filament_rack import *
p=Params()
for n,f in (("upright",upright),("rail",rail),("foot",foot)):
    v=f(p).volume/1000; print(f"{n}: {v:.1f} cm3  ~{v*1.27:.0f} g solid PETG")
q=lambda c,r:(c+1)*r*upright(p).volume+2*c*r*rail(p).volume+2*(c+1)*foot(p).volume
print("2x2 rack solid:", round(q(2,2)/1000*1.27), "g")
