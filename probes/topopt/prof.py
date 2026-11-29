import time, numpy as np, core as C, opt, voxel as V
t=time.time(); P=opt.Problem('A'); print('init',time.time()-t)
x=np.full(int(P.design.sum()),0.6)
t=time.time(); rt=P.filtered(x); print('filter',time.time()-t)
Ee=np.full(P.fea.Ne,C.E0)
t=time.time(); K=P.fea.stiff(Ee); print('stiff',time.time()-t, K.nnz)
from sksparse.cholmod import cho_factor
t=time.time(); fac=cho_factor(K); print('factor',time.time()-t)
t=time.time(); fac.factorize(K); print('refactor',time.time()-t)
t=time.time(); u=fac.solve(P.fea.rhs(P.Fs['side5N'])); print('solve',time.time()-t)
t=time.time(); P.fea.energies(np.zeros(P.fea.nd)+1); print('energy',time.time()-t)
