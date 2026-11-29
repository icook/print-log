import time, numpy as np
import voxel as V, core as C
d = V.load('base')
occ = d['saddle']
fx = C.keyway_nodes(d)
print('fixed nodes', fx.sum(), 'elements', occ.sum())
Fs = C.load_vectors(occ, d)
for k,F in Fs.items(): print(k, F.reshape(-1,3).sum(0))
t=time.time()
for mode,f in [('solid',None),('bend',None),('axial',None)]:
    r,us,fea = C.evaluate(occ, fx, Fs, mode, f)
    print(mode, {k:round(v,4) for k,v in r.items()}, round(time.time()-t,1))
