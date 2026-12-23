#!/usr/bin/env python3
"""
Phase 1 BSD Full Leading-Term Verification Harness.

Computes both sides of the full Birch and Swinnerton-Dyer leading-term formula:

    L^(r)(E, 1) / r!  ==  (Omega_E * R_E * |Sha(E/Q)| * prod_p c_p) / |E(Q)_tors|^2

from first principles to >= 30 decimal digits (working precision: 50 decimal digits)
on the benchmark suite:
    11a1   (N=11,   r=0, |Sha|=1, |tors|=5)
    37a1   (N=37,   r=1, |Sha|=1, |tors|=1)
    389a1  (N=389,  r=2, |Sha|=1, |tors|=1)
    5077a1 (N=5077, r=3, |Sha|=1, |tors|=1)
    571a1  (N=571,  r=0, |Sha|=4, |tors|=1)
    681b1  (N=681,  r=0, |Sha|=9, |tors|=4)

Every invariant is computed explicitly from the minimal Weierstrass equation:
  - Discriminant, c4, c6, bad primes, bad-prime a_p and Tamagawa numbers c_p
    (via mod-p singular point / tangent cone analysis for multiplicative reduction)
  - Good-prime traces a_p via exact Legendre-symbol point counts over F_p and
    Dirichlet coefficients a_n via Euler factors + multiplicativity
  - Torsion subgroup E(Q)_tors via injective odd-prime reduction gcd bound +
    exact integer Nagell-Lutz search when bound > 1
  - Real period Omega_E = c_inf * omega_1 via Gauss AGM to 50 digits
  - Neron-Tate canonical height pairing <P, Q> and regulator R_E via
    Silverman's (1988) two-chart Tate series (archimedean) + local bad-prime
    corrections (non-archimedean), Cremona/LMFDB normalization
  - Lower-derivative vanishing checks L^(k)(E, 1) = 0 for 0 <= k < r with
    k == r (mod 2), plus L^(r)(E, 1)/r! via the modular functional equation
    and inverse Mellin transform G_r(x) (exp, E_1, Meijer G).
"""

from fractions import Fraction
import math
import time
import mpmath as mp


