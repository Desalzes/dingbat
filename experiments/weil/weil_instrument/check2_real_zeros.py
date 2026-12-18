"""Check 2: the compressed matrix on the real zeta zeros (own Euler-Maclaurin zero finder).

For each window [T, 2T) builds G from the zeros in I' = [T - sqrt T, 2T + sqrt T) and reports
trace/N, ||G||^2/trace and the certificates, next to the appendix's table (A p.75, T = 1000)
and the law ||G||^2/tr G -> 1/lam + lam/3 (taper eta -> 0).
Usage: python3 -I check2_real_zeros.py [--quick]
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from zeta_zeros import load_zeros, validate
from weil_matrix import Window, World

quick = "--quick" in sys.argv
z = load_zeros()
err, worst = validate(z)
print(f"zeros: {len(z)} up to {z[-1]:.2f}; first-ten error {err:.1e}; max |N(T)-theta/pi-1| {worst:.2f}")

# appendix table, T = 1000, N(I) = 868: (lam, eta) -> (tr A, ||A||^2, ||A||^2/tr A, NEW/N, OLD/N)
APPX = {(1.0, 0.1): (867.42, 1203.26, 1.387, 0.612, 0.380),
        (0.9, 0.1): (868.13, 1288.83, 1.485, 0.515, 0.286),
        (1.0, 0.05): (867.42, 1184.95, 1.366, 0.634, 0.402)}
# appendix, T = 2000: "(2CG - N(I'))/N of +.402 and +.424 at lam = 1, eta = 0.1 and 0.05" (A p.66)
APPX2000 = {(1.0, 0.1): 0.402, (1.0, 0.05): 0.424}

heights = [400.0, 1000.0] if quick else [400.0, 1000.0, 2000.0, 4000.0]
rows = []
t0 = time.time()
for T in heights:
    if z[-1] < 2 * T + np.sqrt(T) + 5:
        print(f"T={T}: zeros file stops at {z[-1]:.1f}, skipped"); continue
    N_I = int(np.sum((z > T) & (z <= 2 * T)))
    for lam, eta in [(1.0, 0.1), (0.9, 0.1), (1.0, 0.05)]:
        win = Window(T, lam, eta)
        w = World(win, z, np.zeros(len(z)), name="true")
        s = w.stats()
        # zero-side laws and the theorems about the matrix
        assert abs(s["trG"] / N_I - 1) < 0.06, "tr G should be about N(I) (edge loss from I' only)"
        law = 1 / lam + lam / 3
        assert abs(s["ratio"] / law - 1) < 0.16, (T, lam, eta, s["ratio"], law)
        assert s["NEW"] <= s["n_on_dist"] + 1e-9
        assert s["simple_cert"] <= s["s1"] + 1e-9
        assert s["distinct_cert"] <= s["s1"] + s["s2"] + s["p"] + 1e-9
        assert s["OLD"] <= s["n_on_dist"] + 1e-9
        assert w.positive_index_Q() == 0          # all zeros on the line: Q = 0
        rows.append((T, lam, eta, win.d, N_I, s, law))
print()
print(f"{'T':>6} {'lam':>4} {'eta':>5} {'d':>5} {'N(I)':>5} {'N(Ip)':>6} {'trG':>9} {'||G||2':>9} {'ratio':>6} {'law':>6} {'NEW/N':>7} {'OLD/N':>7} {'dist/N':>7}")
for T, lam, eta, d, N_I, s, law in rows:
    print(f"{T:6.0f} {lam:4.2f} {eta:5.2f} {d:5d} {N_I:5d} {s['N']:6.0f} {s['trG']:9.2f} {s['fro2']:9.2f} "
          f"{s['ratio']:6.3f} {law:6.3f} {s['NEW']/N_I:7.3f} {s['OLD']/N_I:7.3f} {s['distinct_cert']/N_I:7.3f}")
print("\nNEW = 2 tr G - ||G||^2 (Lemma 3.2 on an all-on-line world); OLD = 2(tr G)^2/||G||^2 - N' (Theorem 4 count);")
print("dist = (4 tr G - ||G||^2 - N')/2 (the paper's route to 5/6, with N' the zeros of I' counted with multiplicity).")
print("\nAgainst the appendix (T=1000):")
for (lam, eta), (trA, fro, ratio, new, old) in APPX.items():
    for T, l_, e_, d, N_I, s, law in rows:
        if T == 1000.0 and (l_, e_) == (lam, eta):
            print(f" lam={lam} eta={eta}: d {d} (appx {806 if lam==1 else 726}), N(I) {N_I} (868), N' {s['N']:.0f} (921)")
            print(f"   trA   mine {s['trG']:.2f}  appx {trA}   diff {s['trG']-trA:+.2f}")
            print(f"   ||A|| mine {s['fro2']:.2f}  appx {fro}   diff {s['fro2']-fro:+.2f}")
            print(f"   ratio mine {s['ratio']:.3f}  appx {ratio}")
            print(f"   NEW/N mine {s['NEW']/N_I:+.3f}  appx {new:+.3f};  OLD/N mine {s['OLD']/N_I:+.3f} appx {old:+.3f}")
            assert abs(s['trG'] - trA) < 1.0 and abs(s['fro2'] - fro) < 0.01 * fro, "does not reproduce appendix row"
print("\nAgainst the appendix (T=2000, OLD/N):")
for (lam, eta), ref in APPX2000.items():
    for T, l_, e_, d, N_I, s, law in rows:
        if T == 2000.0 and (l_, e_) == (lam, eta):
            print(f" lam={lam} eta={eta}: OLD/N mine {s['OLD']/N_I:+.3f}  appx {ref:+.3f}")
print("\ncheck2_real_zeros: OK  (%.0f s)" % (time.time() - t0))
