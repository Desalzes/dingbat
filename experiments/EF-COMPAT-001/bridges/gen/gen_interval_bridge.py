#!/usr/bin/env python3
"""Generate the per-bracket data lemmas of bridges/IntervalBridgeData.lean.

Untrusted helper: it only proposes rational constants. Every constant is re-checked by the Lean
kernel (certify_bound (trust := kernel) and linarith), so a wrong constant makes Lean fail, never
silently pass.
"""
import sys
from fractions import Fraction as F
from math import floor, pi

LO = [F(1413,100),F(2102,100),F(2501,100),F(3042,100),F(3293,100),F(3758,100),F(4091,100),F(4332,100),F(4800,100),F(4977,100),F(5297,100),F(5644,100),F(5934,100),F(6083,100),F(6511,100),F(67075,1000),F(6954,100),F(7206,100),F(7570,100),F(7714,100),F(7933,100),F(8291,100),F(8473,100),F(8742,100),F(8880,100),F(9249,100),F(9465,100),F(95865,1000),F(9883,100)]
HI = [F(707,50),F(2103,100),F(2502,100),F(3043,100),F(3294,100),F(3759,100),F(4092,100),F(4333,100),F(4801,100),F(4978,100),F(5298,100),F(5645,100),F(5935,100),F(6084,100),F(6512,100),F(67085,1000),F(6955,100),F(7207,100),F(7571,100),F(7715,100),F(7934,100),F(8292,100),F(8474,100),F(8743,100),F(8881,100),F(9250,100),F(9466,100),F(95875,1000),F(9884,100)]
A = F(4,5)
# Endpoints exactly as written in OrdinateIntervals.lean (so that `exact` unifies syntactically).
RAW_LO = ["1413 / 100","2102 / 100","2501 / 100","3042 / 100","3293 / 100","3758 / 100","4091 / 100","4332 / 100","4800 / 100","4977 / 100","5297 / 100","5644 / 100","5934 / 100","6083 / 100","6511 / 100","67075 / 1000","6954 / 100","7206 / 100","7570 / 100","7714 / 100","7933 / 100","8291 / 100","8473 / 100","8742 / 100","8880 / 100","9249 / 100","9465 / 100","95865 / 1000","9883 / 100"]
RAW_HI = ["707 / 50","2103 / 100","2502 / 100","3043 / 100","3294 / 100","3759 / 100","4092 / 100","4333 / 100","4801 / 100","4978 / 100","5298 / 100","5645 / 100","5935 / 100","6084 / 100","6512 / 100","67085 / 1000","6955 / 100","7207 / 100","7571 / 100","7715 / 100","7934 / 100","8292 / 100","8474 / 100","8743 / 100","8881 / 100","9250 / 100","9466 / 100","95875 / 1000","9884 / 100"]
PL, PH = F(3141592,10**6), F(3141593,10**6)   # Mathlib Real.pi_gt_d6 / pi_lt_d6

