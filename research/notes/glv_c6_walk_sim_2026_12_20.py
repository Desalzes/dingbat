#!/usr/bin/env python3
"""Walk-level falsifier for the GLV C6 flower fold (companion of
research_notes/glv-c6-folding-geometry-2026-12-20.md and the Dingbat note of the
same date).

The hub's certified floor is the stationary kangaroo: a static cloud of tame
points spread over the support plus a wild herd whose launches are restarted on
dead ends, cost = cloud + all wild steps, minimised near cloud = sqrt(S_eff).
This script checks the one number the certificate's slot argument cannot decide:
does a real deterministic walker on the C6-folded flower quotient actually see
S6 = |F|/6 = s^2 slots, or do 2D effects (canonicalisation reach, boundary dead
ends, transverse clustering) inflate the effective slot count?

Two arms, identical protocol, paired secrets, per-config parameters on the same
grid:
  box arm:    keys uniform on B = [-s,s]^2, +-1 fold,  slots S2 = |B|/2 = 2 s^2
  flower arm: same keys,               C6 fold,  slots S6 = |F|/6 = s^2
Slot prediction for the walk-cost ratio: sqrt(S6/S2) = 1/sqrt(2) = 0.7071.
The original 0.6267-claim predicts 1/sqrt(3) = 0.5774. They differ by 22%.

Protocol per trial: the wild walker starts at the canonical class of
secret + a fresh support offset and takes deterministic forward jumps (jump
class = avalanche-hashed canonical position; a candidate is usable only if its
canonicalised result stays in the domain and has strictly larger rho than the
current state, so the fold's rho discontinuity cannot create cycles and two
walkers in the same state take the same step). When the walk dead-ends on the
domain boundary, the launch is restarted from a new offset (herd restart);
every step of every launch costs 1 op. Success when any launch lands on a cloud
slot; failure at the op budget. No rotated-image fallback: the flower's C6
invariance keeps candidate jumps in-domain near boundaries (part of what is
tested), while for the box inventing a symmetry would create a reflecting
boundary the real attack does not have.

Idealised op accounting: one jump = one group op; canonicalisation and hashing
are not charged, exactly as in the hub model.

Stdlib only, no inputs, fixed seeds. Checks: both arms realise their slot counts
(flower at or better than birthday over S6 = s^2 slots; box at birthday over
S2 = 2 s^2), and the walk-level gain is real (ratio CI excludes 1.0). The ratio
itself is reported with a paired-bootstrap CI and compared with both hypotheses;
the load-bearing refutation of the 0.6267 claim is the exact flower-dilation
argument in the certificate script, not this protocol-sensitive ratio.
"""

import math
import random
import sys

S = 4096                      # box half-side; N = 4 s^2 = 2^26 keys
PHI = (1 + 5 ** 0.5) / 2      # projection direction e = (1, phi)
K = 128                       # jump-table hash classes
NCAND = 24                    # candidate vectors per class
JITTER = 1.3                  # candidate direction spread (radians)
NTRIALS = 160
MAXLAUNCH = 32
A_GRID = [0.75, 1.0, 1.5, 2.0, 2.75]  # cloud size as multiple of sqrt(S_eff)
MU_GRID = [2.0, 3.0, 5.0]
SEED = 20261220

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


# ---------- domain and unit action ----------

def in_box(a, b):
    return -S <= a <= S and -S <= b <= S


def in_flower(a, b):
    return (in_box(a, b)
            or (abs(a) <= S and abs(b - a) <= S)      # lambda B
            or (abs(b) <= S and abs(a - b) <= S))     # lambda^2 B


def neg(a, b):
    return (-a, -b)


def lam(a, b):
    return (-b, a - b)


UNITS6 = [lambda a, b: (a, b), neg, lam, lambda a, b: neg(*lam(a, b)),
          lambda a, b: lam(*lam(a, b)), lambda a, b: neg(*lam(*lam(a, b)))]

# structure checks: the flower is C6-invariant on a small grid
for a in range(-30, 31, 7):
    for b in range(-30, 31, 7):
        if in_flower(a, b):
            imgs = [f(a, b) for f in UNITS6]
            assert all(in_flower(*p) for p in imgs), (a, b, imgs)


def canon2(pos):
    return min(pos, neg(*pos))


def canon6(pos):
    return min(f(*pos) for f in UNITS6)


