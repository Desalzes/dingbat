"""Ramanujan Machine continued fraction for reciprocal Apery's constant."""
from fractions import Fraction

def forward(n):
    if n < 0: raise ValueError("n must be nonnegative")
    p0,p1,q0,q1=1,1,0,1
    for k in range(1,n+1):
        a=k**3+(k+1)**3
        b=-k**6
        p0,p1=p1,a*p1+b*p0
        q0,q1=q1,a*q1+b*q0
    return Fraction(p1,q1)

def backward(n):
    if n < 0: raise ValueError("n must be nonnegative")
    if n==0:return Fraction(1)
    tail=Fraction(n**3+(n+1)**3)
    for k in range(n-1,0,-1):
        tail=k**3+(k+1)**3+Fraction(-(k+1)**6,tail)
    return 1+Fraction(-1,tail)

def main():
    from decimal import Decimal,localcontext
    with localcontext() as ctx:
        ctx.prec=85
        N=100000
        zeta=sum((Decimal(1)/Decimal(k)**3 for k in range(1,N+1)),Decimal(0))
        target=1/zeta
        for n in (1,2,5,10,20,50,100,200):
            f=forward(n)
            v=Decimal(f.numerator)/Decimal(f.denominator)
            print(n, "convergent=",str(v)[:35], "difference vs partial sum=",abs(v-target))
        print("zeta tail <=",Decimal(1)/(2*Decimal(N)**2))
if __name__=="__main__":main()
