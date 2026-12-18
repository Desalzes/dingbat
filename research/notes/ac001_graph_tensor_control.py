from itertools import product
from functools import lru_cache

def rank(rows,p):
    basis={}
    for row in rows:
        row={k:v%p for k,v in row.items() if v%p}
        while row:
            k=min(row); v=row[k]
            if k not in basis:
                basis[k]={j:w*pow(v,-1,p)%p for j,w in row.items()}; break
            for j,w in basis[k].items():
                z=(row.get(j,0)-v*w)%p
                if z: row[j]=z
                else: row.pop(j,None)
    return len(basis)

def cut(n,edges,s): return sum(((s>>u)^(s>>v))&1 for u,v in edges)

def oracle(n,edges,s,d,p):
    # independently enumerate every nonzero tensor entry as an assignment per edge
    left=[i for v in range(n) if s>>v&1 for i,e in enumerate(edges) if v in e]
    right=[i for v in range(n) if not(s>>v&1) for i,e in enumerate(edges) if v in e]
    rows={}
    for a in product(range(d),repeat=len(edges)):
        x=tuple(a[i] for i in left); y=tuple(a[i] for i in right)
        rows.setdefault(x,{})[y]=1
    return rank(rows.values(),p)

def widths(n,edges):
    full=(1<<n)-1
    @lru_cache(None)
    def w(s):
        c=cut(n,edges,s)
        if s.bit_count()<=1: return c
        low=s&-s; a=(s-1)&s; best=len(edges)
        while a:
            if a&low: best=min(best,max(w(a),w(s^a)))
            a=(a-1)&s
        return max(c,best)
    @lru_cache(None)
    def lin(s):
        if not s:return 0
        return max(cut(n,edges,s),min(lin(s^(1<<v)) for v in range(n) if s>>v&1))
    return w(full),max(lin(full),max(cut(n,edges,1<<v) for v in range(n)))

graphs={'path4':(4,[(0,1),(1,2),(2,3)]),'star4':(4,[(0,1),(0,2),(0,3)]),'grid2':(4,[(0,1),(0,2),(1,3),(2,3)])}
checks=0
for name,(n,edges) in graphs.items():
    for d,p,s in product((2,3),(2,3),range(1<<n)):
        assert oracle(n,edges,s,d,p)==d**cut(n,edges,s),(name,d,p,s)
        checks+=1
print('rank checks',checks)
for name,(n,edges) in {**graphs,'path9':(9,[(i,i+1) for i in range(8)]),'tree7':(7,[((i-1)//2,i) for i in range(1,7)]),'grid3':(9,[(i,j) for i in range(9) for j in range(i+1,9) if (j-i==3 or j-i==1 and i//3==j//3)])}.items():
    print(name,widths(n,edges))