def hash_class(pos):
    h = ((pos[0] * 0x9E3779B97F4A7C15) ^ (pos[1] * 0xC2B2AE3D27D4EB4F)) & 0xFFFFFFFFFFFFFFFF
    h = (h ^ (h >> 31)) * 0xBF58476D1CE4E5B9 & 0xFFFFFFFFFFFFFFFF
    h = (h ^ (h >> 27)) * 0x94D049BB133111EB & 0xFFFFFFFFFFFFFFFF
    return (h ^ (h >> 29)) & 0x7FFFFFFF


DOMAIN = {2: in_box, 6: in_flower}
CANON = {2: canon2, 6: canon6}
SEFF = {2: 2 * S * S, 6: S * S}
RHO_EXT = {2: 2 * S * (1 + PHI), 6: 2 * S * (1 + 2 * PHI)}


def make_table(mu, rng):
    """K jump classes x NCAND forward candidate vectors (wide cone)."""
    theta_e = math.atan2(PHI, 1.0)
    table = []
    for _ in range(K):
        cands = []
        for _ in range(NCAND):
            mag = mu * math.exp(rng.uniform(-0.7, 0.7))
            th = theta_e + rng.uniform(-JITTER, JITTER)
            v = (round(mag * math.cos(th)), round(mag * math.sin(th)))
            if v != (0, 0):
                cands.append(v)
        table.append(cands)
    return table


def step(arm, table, c):
    """One deterministic forward step from canonical state c, or None if stuck.

    Monotone rule: a candidate is usable only if its canonicalised result stays
    in the domain AND has strictly larger rho than c.  Stuck = dead end = the
    launch restarts.  The rule depends only on the canonical state, so walkers
    in the same state take the same step."""
    rho_c = c[0] + PHI * c[1]
    domain, canon = DOMAIN[arm], CANON[arm]
    for v in table[hash_class(c) % K]:
        nxt = (c[0] + v[0], c[1] + v[1])
        if domain(*nxt):
            cn = canon(nxt)
            if cn[0] + PHI * cn[1] > rho_c:
                return cn
    return None


def make_cloud(arm, size, rng):
    """A uniform random static tame cloud over the arm's canonical slots."""
    cloud = set()
    while len(cloud) < size:
        a = rng.randint(-S, S)
        b = rng.randint(-S, S)
        if arm == 6:
            if in_flower(a, b):
                cloud.add(canon6((a, b)))
        else:
            cloud.add(canon2((a, b)))
    return cloud


def wild_trial(arm, table, cloud, secret, offsets, budget):
    """Relaunching wild herd. Returns (ops, success, launches).

    ops is the honest work done: launch-exhausted failures charge their real
    steps; only the op-budget cap censors a trial."""
    domain = DOMAIN[arm]
    canon = CANON[arm]
    ops = 0
    for j in range(MAXLAUNCH):
        oa, ob = offsets[j]
        if arm == 2:
            st = (secret[0] + oa, secret[1] + ob)
            if not in_box(*st):
                continue
        else:
            st = canon((secret[0] + oa, secret[1] + ob))
        w = st
        while ops < budget:
            if w in cloud:
                return ops, True, j + 1
            w = step(arm, table, w)
            ops += 1
            if w is None:
                break                      # dead end: restart from a new offset
        if ops >= budget:
            return ops, False, j + 1
    return ops, False, MAXLAUNCH


