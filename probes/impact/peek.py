import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import post3
w = Path(sys.argv[1]); info = __import__("json").loads((w/"info.json").read_text())
b = post3.read_frd(w/"job.frd")
ids, v = b["CONTACT"]; xyz = post3.read_nodes(w/"job.inp", info["nodes"])
m = (np.abs(v).sum(1) > 0)
print("nodes with any contact value", m.sum(), "of", len(ids))
for k, name in enumerate(["COPEN","CSLIP1","CSLIP2","CPRESS","CSHEAR1","CSHEAR2"]):
    print(name, v[m, k].min(), v[m, k].max())
print("slave nodes below n_saddle:", (ids[m] <= info["offsets"][1]).sum())
