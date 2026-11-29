import numpy as np, check, voxel as V, sys
d=V.load('base')
for name,o in [('baseline',d['saddle'])]+[(f,np.load(V.OUT/f"opt-{f}.npz")['occ']) for f in sys.argv[1:]]:
    oh=check.overhang(o); th=check.thin(o)
    print(name, int(o.sum()), 'down',oh['down_mm2'],'bad',oh['bad_mm2'],'thin',round(th['frac'],3),'pieces',check.pieces(o))
