import importlib.util, sys
spec=importlib.util.spec_from_file_location("sd","probes/resilience/saddle_dev.py"); sd=importlib.util.module_from_spec(spec); spec.loader.exec_module(sd)
from build123d import *
from models.plier_rack import BURY
import models.hammer_saddle as hs
SINK=float(sys.argv[1]); RAD=float(sys.argv[2])
def fil(x, side, y, r, z0, z1):
    box = sd._block(min(x, x+side*r)-(BURY if side<0 else 0), max(x,x+side*r)+(BURY if side>0 else 0), y-BURY, y+r, z0, z1)
    return box - Pos(x+side*r, y+r-SINK, (z0+z1)/2)*Cylinder(r, z1-z0+2)
sd._fillet=fil
for rounded in (False, True):
    try:
        m=sd.make(sd.Saddle(root_r=RAD), rounded=rounded); print(SINK,RAD,rounded,"ok",m.volume,m.is_valid,len(m.solids()))
    except Exception as e: print(SINK,RAD,rounded,"FAIL",e)
