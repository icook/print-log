import sys, importlib.util
from build123d import *
spec=importlib.util.spec_from_file_location("sd","probes/resilience/saddle_dev.py"); sd=importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
from geometry import seats, overhangs
from models.pegblock import RACK as R
def rep(name,p):
    try:
        m=sd.make(p); b=m.bounding_box(); sh=sd.make(p,rounded=False)
        print(f"{name:12s} v={m.volume:10.3f} valid={m.is_valid} solids={len(m.solids())} bbox=({b.min.X:.1f},{b.min.Y:.1f},{b.min.Z:.1f})..({b.max.X:.1f},{b.max.Y:.1f},{b.max.Z:.2f}) seats={seats(m,p.pegs,R)} ovh={len(overhangs(sh,R))} sharpvalid={sh.is_valid}")
    except Exception as e: print(name,"FAIL",type(e).__name__,e)
rep("default",sd.DEFAULT); rep("mallet",sd.MALLET)
for n,kw in [("r2",dict(root_r=2)),("r4",dict(root_r=4)),("r6",dict(root_r=6)),("rin1.5",dict(root_r_in=1.5)),("r4+in1.5",dict(root_r=4,root_r_in=1.5)),("t3.5",dict(wall_t=3.5)),("t5",dict(wall_t=5)),("pegs3",dict(pegs=3)),("taper16",dict(root_w=16)),("combo",dict(root_r=4,root_r_in=1.5,root_w=16,wall_t=3.5))]:
    rep(n,sd.Saddle(**kw))
