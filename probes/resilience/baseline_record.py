from models.hammer_saddle import *
for n,p in (("def",DEFAULT),("mal",MALLET)):
    for rd in (True,False):
        m=make(p,rounded=rd); b=m.bounding_box()
        print(n,rd,repr(m.volume),m.area,b.min,b.max,len(m.faces()),len(m.edges()))
