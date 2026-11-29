import importlib.util
spec=importlib.util.spec_from_file_location("sd","probes/resilience/saddle_dev.py"); sd=importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
from build123d import *
from models.pegblock import RACK as r, holes
from models.plier_rack import _bed, _pad, _rounded
p=sd.Saddle(root_r=4)
smooth=lambda q:_rounded(q,r.edge_r)
reach=p.half+p.root_r+1.6
body=smooth(sd.wall(-reach,reach,r=r))
for s in (-1,1): body+=sd._arm(p,r,s,True)
part=body
for x in holes(2,r): part+=smooth(_pad(r,x,r.boss,r.face))
part=_bed(part,r)
on=lambda e: abs(e.bounding_box().max.Z-r.bottom)<1e-6 and abs(e.bounding_box().min.Z-r.bottom)<1e-6
es=[e for e in part.edges() if on(e)]
print(len(es))
for e in es:
    bb=e.bounding_box()
    try: chamfer([e],0.4); ok=True
    except Exception: ok=False
    print(e.geom_type, f"x {bb.min.X:.2f}..{bb.max.X:.2f} y {bb.min.Y:.2f}..{bb.max.Y:.2f} len {e.length:.3f}", ok)