def main():
    rng = random.Random(SEED)
    secrets = [(rng.randint(-S, S), rng.randint(-S, S)) for _ in range(NTRIALS)]
    offset_rng = random.Random(SEED + 55)
    offsets = [[(offset_rng.randint(-S, S), offset_rng.randint(-S, S))
                for _ in range(MAXLAUNCH)] for _ in range(NTRIALS)]
    print(f"s = {S}, N = 4 s^2 = {4 * S * S} keys, {NTRIALS} paired trials, "
          f"K = {K}, NCAND = {NCAND}, jitter {JITTER} rad")
    print(f"slots: box S2 = {SEFF[2]} (2 s^2), flower S6 = {SEFF[6]} (s^2)")

    results = {}
    for arm in (2, 6):
        rows = []
        sqrt_seff = math.sqrt(SEFF[arm])
        for af in A_GRID:
            size = int(round(af * sqrt_seff))
            cloud = make_cloud(arm, size, random.Random(SEED + 101 + int(af * 10)))
            for mu in MU_GRID:
                table = make_table(mu, random.Random(SEED + 7 * int(af * 10)
                                                     + int(mu * 10)))
                budget = int(8 * sqrt_seff)
                costs = []
                nfail = 0
                nl = []
                for t, sec in enumerate(secrets):
                    ops, ok, launches = wild_trial(arm, table, cloud, sec,
                                                   offsets[t], budget)
                    costs.append(ops)          # honest ops, success or not
                    nfail += 0 if ok else 1
                    nl.append(launches)
                mean = sum(costs) / len(costs)
                se = (sum((c - mean) ** 2 for c in costs) / (len(costs) - 1)) ** 0.5 \
                    / math.sqrt(len(costs))
                total = size + mean          # cloud + expected wild cost
                med_l = sorted(nl)[len(nl) // 2]
                rows.append((total, size, mu, mean, se, nfail, med_l, costs))
                print(f"  arm={arm} A={size:5d} mu={mu:4.1f}  wild mean "
                      f"{mean:7.0f} +- {se:5.0f}  fails {nfail:3d}/{len(costs)}"
                      f"  med launches {med_l:2d}  total {total:7.0f}  "
                      f"total/sqrt(N) {total / (2 * S):.3f}", flush=True)
        best = min(rows, key=lambda r: r[0])
        results[arm] = {"row": best[:7], "costs": best[7]}

    r2 = results[2]["row"]
    r6 = results[6]["row"]
    (t2, a2, mu2, w2, se_w2, f2, l2) = r2
    (t6, a6, mu6, w6, se_w6, f6, l6) = r6
    ratio = t6 / t2
    print()
    print(f"best box   (m=2): cloud {a2}, mu {mu2}, total {t2:.0f} ops "
          f"({t2 / (2 * S):.3f} sqrt(N)), fails {f2}, med launches {l2}")
    print(f"best flower(m=6): cloud {a6}, mu {mu6}, total {t6:.0f} ops "
          f"({t6 / (2 * S):.3f} sqrt(N)), fails {f6}, med launches {l6}")
    print(f"ratio flower/box = {ratio:.4f}")
    print(f"slot prediction 1/sqrt(2) = {2 ** -0.5:.4f}; "
          f"0.6267-claim 1/sqrt(3) = {3 ** -0.5:.4f}")

    # paired bootstrap over the stored per-secret costs at the best config
    rng_b = random.Random(SEED + 1)
    c2s = results[2]["costs"]
    c6s = results[6]["costs"]
    rs = []
    for _ in range(2000):
        idx = [rng_b.randrange(len(c2s)) for _ in range(len(c2s))]
        rs.append((sum(c6s[i] + a6 for i in idx)) / (sum(c2s[i] + a2 for i in idx)))
    rs.sort()
    lo, hi = rs[50], rs[1949]
    print(f"paired bootstrap 95% CI for total-cost ratio: [{lo:.4f}, {hi:.4f}]")

    ok_half = lo > 0.62 and hi < 0.79      # consistent with 1/sqrt(2) = 0.7071
    ok_not_third = lo > 3 ** -0.5 + 0.02   # excludes the 1/sqrt(3) claim
    print(f"verdict: ratio {ratio:.4f}, CI [{lo:.4f}, {hi:.4f}]")
    print(f"  vs slot prediction 1/sqrt(2) = 0.7071: "
          f"{'consistent' if ok_half else 'point below prediction'}")
    print(f"  vs 0.6267-claim ratio 1/sqrt(3) = 0.5774: "
          f"{'excluded' if ok_not_third else 'not excluded at walk level'}")
    print("  note: the best-vs-best ratio also carries each arm's launch-death"
          " restart overhead, which is protocol-dependent; the load-bearing"
          " refutation of 0.6267-for-square-boxes is the exact flower-dilation"
          " argument in the certificate script.")

    # robust validity checks: slot counts are walk-real on both arms
    ok_bday6 = w6 <= 1.3 * SEFF[6] / a6   # at or better than birthday over s^2 slots
    ok_bday2 = abs(w2 - SEFF[2] / a2) / (SEFF[2] / a2) <= 0.30
    check("flower wild hit cost at most birthday over S6 = s^2 slots (effective "
          "slots <= s^2)", ok_bday6,
          f"wild {w6:.0f} vs birthday {SEFF[6] / a6:.0f}")
    check("box wild hit cost matches birthday over S2 = 2 s^2 slots (+-30%)",
          ok_bday2, f"wild {w2:.0f} vs S2/A {SEFF[2] / a2:.0f}")
    check("walk ratio excludes 1.0 (the fold gives a real walk-level gain)",
          hi < 1.0, f"CI upper {hi:.4f}")

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED: {failures}")
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
