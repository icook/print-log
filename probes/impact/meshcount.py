import sys, time
import fea
from models import hammer_saddle as hs
size = float(sys.argv[1]); rounded = sys.argv[2] == "1"
t = time.time()
m = fea.mesh(hs.make(rounded=rounded), size)
print(size, rounded, "vertices", m.nvertices, "nodes P2", m.p.shape[1], "unknowns ~", 3 * m.p.shape[1], "%.1fs" % (time.time() - t))