class EllipticCurveQ:
    """Minimal Weierstrass model y^2 + a1*x*y + a3*y = x^3 + a2*x^2 + a4*x + a6 over Q."""

    def __init__(self, label, coeffs, conductor, expected_rank, expected_sha, generators=None):
        self.label = label
        self.a1, self.a2, self.a3, self.a4, self.a6 = coeffs
        self.N = conductor
        self.expected_rank = expected_rank
        self.expected_sha = expected_sha
        self.generators = generators or []

        a1, a2, a3, a4, a6 = coeffs
        self.b2 = a1 * a1 + 4 * a2
        self.b4 = 2 * a4 + a1 * a3
        self.b6 = a3 * a3 + 4 * a6
        self.b8 = (
            a1 * a1 * a6
            + 4 * a2 * a6
            - a1 * a3 * a4
            + a2 * a3 * a3
            - a4 * a4
        )
        self.c4 = self.b2 * self.b2 - 24 * self.b4
        self.c6 = -(self.b2 ** 3) + 36 * self.b2 * self.b4 - 216 * self.b6
        self.disc = (
            -(self.b2 ** 2) * self.b8
            - 8 * (self.b4 ** 3)
            - 27 * (self.b6 ** 2)
            + 9 * self.b2 * self.b4 * self.b6
        )

    def is_on_curve(self, P):
        if P is None:
            return True
        x, y = Fraction(P[0]), Fraction(P[1])
        lhs = y * y + self.a1 * x * y + self.a3 * y
        rhs = x * x * x + self.a2 * x * x + self.a4 * x + self.a6
        return lhs == rhs

    def neg(self, P):
        if P is None:
            return None
        x, y = P
        return (x, -y - self.a1 * x - self.a3)

    def add(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        x1, y1 = Fraction(P[0]), Fraction(P[1])
        x2, y2 = Fraction(Q[0]), Fraction(Q[1])
        if x1 == x2:
            if y1 + y2 + self.a1 * x1 + self.a3 == 0:
                return None
            num = 3 * x1 * x1 + 2 * self.a2 * x1 + self.a4 - self.a1 * y1
            den = 2 * y1 + self.a1 * x1 + self.a3
        else:
            num = y2 - y1
            den = x2 - x1
        lam = num / den
        nu = y1 - lam * x1
        x3 = lam * lam + self.a1 * lam - self.a2 - x1 - x2
        y3 = -(lam + self.a1) * x3 - nu - self.a3
        return (x3, y3)

    def mul(self, k, P):
        if k == 0 or P is None:
            return None
        if k < 0:
            P = self.neg(P)
            k = -k
        res = None
        acc = (Fraction(P[0]), Fraction(P[1]))
        while k > 0:
            if k & 1:
                res = self.add(res, acc)
            acc = self.add(acc, acc)
            k >>= 1
        return res

    # --- Point counting mod p & local reduction ---
    @staticmethod
    def _v_p(n, p):
        if n == 0:
            return 10**9
        v = 0
        n = abs(n)
        while n % p == 0:
            n //= p
            v += 1
        return v

    def bad_primes(self):
        """Prime divisors of the minimal discriminant."""
        n = abs(self.disc)
        primes = []
        d = 2
        while d * d <= n:
            if n % d == 0:
                primes.append(d)
                while n % d == 0:
                    n //= d
            d += 1 if d == 2 else 2
        if n > 1:
            primes.append(n)
        return primes

    def bad_prime_data(self, p):
        """
        Compute (a_p, c_p, reduction_type) for a bad prime p | disc.
        Handles multiplicative reduction (p nmid c4) via tangent-cone splitting.
        """
        v_disc = self._v_p(self.disc, p)
        v_c4 = self._v_p(self.c4, p)
        if v_disc == 0:
            raise ValueError(f"p={p} is a prime of good reduction")
        if v_c4 == 0:
            a1 = self.a1 % p
            a2 = self.a2 % p
            a3 = self.a3 % p
            a4 = self.a4 % p
            a6 = self.a6 % p
            xs = None
            for x in range(p):
                for y in range(p):
                    f = (y * y + a1 * x * y + a3 * y - x * x * x - a2 * x * x - a4 * x - a6) % p
                    if f != 0:
                        continue
                    fx = (a1 * y - 3 * x * x - 2 * a2 * x - a4) % p
                    fy = (2 * y + a1 * x + a3) % p
                    if fx == 0 and fy == 0:
                        xs = x
                        break
                if xs is not None:
                    break
            assert xs is not None, f"Singular point not found mod {p}"
            if p == 2:
                A, B, C = 1, a1 % 2, (-(3 * xs + a2)) % 2
                split = any((A * t * t + B * t + C) % 2 == 0 for t in (0, 1))
            else:
                D_tan = (a1 * a1 + 4 * (3 * xs + a2)) % p
                split = pow(D_tan, (p - 1) // 2, p) == 1
            if split:
                return (1, v_disc, f"I_{v_disc} (split mult)")
            cp = 2 if (v_disc % 2 == 0) else 1
            return (-1, cp, f"I_{v_disc} (non-split mult)")
        raise NotImplementedError(f"Additive reduction at p={p} (v_c4={v_c4})")

    def count_points_mod_p(self, p):
        """Exact #E(F_p) for good prime p using Legendre symbol table (p > 2) or direct (p = 2)."""
        if p == 2:
            a1, a2, a3, a4, a6 = (
                self.a1 % 2, self.a2 % 2, self.a3 % 2, self.a4 % 2, self.a6 % 2
            )
            cnt = 1
            for x in (0, 1):
                for y in (0, 1):
                    if (y * y + a1 * x * y + a3 * y - x * x * x - a2 * x * x - a4 * x - a6) % 2 == 0:
                        cnt += 1
            return cnt
        b2 = self.b2 % p
        b4_2 = (2 * self.b4) % p
        b6 = self.b6 % p
        leg = [-1] * p
        leg[0] = 0
        for r in range(1, (p + 1) // 2):
            leg[(r * r) % p] = 1
        s = 0
        for x in range(p):
            val = (((4 * x + b2) * x + b4_2) * x + b6) % p
            s += leg[val]
        return p + 1 + s

    def tamagawa_and_bad_ap(self):
        info = {}
        prod_cp = 1
        for p in self.bad_primes():
            ap, cp, rtype = self.bad_prime_data(p)
            info[p] = (ap, cp, rtype)
            prod_cp *= cp
        return info, prod_cp

    def dirichlet_coefficients(self, M):
        """Compute a_1, ..., a_M via Euler factors and multiplicativity."""
        is_prime = [True] * (M + 1)
        is_prime[0] = is_prime[1] = False
        for i in range(2, int(M ** 0.5) + 1):
            if is_prime[i]:
                for j in range(i * i, M + 1, i):
                    is_prime[j] = False
        primes = [p for p in range(2, M + 1) if is_prime[p]]

        bad_info, _ = self.tamagawa_and_bad_ap()
        a = [0] * (M + 1)
        a[1] = 1

        for p in primes:
            if p in bad_info:
                ap = bad_info[p][0]
                is_bad = True
            else:
                ap = p + 1 - self.count_points_mod_p(p)
                is_bad = False
            a[p] = ap
            pk_prev = 1
            pk = p
            while pk * p <= M:
                pk_next = pk * p
                if is_bad:
                    a[pk_next] = ap * a[pk]
                else:
                    a[pk_next] = ap * a[pk] - p * a[pk_prev]
                pk_prev = pk
                pk = pk_next

        spf = list(range(M + 1))
        for i in range(2, int(M ** 0.5) + 1):
            if spf[i] == i:
                for j in range(i * i, M + 1, i):
                    if spf[j] == j:
                        spf[j] = i
        for n in range(2, M + 1):
            if a[n] != 0 or is_prime[n]:
                continue
            p = spf[n]
            m = n
            pk = 1
            while m % p == 0:
                m //= p
                pk *= p
            if m > 1:
                a[n] = a[pk] * a[m]
        return a

    # --- Torsion subgroup ---
    @staticmethod
    def _int_cubic_roots(A_val, C_val):
        """Exact integer roots of X^3 + A_val*X + C_val = 0 via monotone binary search."""
        def f(X):
            return X * X * X + A_val * X + C_val

        bound = int(max(abs(A_val), abs(C_val)) ** (1.0 / 3.0)) + int(abs(A_val) ** 0.5) + 10
        if A_val >= 0:
            intervals = [(-bound, bound)]
        else:
            crit = math.isqrt((-A_val) // 3) + 1
            intervals = [(-bound, -crit), (-crit, crit), (crit, bound)]
        res = []
        for lo, hi in intervals:
            flo, fhi = f(lo), f(hi)
            if flo == 0:
                res.append(lo)
            if fhi == 0:
                res.append(hi)
            if (flo < 0 < fhi) or (flo > 0 > fhi):
                inc = flo < fhi
                a_i, b_i = lo, hi
                while a_i <= b_i:
                    mid = (a_i + b_i) // 2
                    fm = f(mid)
                    if fm == 0:
                        res.append(mid)
                        break
                    if (fm < 0) == inc:
                        a_i = mid + 1
                    else:
                        b_i = mid - 1
        return sorted(set(res))

    def torsion_order(self):
        """
        Exact |E(Q)_tors|:
          1) Upper bound g = gcd_{p good, odd} #E(F_p) (injective reduction).
          2) If g == 1, torsion is provably trivial.
          3) Otherwise, exact integer Nagell-Lutz on Y^2 = X^3 - 27*c4*X - 54*c6.
        """
        bad = set(self.bad_primes())
        g = 0
        checked = 0
        p = 3
        while checked < 25:
            if all(p % d != 0 for d in range(2, int(p ** 0.5) + 1)) and p not in bad:
                cnt = self.count_points_mod_p(p)
                g = cnt if g == 0 else math.gcd(g, cnt)
                checked += 1
                if g == 1:
                    return 1, [None]
            p += 2

        A = -27 * self.c4
        B = -54 * self.c6
        D_poly = abs(4 * A * A * A + 27 * B * B)

        fac = {}
        tmp = D_poly
        d = 2
        while d * d <= tmp:
            while tmp % d == 0:
                fac[d] = fac.get(d, 0) + 1
                tmp //= d
            d += 1 if d == 2 else 2
        if tmp > 1:
            fac[tmp] = fac.get(tmp, 0) + 1

        sq_divs = [1]
        for pr, exp in fac.items():
            new_divs = []
            for e in range(exp // 2 + 1):
                pe = pr ** e
                for dv in sq_divs:
                    new_divs.append(dv * pe)
            sq_divs = new_divs
        y_candidates = [0] + sq_divs

        tors_pts = [None]
        seen = {None}
        for Y in y_candidates:
            C = B - Y * Y
            for X in self._int_cubic_roots(A, C):
                for Y_signed in ([0] if Y == 0 else [Y, -Y]):
                    x = Fraction(X - 3 * self.b2, 36)
                    y = (Fraction(Y_signed, 108) - self.a1 * x - self.a3) / 2
                    P = (x, y)
                    if P not in seen and self.is_on_curve(P):
                        if self.mul(g, P) is None:
                            seen.add(P)
                            tors_pts.append(P)
        return len(tors_pts), tors_pts

    # --- Real period Omega_E via AGM ---
    def real_period(self):
        """Compute Omega_E = c_inf * omega_1 to current mp.dps precision via Gauss AGM."""
        b2 = mp.mpf(self.b2)
        b4 = mp.mpf(self.b4)
        b6 = mp.mpf(self.b6)
        roots = mp.polyroots([mp.mpf(4), b2, 2 * b4, b6], maxsteps=200, extraprec=30)
        if self.disc > 0:
            real_roots = sorted([mp.re(r) for r in roots], reverse=True)
            e1, e2, e3 = real_roots
            omega1 = mp.pi / mp.agm(mp.sqrt(e1 - e3), mp.sqrt(e1 - e2))
            return 2 * omega1, 2, omega1
        real_candidates = sorted(roots, key=lambda r: abs(mp.im(r)))
        e1 = mp.re(real_candidates[0])
        r0 = mp.sqrt(3 * e1 * e1 + (b2 / 2) * e1 + b4 / 2)
        omega1 = (2 * mp.pi) / mp.agm(2 * mp.sqrt(r0), mp.sqrt(2 * r0 + 3 * e1 + b2 / 4))
        return omega1, 1, omega1

    # --- Neron-Tate Canonical Height (Silverman 1988, Cremona/LMFDB normalization) ---
    def _local_height_inf(self, P):
        """
        Archimedean contribution to Cremona/LMFDB h_hat(P) = lim h_naive(x(2^n P))/4^n
        via Silverman's two-chart Tate series (charts c=0: t=1/x and c=1: t=1/(x+1)).
        110 iterations give ~4^-110 ~ 10^-66 accuracy.
        """
        b2 = mp.mpf(self.b2)
        b4 = mp.mpf(self.b4)
        b6 = mp.mpf(self.b6)
        b8 = mp.mpf(self.b8)
        b2p = b2 - 12
        b4p = b4 - b2 + 6
        b6p = b6 - 2 * b4 + b2 - 4
        b8p = b8 - 3 * b6 + 3 * b4 - b2 + 3

        x = mp.mpf(P[0].numerator) / mp.mpf(P[0].denominator)
        c = 0 if abs(x) >= mp.mpf("0.5") else 1
        t = mp.mpf(1) / (x + c)
        total = -mp.log(abs(t))
        inv4 = mp.mpf(1) / 4
        pow4 = inv4
        for _ in range(110):
            if c == 0:
                w = t * (4 + t * (b2 + t * (2 * b4 + t * b6)))
                z = 1 - t * t * (b4 + t * (2 * b6 + t * b8))
            else:
                w = t * (4 + t * (b2p + t * (2 * b4p + t * b6p)))
                z = 1 - t * t * (b4p + t * (2 * b6p + t * b8p))
            x_next = z / w - c
            c_next = 0 if abs(x_next) >= mp.mpf("0.5") else 1
            term_arg = z + (c_next - c) * w
            total += pow4 * mp.log(abs(term_arg))
            t = mp.mpf(1) / (x_next + c_next)
            c = c_next
            pow4 *= inv4
        return total

    def _local_height_nonarch(self, P):
        """Non-archimedean contribution to Cremona/LMFDB h_hat(P)."""
        x, y = Fraction(P[0]), Fraction(P[1])
        d_sq = x.denominator
        d = math.isqrt(d_sq)
        assert d * d == d_sq, f"x denominator {d_sq} is not a square"
        res = 2 * mp.log(mp.mpf(d))

        psi2 = 2 * y + self.a1 * x + self.a3
        psi3 = (
            3 * x**4
            + self.b2 * x**3
            + 3 * self.b4 * x**2
            + 3 * self.b6 * x
            + self.b8
        )
        for p in self.bad_primes():
            def vp(q):
                if q == 0:
                    return 10**9
                return self._v_p(q.numerator, p) - self._v_p(q.denominator, p)

            A = vp(3 * x * x + 2 * self.a2 * x + self.a4 - self.a1 * y)
            B = vp(psi2)
            if A <= 0 or B <= 0:
                continue
            N_p = self._v_p(self.disc, p)
            if self._v_p(self.c4, p) == 0:
                alpha = min(Fraction(B, N_p), Fraction(1, 2))
                res -= mp.mpf(float(alpha * (1 - alpha) * N_p)) * mp.log(mp.mpf(p))
            else:
                C = vp(psi3)
                if C >= 3 * B:
                    res -= (mp.mpf(2) / 3) * B * mp.log(mp.mpf(p))
                else:
                    res -= (mp.mpf(1) / 4) * C * mp.log(mp.mpf(p))
        return res

    def canonical_height(self, P):
        if P is None:
            return mp.mpf(0)
        P = (Fraction(P[0]), Fraction(P[1]))
        if self.add(P, P) is None:
            return mp.mpf(0)
        return self._local_height_inf(P) + self._local_height_nonarch(P)

    def height_pairing(self, P, Q):
        """<P, Q> = (h_hat(P + Q) - h_hat(P) - h_hat(Q)) / 2, so <P, P> = h_hat(P)."""
        if P is None or Q is None:
            return mp.mpf(0)
        if P == Q:
            return self.canonical_height(P)
        return (
            self.canonical_height(self.add(P, Q))
            - self.canonical_height(P)
            - self.canonical_height(Q)
        ) / 2

    def regulator(self):
        r = len(self.generators)
        if r == 0:
            return mp.mpf(1), None
        M = mp.matrix(r, r)
        for i in range(r):
            for j in range(i, r):
                val = self.height_pairing(self.generators[i], self.generators[j])
                M[i, j] = val
                M[j, i] = val
        return mp.det(M), M

    # --- L^(k)(E, 1) / k! via Buhler-Gross-Zagier / Meijer G ---
    def L_derivative_from_coeffs(self, k, a, M):
        """Compute L^(k)(E, 1) / k! = 2 * sum_{n=1}^M (a_n / n) * G_k(2*pi*n / sqrt(N))."""
        c = 2 * mp.pi / mp.sqrt(mp.mpf(self.N))
        total = mp.mpf(0)
        for n in range(1, M + 1):
            an = a[n]
            if an == 0:
                continue
            x = c * n
            if k == 0:
                gval = mp.exp(-x)
            elif k == 1:
                gval = mp.expint(1, x)
            else:
                gval = mp.meijerg([[], [1] * k], [[0] * (k + 1), []], x)
            total += (mp.mpf(an) / n) * gval
        return 2 * total


def main():
    mp.mp.dps = 50

    benchmarks = [
        EllipticCurveQ("11a1",   [0, -1, 1, -10, -20],    11,   0, 1, []),
        EllipticCurveQ("37a1",   [0, 0, 1, -1, 0],        37,   1, 1, [(0, 0)]),
        EllipticCurveQ("389a1",  [0, 1, 1, -2, 0],        389,  2, 1, [(-1, 1), (0, 0)]),
        EllipticCurveQ("5077a1", [0, 0, 1, -7, 6],        5077, 3, 1, [(1, 0), (2, 0), (0, 2)]),
        EllipticCurveQ("571a1",  [0, -1, 1, -929, -10595], 571, 0, 4, []),
        EllipticCurveQ("681b1",  [1, 1, 0, -1154, -15345], 681, 0, 9, []),
    ]

    print(f"BSD Full Leading-Term Verification (working precision: {mp.mp.dps} decimal digits)")
    print("=" * 90)
    all_pass = True

    for E in benchmarks:
        t0 = time.time()
        for P in E.generators:
            assert E.is_on_curve(P), f"Point {P} not on {E.label}"

        bad_info, prod_cp = E.tamagawa_and_bad_ap()
        tors_ord, _ = E.torsion_order()
        omega, c_inf, _ = E.real_period()
        reg, _ = E.regulator()

        M_terms = int(math.ceil((38 + 8) * math.log(10) / (2 * math.pi) * math.sqrt(E.N))) + 20
        a_coeffs = E.dirichlet_coefficients(M_terms)

        # Verify lower same-parity derivatives vanish numerically (opposite parity vanishes by FE)
        vanish_checks = []
        for k in range(E.expected_rank % 2, E.expected_rank, 2):
            val_k = E.L_derivative_from_coeffs(k, a_coeffs, M_terms)
            vanish_checks.append((k, val_k))
            assert abs(val_k) < mp.mpf("1e-35"), f"L^({k})(E,1) did not vanish: {val_k}"

        L_val = E.L_derivative_from_coeffs(E.expected_rank, a_coeffs, M_terms)

        rhs_unit_sha = (omega * reg * prod_cp) / (tors_ord * tors_ord)
        sha_an = L_val / rhs_unit_sha
        err = abs(sha_an - E.expected_sha)
        digits_agree = -float(mp.log10(err)) if err > 0 else 50.0
        ok = digits_agree >= 30.0
        all_pass = all_pass and ok
        dt = time.time() - t0

        print(f"Curve {E.label:6s} | N={E.N:<4d} | r={E.expected_rank} | disc={E.disc}")
        print(f"  Bad primes  : {bad_info}  => prod c_p = {prod_cp}")
        print(f"  Torsion     : |E(Q)_tors| = {tors_ord}")
        print(f"  Real period : Omega_E = {mp.nstr(omega, 35)} (c_inf={c_inf})")
        print(f"  Regulator   : R_E     = {mp.nstr(reg, 35)}")
        for k, vk in vanish_checks:
            print(f"  Zero check  : |L^({k})(1)/{k}!| = {mp.nstr(abs(vk), 6)}")
        print(f"  L^(r)(1)/r! :         = {mp.nstr(L_val, 35)} ({M_terms} terms)")
        print(f"  Inferred Sha:         = {mp.nstr(sha_an, 38)} (expected {E.expected_sha})")
        print(f"  Agreement   : {digits_agree:.1f} decimal digits | {'PASS' if ok else 'FAIL'} ({dt:.2f}s)")
        print("-" * 90)

    print("OVERALL:", "ALL 6 BENCHMARKS PASSED (>= 30 digits)" if all_pass else "FAILED")


if __name__ == "__main__":
    main()
