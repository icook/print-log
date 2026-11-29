import time, numpy as np, core as C, opt
P=opt.Problem('A')
K=P.fea.stiff(np.full(P.fea.Ne,C.E0))
from sksparse.cholmod import cho_factor
import inspect; print(inspect.signature(cho_factor))
for kw in [dict(), dict(order='metis'), dict(order='amd'), dict(supernodal_mode='supernodal'), dict(order='nesdis')]:
    try:
        t=time.time(); f=cho_factor(K, **kw); print(kw, time.time()-t, f.nnz if hasattr(f,'nnz') else '')
    except Exception as e: print(kw, 'err', str(e)[:80])
