import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import post3
w = Path(sys.argv[1]); info = json.loads((w/"info.json").read_text())
b = post3.read_frd(w/"job.frd"); xyz = post3.read_nodes(w/"job.inp", info["nodes"])
ids, u = b["DISP"]; d = np.zeros((info["nodes"], 3)); d[ids-1] = u
n0 = info["offsets"][1]
post = np.arange(n0, info["nodes"]); P = xyz[post]
for lab, m in (("post faces at the key top", (np.abs(P[:,1]-15.7)<1e-6)&(P[:,2]>-10.2)&(P[:,2]<-8)),
               ("post faces near the foot", (np.abs(P[:,1]-15.7)<1e-6)&(P[:,2]<-20))):
    print(" ", lab, d[post[m]].mean(0).round(5), "n", m.sum())
