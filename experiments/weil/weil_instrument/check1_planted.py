"""Check 1: planted-zero stress test of the rank-trace chain.

Builds G from synthetic zero configurations (on a window [T, 2T), taper eta = 0.1, lam = 1) and
asserts, for every world, the theorems about the matrix:
  (a) P = on-line part is PSD, n+(Q) <= number of off-line pairs        (paper Prop 4.1)
  (b) NEW  = 2 trP + 4 trQ - 4p - ||G||^2        <= # distinct on-line points   (Lemma 3.2)
  (c) NEW1 = same with P1 = simple on-line part  <= s1                           (section 6 regrouping)
  (d) 4 trG - 2N' - ||G||^2                      <= s1  (simple on-line zeros)   (section 6 headline form)
  (e) (4 trG - ||G||^2 - N')/2                   <= s1 + s2 + p (distinct, 5/6 route)
  (f) 2 (trG)^2/||G||^2 - N'                     <= # distinct on-line points    (Theorem 4 count)
Base: the real zeta zeros in I' (T = 1000), plus random worlds on a smaller window (T = 300).
A control (a deliberately broken bound, factor 3 on the trace term) must be violated, so the
assertions can fail.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from zeta_zeros import load_zeros
from weil_matrix import Window, World

z = load_zeros()
t0 = time.time()
TOL = 1e-8
violations = []
table = []


NORM = [None]


def check(w, label, ref=""):
    s = w.stats()
    P_min = np.linalg.eigvalsh(w.P)[0] if len(w.P) else 0.0
    npos = w.positive_index_Q()
    ok = dict(
        P_psd=P_min > -1e-9 * max(1, s["trG"]),
        Q_index=npos <= w.p,
        NEW=s["NEW"] <= s["n_on_dist"] + TOL,
        NEW1=s["NEW1"] <= s["s1"] + TOL,
        simple=s["simple_cert"] <= s["s1"] + TOL,
        distinct=s["distinct_cert"] <= s["s1"] + s["s2"] + s["p"] + TOL,
        old=s["OLD"] <= s["n_on_dist"] + TOL,
    )
    for k, v in ok.items():
        if not v:
            violations.append((label, k))
    table.append((label, s, npos, ref, NORM[0] or s["N"]))
    return s


def pair_every_4th(t, delta0):
    """index%4==0 -> pair at depth delta0; index%4==1 deleted; 2,3 stay on the line (count preserved)."""
    idx = np.arange(len(t))
    keep = idx % 4 != 1
    tt = t[keep]; dd = np.where(idx[keep] % 4 == 0, delta0, 0.0)
    return tt, dd, np.ones(len(tt))


def adversary_lattice(win, delta0, phase=0):
    n_sites = int((win.hi - win.lo) / (2 * np.pi / win.L))
    j = np.arange(n_sites)
    t = win.lo + j * 2 * np.pi / win.L
    pat = (j + phase) % 6
    keep = pat != 5
    t = t[keep]; pat = pat[keep]
    d = np.where(pat == 4, delta0, 0.0)
    return t, d, np.ones(len(t))


def dephased_couples(t, delta0, l):
    out_t, out_d = [], []
    for a in range(0, len(t) - 7, 8):
        run = t[a:a + 8]
        out_t += list(run[:4]); out_d += [0.0] * 4
        c = run[4:].mean()
        out_t += [c - np.pi / (2 * l), c + np.pi / (2 * l)]; out_d += [delta0, delta0]
    return np.array(out_t), np.array(out_d), np.ones(len(out_t))


# ---------------------------------------------------------------- real-zero base, T = 1000
win = Window(1000.0, 1.0, 0.1)
NORM[0] = float(np.sum((z > 1000.0) & (z <= 2000.0)))     # N(I) = 868, the appendix's unit
zin = z[(z >= win.lo) & (z < win.hi)]
zero = np.zeros(len(zin))
check(World(win, zin, zero), "true zeros", "appx +0.612N; n_on 921")
check(World(win, zin, zero, m=np.full(len(zin), 2.0)), "all doubled", "appx -1.548N")
check(World(win, zin, zero, m=np.full(len(zin), 3.0)), "all tripled")
for dl, ref in [(0.001, "appx +0.116N, ton 433.52, b 231"), (0.05, "appx +0.107N"), (0.2, "appx -0.034N"), (0.4, "appx -0.782N")]:
    t, d, m = pair_every_4th(zin, dl)
    check(World(win, t, d, m), f"every 4th -> pair, d={dl}", ref)
for dl, ref in [(0.001, "appx +0.534N, ton 537.95, b 142, n_on 571"), (0.1, "appx +0.517N")]:
    t, d, m = adversary_lattice(win, dl)
    check(World(win, t, d, m), f"adversary lattice, d={dl}", ref)
for dl, ref in [(0.3, "appx ratio 2.463, NEW -0.527N"), (0.6, "appx ratio 4.471, NEW -2.534N")]:
    t, d, m = dephased_couples(zin, dl, win.l)
    check(World(win, t, d, m), f"dephased deep couples, d={dl}", ref)
for dl in [1e-4, 0.05, 0.2, 0.45]:      # every ordinate a pair: N doubles
    check(World(win, zin, np.full(len(zin), dl)), f"every ordinate a pair, d={dl}")
check(World(win, zin, np.full(len(zin), 0.2), m=np.full(len(zin), 2.0)), "every ordinate a double pair, d=0.2")
# on-line zero and pair at the same height; two pairs at one height with depths .05 and .3
t2 = np.concatenate([zin, zin[::5], zin[::5]]); d2 = np.concatenate([zero, np.full(len(zin[::5]), 0.05), np.full(len(zin[::5]), 0.3)])
check(World(win, t2, d2), "pairs at depths .05 and .3 stacked on every 5th zero")
t3 = np.concatenate([zin, zin[::3]]); d3 = np.concatenate([zero, np.full(len(zin[::3]), 0.1)])
check(World(win, t3, d3), "on-line zero plus pair at same height (every 3rd)")

NORM[0] = None
# ---------------------------------------------------------------- lattice worlds near saturation, T = 300
# Sites on the critical lattice 2 pi / L (where the Gabor vectors are nearly orthogonal); each site
# independently empty / simple on-line / double on-line / tight pair.  Certificates are positive and
# close to the truth here, so these worlds actually test the inequality instead of being vacuous.
rng = np.random.default_rng(777)
nlat = 0
for lam in (1.0, 0.8):
    w3 = Window(300.0, lam, 0.1)
    sites = w3.lo + 2 * np.pi / w3.L * np.arange(int((w3.hi - w3.lo) * w3.L / (2 * np.pi)))
    for trial in range(40):
        probs = rng.dirichlet([6, 1, 1, 1 + 3 * (trial % 3)])      # empty, simple, double, pair
        kind = rng.choice(4, len(sites), p=probs)
        t = sites[kind > 0]; k = kind[kind > 0]
        d = np.where(k == 3, rng.choice([1e-4, 1e-3, 0.02]), 0.0)
        m = np.where(k == 2, 2.0, 1.0)
        check(World(w3, t, d, m), f"lattice lam={lam} #{trial} probs{np.round(probs,2)}")
        nlat += 1
NORM[0] = None
# ---------------------------------------------------------------- random worlds, T = 300, lam in {1, .8}
rng = np.random.default_rng(12345)
nrand = 0
for lam in (1.0, 0.8):
    w2 = Window(300.0, lam, 0.1)
    for trial in range(40):
        n = int(rng.integers(150, 330))
        t = rng.uniform(w2.lo, w2.hi, n)
        mode = trial % 4
        d = np.zeros(n); m = np.ones(n)
        if mode >= 1:   # a random fraction off the line, random depths (some very deep, some tiny)
            frac = rng.choice([0.1, 0.25, 0.5, 1.0])
            off = rng.random(n) < frac
            d[off] = np.exp(rng.uniform(np.log(1e-4), np.log(0.5), off.sum()))
        if mode >= 2:   # random multiplicities
            m = rng.choice([1, 1, 2, 3], n).astype(float)
        if mode == 3:   # clustered: duplicate ordinates with jitter
            t = np.concatenate([t, t[:n // 3] + rng.normal(0, 0.02, n // 3)])
            d = np.concatenate([d, d[:n // 3]]); m = np.concatenate([m, m[:n // 3]])
        check(World(w2, t, d, m), f"random lam={lam} #{trial} mode{mode}")
        nrand += 1

# ---------------------------------------------------------------- control: the test can fail
w_true = World(win, zin, zero)
s = w_true.stats()
control_new = 2 * 3 * s["trG"] - s["fro2"]           # broken bound (trace term tripled)
assert control_new > s["n_on_dist"], "control bound should be violated, otherwise the assertions are blind"

# ---------------------------------------------------------------- report
print(f"{'world':<46}{'N':>6}{'trG/N':>7}{'ratio':>7}{'NEW/N':>8}{'s1cert/N':>9}{'n_on/N':>8}{'slack/N':>8} {'n+(Q)':>6}{'p':>5}")
for label, s, npos, ref, N in table:
    print(f"{label:<46}{N:6.0f}{s['trG']/N:7.3f}{s['ratio']:7.3f}{s['NEW']/N:8.3f}{s['simple_cert']/N:9.3f}"
          f"{s['n_on_dist']/N:8.3f}{(s['n_on_dist']-s['NEW'])/N:8.3f} {npos:6d}{s['p']:5d}   {ref}")
worlds = len(table)
mn = min((s["n_on_dist"] - s["NEW"]) for _, s, _, _, _ in table)
lat = [(s["n_on_dist"] - s["NEW"], s) for lab, s, _, _, _ in table if lab.startswith("lattice") and s["NEW"] > 0]
pos_rows = [s for _, s, _, _, _ in table if s["NEW"] > 0]
print(f"\nworlds with a positive certificate: {len(pos_rows)}; of the lattice worlds, {len(lat)} have NEW > 0, "
      f"smallest slack n_on - NEW there {min(a for a, _ in lat):.2f}, largest NEW/n_on {max(s['NEW']/s['n_on_dist'] for _, s in lat):.3f}")
assert len(lat) >= 20 and min(a for a, _ in lat) >= -1e-8
print(f"\nworlds: {worlds} ({nrand} random, {nlat} lattice); violations: {len(violations)}; min slack (n_on - NEW) = {mn:.2f}; control violated as it should")
assert not violations, violations[:5]
print("check1_planted: OK  (%.0f s)" % (time.time() - t0))