def ceil_to(x, d):  # round up to multiple of 1/d
    return F(-((-x.numerator * d) // x.denominator), d)
def floor_to(x, d):
    return F((x.numerator * d) // x.denominator, d)

def cos_sin(y, terms=60):
    """exact-rational Taylor sums for y in [0, 4]; remainder < 1e-30."""
    c = F(0); s = F(0); term = F(1)
    for n in range(terms):
        if n % 2 == 0:
            c += term * (-1) ** (n // 2)
        else:
            s += term * (-1) ** (n // 2)
        term = term * y / (n + 1)
    return c, s

def lit(q):
    """Lean real literal for a Fraction."""
    if q.denominator == 1:
        return f"({q.numerator} : ℝ)" if q >= 0 else f"(-{-q.numerator} : ℝ)"
    return f"({q.numerator} / {q.denominator} : ℝ)" if q >= 0 else f"(-{-q.numerator} / {q.denominator} : ℝ)"

def ilit(q):
    return lit(q)

def finv(x): return x

def interval_expr(tlo, thi, c, s):
    """naive interval evaluation of 96a((x^3-15x)c + (15-6x^2)s)/x^7, x = a t (all positive)."""
    xl, xh = A * tlo, A * thi
    P = (xl**3 - 15 * xh, xh**3 - 15 * xl)            # x^3 - 15 x (naive)
    Q = (15 - 6 * xh**2, 15 - 6 * xl**2)              # 15 - 6 x^2
    def mul(I, J):
        v = [I[0]*J[0], I[0]*J[1], I[1]*J[0], I[1]*J[1]]
        return (min(v), max(v))
    num = mul(P, (c, c)); num2 = mul(Q, (s, s))
    n = (num[0] + num2[0], num[1] + num2[1])
    den = (xl**7, xh**7)
    v = [n[0]/den[0], n[0]/den[1], n[1]/den[0], n[1]/den[1]]
    return (96 * A * min(v), 96 * A * max(v))

def plan(k, lo=None, hi=None):
    lo = LO[k] if lo is None else lo
    hi = HI[k] if hi is None else hi
    xl, xh = A * lo, A * hi
    xm = float((xl + xh) / 2)
    m = round(xm / (2 * pi))
    w = xm - 2 * pi * m
    pos = w >= 0
    y0 = floor_to(F(abs(w)), 10**5)       # rational anchor, |x - 2 pi m| near y0
    # range of v = x - 2 pi m - y0 (pos) or 2 pi m - x - y0 (neg) over t in [lo,hi], pi in [PL,PH]
    if pos:
        vlo, vhi = xl - 2 * m * PH - y0, xh - 2 * m * PL - y0
    else:
        vlo, vhi = 2 * m * PL - xh - y0, 2 * m * PH - xl - y0
    r = ceil_to(max(abs(vlo), abs(vhi)), 10**7)
    cy, sy = cos_sin(y0)
    marg = F(1, 10**12)
    cyl, cyu = floor_to(cy - marg, 10**12), ceil_to(cy + marg, 10**12)
    syl, syu = floor_to(sy - marg, 10**12), ceil_to(sy + marg, 10**12)
    # cos x in [cyl - r, cyu + r]; sin x in [syl - r, syu + r] (pos) or [-syu - r, -syl + r] (neg)
    c1, c2 = cyl - r, cyu + r
    if pos: s1, s2 = syl - r, syu + r
    else:   s1, s2 = -syu - r, -syl + r
    # upper bound uses (c2, s1); lower bound uses (c1, s2)
    uhi = interval_expr(lo, hi, c2, s1)[1]
    llo = interval_expr(lo, hi, c1, s2)[0]
    U = ceil_to(uhi + abs(uhi) / 100, 10**13)
    L = floor_to(llo - abs(llo) / 100, 10**13)
    return dict(k=k, lo=lo, hi=hi, m=m, pos=pos, y0=y0, r=r, cyl=cyl, cyu=cyu, syl=syl, syu=syu,
                c1=c1, c2=c2, s1=s1, s2=s2, U=U, L=L)

def expr(c, s):
    return (f"96 * (4/5) * ((((4/5) * t) ^ 3 - 15 * ((4/5) * t)) * {lit(c)} +\n"
            f"      (15 - 6 * ((4/5) * t) ^ 2) * {lit(s)}) / ((4/5) * t) ^ 7")

def emit(p, K):
    k = p['k']
    out = []
    Y = lit(p['y0'])
    for nm, stmt in [("cu", f"Real.cos y ≤ {lit(p['cyu'])}"), ("cl", f"{lit(p['cyl'])} ≤ Real.cos y"),
                     ("su", f"Real.sin y ≤ {lit(p['syu'])}"), ("sl", f"{lit(p['syl'])} ≤ Real.sin y")]:
        out.append(f"theorem pt_{nm}_{K} : ∀ y ∈ Set.Icc {Y} {Y}, {stmt} := by\n  certify_bound (trust := kernel)\n")
    out.append(f"theorem ru_{K} : ∀ t ∈ Set.Icc ({lit(p['lo'])}) ({lit(p['hi'])}),\n    {expr(p['c2'], p['s1'])} ≤ {lit(p['U'])} := by\n  certify_bound (trust := kernel)\n")
    out.append(f"theorem rl_{K} : ∀ t ∈ Set.Icc ({lit(p['lo'])}) ({lit(p['hi'])}),\n    {lit(p['L'])} ≤ {expr(p['c1'], p['s2'])} := by\n  certify_bound (trust := kernel)\n")
    # assembly
    tp = "trig_pos" if p['pos'] else "trig_neg"
    sgn_s = ("syl", "syu")
    if p['pos']:
        hs_lo = "by linarith [hs.1, hsl]"   # placeholder, built below
    pm = f"{p['m']}"
    if p['pos']:
        absexpr = f"|4/5*t - (({pm}:ℕ):ℝ) * (2 * Real.pi) - {Y}|"
        sin_lo = f"by linarith [hs.1, hsl]"
        sin_hi = f"by linarith [hs.2, hsu]"
    else:
        absexpr = f"|(({pm}:ℕ):ℝ) * (2 * Real.pi) - 4/5*t - {Y}|"
        # neg: |sin x + sin y| <= r  =>  -syu - r <= sin x <= -syl + r
        sin_lo = f"by linarith [hs.1, hsu]"
        sin_hi = f"by linarith [hs.2, hsl]"
    out.append(f"""theorem hbp_{K} : ∀ t ∈ Set.Icc ({lit(p['lo'])}) ({lit(p['hi'])}),
    {lit(p['L'])} ≤ hClosed (4/5) t ∧ hClosed (4/5) t ≤ {lit(p['U'])} := by
  intro t ht
  have hx : (4 : ℝ) ≤ 4/5*t := by linarith [ht.1]
  have h1 : (3141592 / 1000000 : ℝ) < Real.pi := by
    have := Real.pi_gt_d6; norm_num at this ⊢; linarith
  have h2 : Real.pi < (3141593 / 1000000 : ℝ) := by
    have := Real.pi_lt_d6; norm_num at this ⊢; linarith
  have hr : {absexpr} ≤ {lit(p['r'])} := by
    rw [abs_le]; push_cast; constructor <;> linarith [ht.1, ht.2]
  obtain ⟨hc, hs⟩ := {tp} (4/5*t) {pm} {Y} {lit(p['r'])} hr
  rw [abs_le] at hc hs
  have hcu := pt_cu_{K} {Y} ⟨le_rfl, le_rfl⟩
  have hcl := pt_cl_{K} {Y} ⟨le_rfl, le_rfl⟩
  have hsu := pt_su_{K} {Y} ⟨le_rfl, le_rfl⟩
  have hsl := pt_sl_{K} {Y} ⟨le_rfl, le_rfl⟩
  have key := hClosed_enclose (t := t) (c1 := {lit(p['c1'])}) (c2 := {lit(p['c2'])})
    (s1 := {lit(p['s1'])}) (s2 := {lit(p['s2'])}) hx (by linarith [hc.1, hcl])
    (by linarith [hc.2, hcu]) ({sin_lo}) ({sin_hi})
  exact ⟨le_trans (rl_{K} t ht) key.1, le_trans key.2 (ru_{K} t ht)⟩
""")
    return "\n".join(out)

NPIECES = {0: 8, 1: 4, 2: 2, 3: 2, 4: 2}

def pieces(k):
    n = NPIECES.get(k, 1)
    lo, hi = LO[k], HI[k]
    es = [lo + (hi - lo) * j / n for j in range(n + 1)]
    return [plan(k, es[j], es[j + 1]) for j in range(n)], es

def emit_bracket(k):
    ps, es = pieces(k)
    n = len(ps)
    out = [emit(p, f"{k:02d}_{j}") for j, p in enumerate(ps)]
    L = min(p['L'] for p in ps); U = max(p['U'] for p in ps)
    K = f"{k:02d}"
    body = []
    def go(j, ind):
        pad = "  " * ind
        if j == n - 1:
            body.append(f"{pad}have hh := hbp_{K}_{j} t ⟨by linarith [ht.1], by linarith [ht.2]⟩")
            body.append(f"{pad}exact ⟨by linarith [hh.1], by linarith [hh.2]⟩")
        else:
            body.append(f"{pad}by_cases hj{j} : t ≤ {lit(es[j+1])}")
            body.append(f"{pad}· have hh := hbp_{K}_{j} t ⟨by linarith [ht.1], hj{j}⟩")
            body.append(f"{pad}  exact ⟨by linarith [hh.1], by linarith [hh.2]⟩")
            body.append(f"{pad}· have hj{j}' := not_le.mp hj{j}")
            go(j + 1, ind + 1)
    go(0, 1)
    # nested structure: later pieces need lower bound es[j]; use hj'
    out.append(f"""theorem hb_{K} : ∀ t ∈ Set.Icc (({RAW_LO[k]} : ℝ)) (({RAW_HI[k]} : ℝ)),
    {lit(L)} ≤ hClosed (4/5) t ∧ hClosed (4/5) t ≤ {lit(U)} := by
  intro t ht
""" + "\n".join(body) + "\n")
    return "\n".join(out), L, U

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--summary":
        tl = tu = F(0)
        for k in range(29):
            ps, es = pieces(k)
            L = min(p['L'] for p in ps); U = max(p['U'] for p in ps)
            tl += L; tu += U
            print(k, len(ps), float(L), float(U), float(U - L))
        print("sum 2L", float(2*tl), "2U", float(2*tu))
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "--vectors":
        Ls = []; Us = []
        for k in range(29):
            ps, es = pieces(k)
            Ls.append(min(p['L'] for p in ps)); Us.append(max(p['U'] for p in ps))
        print("/-- Lower enclosure constants `L_k` (generated). -/")
        print("def Ls : Fin 29 → ℝ :=\n  ![" + ",\n    ".join(lit(x) for x in Ls) + "]\n")
        print("/-- Upper enclosure constants `U_k` (generated). -/")
        print("def Us : Fin 29 → ℝ :=\n  ![" + ",\n    ".join(lit(x) for x in Us) + "]\n")
        print("theorem hbracket_all : ∀ (k : Fin 29), ∀ t ∈ bracket k,\n    Ls k ≤ hClosed (4/5) t ∧ hClosed (4/5) t ≤ Us k := by")
        print("  intro k t ht")
        print("  have htc : t ∈ Set.Icc (lo k) (hi k) := ⟨ht.1.le, ht.2.le⟩")
        print("  fin_cases k")
        for k in range(29):
            print(f"  · exact hb_{k:02d} t htc")
        print("\n-- sums (exact rationals): L = " + str(sum(Ls)) + " ; U = " + str(sum(Us)))
        print("-- as decimals: L = %.9f ; U = %.9f" % (float(sum(Ls)), float(sum(Us))))
        sys.exit(0)
    sel = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else range(29)
    Ls = []; Us = []
    texts = []
    for k in sel:
        t, L, U = emit_bracket(k)
        texts.append(t); Ls.append(L); Us.append(U)
    print("\n".join(texts))
