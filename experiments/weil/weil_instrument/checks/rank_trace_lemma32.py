import numpy as np
rng=np.random.default_rng(1)
worst=1e9
for t in range(200000):
    d=rng.integers(2,8)
    r=rng.integers(0,d+1)
    A=rng.normal(size=(d,r))*rng.choice([0.3,1,2]) if r else np.zeros((d,0))
    P=A@A.T
    b=rng.integers(0,d+1)
    # Q with exactly <=b positive eigenvalues
    U,_=np.linalg.qr(rng.normal(size=(d,d)))
    ev=np.concatenate([rng.uniform(0,3,size=b)*rng.choice([0.1,1,2]), -rng.uniform(0,3,size=d-b)])
    Q=(U*ev)@U.T
    # random rank P (actual rank r)
    rk=np.linalg.matrix_rank(P,tol=1e-9)
    gap=rk-(2*np.trace(P)+4*np.trace(Q)-4*b-np.sum((P+Q)**2))
    worst=min(worst,gap)
print("min gap (should be >=0):",worst)
