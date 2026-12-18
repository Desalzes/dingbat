#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <algorithm>

using u64 = uint64_t;
using i64 = int64_t;
using u128 = __uint128_t;

extern "C" {

static inline u64 mod_add(u64 a, u64 b, u64 p) {
    u64 s = a + b;
    return s >= p ? s - p : s;
}

static inline u64 mod_sub(u64 a, u64 b, u64 p) {
    return a >= b ? a - b : a + p - b;
}

static inline u64 mod_mul(u64 a, u64 b, u64 p) {
    return (u64)(((u128)a * (u128)b) % p);
}

static u64 mod_pow(u64 base, u64 exp, u64 p) {
    u64 res = 1 % p;
    base %= p;
    while (exp > 0) {
        if (exp & 1) res = mod_mul(res, base, p);
        base = mod_mul(base, base, p);
        exp >>= 1;
    }
    return res;
}

static u64 mod_inv(u64 a, u64 p) {
    return mod_pow(a, p - 2, p);
}

/* F_{p^3} = F_p[t] / (t^3 + c1*t + c0) */
struct Fp3 {
    u64 v[3];
};

static inline Fp3 fp3_add(const Fp3 &a, const Fp3 &b, u64 p) {
    return {{ mod_add(a.v[0], b.v[0], p), mod_add(a.v[1], b.v[1], p), mod_add(a.v[2], b.v[2], p) }};
}

static inline Fp3 fp3_sub(const Fp3 &a, const Fp3 &b, u64 p) {
    return {{ mod_sub(a.v[0], b.v[0], p), mod_sub(a.v[1], b.v[1], p), mod_sub(a.v[2], b.v[2], p) }};
}

static inline Fp3 fp3_scale(const Fp3 &a, u64 s, u64 p) {
    return {{ mod_mul(a.v[0], s, p), mod_mul(a.v[1], s, p), mod_mul(a.v[2], s, p) }};
}

static inline Fp3 fp3_mul(const Fp3 &a, const Fp3 &b, u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    if (fp_ops) *fp_ops += 9; /* 9 F_p muls (schoolbook) */
    u64 r0 = mod_mul(a.v[0], b.v[0], p);
    u64 r1 = mod_add(mod_mul(a.v[0], b.v[1], p), mod_mul(a.v[1], b.v[0], p), p);
    u64 r2 = mod_add(mod_add(mod_mul(a.v[0], b.v[2], p), mod_mul(a.v[1], b.v[1], p), p), mod_mul(a.v[2], b.v[0], p), p);
    u64 r3 = mod_add(mod_mul(a.v[1], b.v[2], p), mod_mul(a.v[2], b.v[1], p), p);
    u64 r4 = mod_mul(a.v[2], b.v[2], p);

    if (r4) {
        r2 = mod_sub(r2, mod_mul(r4, c1, p), p);
        r1 = mod_sub(r1, mod_mul(r4, c0, p), p);
    }
    if (r3) {
        r1 = mod_sub(r1, mod_mul(r3, c1, p), p);
        r0 = mod_sub(r0, mod_mul(r3, c0, p), p);
    }
    return {{ r0, r1, r2 }};
}

static Fp3 fp3_pow(Fp3 base, u128 exp, u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    Fp3 res = {{ 1, 0, 0 }};
    while (exp > 0) {
        if (exp & 1) res = fp3_mul(res, base, p, c0, c1, fp_ops);
        base = fp3_mul(base, base, p, c0, c1, fp_ops);
        exp >>= 1;
    }
    return res;
}

static Fp3 fp3_inv(const Fp3 &a, u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    u128 q = (u128)p * (u128)p * (u128)p;
    return fp3_pow(a, q - 2, p, c0, c1, fp_ops);
}

static inline int fp3_is_zero(const Fp3 &a) {
    return a.v[0] == 0 && a.v[1] == 0 && a.v[2] == 0;
}

static inline int fp3_eq(const Fp3 &a, const Fp3 &b) {
    return a.v[0] == b.v[0] && a.v[1] == b.v[1] && a.v[2] == b.v[2];
}

/* Square root in F_{p^3} via Tonelli-Shanks (works for any odd p). Returns 1 if square, 0 otherwise. */
static int fp3_sqrt(const Fp3 &a, u64 p, u64 c0, u64 c1, Fp3 *out, u64 *fp_ops) {
    if (fp3_is_zero(a)) { *out = a; return 1; }
    u128 q = (u128)p * (u128)p * (u128)p;
    Fp3 leg = fp3_pow(a, (q - 1) / 2, p, c0, c1, fp_ops);
    if (leg.v[0] != 1 || leg.v[1] != 0 || leg.v[2] != 0) return 0;

    if ((q & 3) == 3) {
        *out = fp3_pow(a, (q + 1) / 4, p, c0, c1, fp_ops);
        return 1;
    }
    u128 s = q - 1;
    int e = 0;
    while ((s & 1) == 0) { s >>= 1; e++; }
    Fp3 n = {{ 2, 1, 0 }};
    u64 seed = 1;
    while (1) {
        Fp3 nl = fp3_pow(n, (q - 1) / 2, p, c0, c1, fp_ops);
        if (nl.v[0] == p - 1 && nl.v[1] == 0 && nl.v[2] == 0) break;
        seed++;
        n = {{ seed % p, (seed / p + 1) % p, (seed * 3 + 1) % p }};
    }
    Fp3 c = fp3_pow(n, s, p, c0, c1, fp_ops);
    Fp3 x = fp3_pow(a, (s + 1) / 2, p, c0, c1, fp_ops);
    Fp3 b = fp3_pow(a, s, p, c0, c1, fp_ops);
    int r = e;
    while (1) {
        if (b.v[0] == 1 && b.v[1] == 0 && b.v[2] == 0) { *out = x; return 1; }
        int m = 1;
        Fp3 t = fp3_mul(b, b, p, c0, c1, fp_ops);
        while (m < r && (t.v[0] != 1 || t.v[1] != 0 || t.v[2] != 0)) {
            t = fp3_mul(t, t, p, c0, c1, fp_ops);
            m++;
        }
        Fp3 gs = c;
        for (int i = 0; i < r - m - 1; i++) gs = fp3_mul(gs, gs, p, c0, c1, fp_ops);
        x = fp3_mul(x, gs, p, c0, c1, fp_ops);
        c = fp3_mul(gs, gs, p, c0, c1, fp_ops);
        b = fp3_mul(b, c, p, c0, c1, fp_ops);
        r = m;
    }
}

struct ECPt {
    Fp3 x, y;
    int inf;
};

static ECPt ec_add(const ECPt &P, const ECPt &Q_pt, const Fp3 &A, u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    if (P.inf) return Q_pt;
    if (Q_pt.inf) return P;
    if (fp3_eq(P.x, Q_pt.x)) {
        if (!fp3_eq(P.y, Q_pt.y) || fp3_is_zero(P.y)) {
            ECPt O; O.inf = 1; return O;
        }
        Fp3 x2 = fp3_mul(P.x, P.x, p, c0, c1, fp_ops);
        Fp3 num = fp3_add(fp3_scale(x2, 3, p), A, p);
        Fp3 den = fp3_scale(P.y, 2, p);
        Fp3 lam = fp3_mul(num, fp3_inv(den, p, c0, c1, fp_ops), p, c0, c1, fp_ops);
        Fp3 rx = fp3_sub(fp3_mul(lam, lam, p, c0, c1, fp_ops), fp3_scale(P.x, 2, p), p);
        Fp3 ry = fp3_sub(fp3_mul(lam, fp3_sub(P.x, rx, p), p, c0, c1, fp_ops), P.y, p);
        return { rx, ry, 0 };
    }
    Fp3 num = fp3_sub(Q_pt.y, P.y, p);
    Fp3 den = fp3_sub(Q_pt.x, P.x, p);
    Fp3 lam = fp3_mul(num, fp3_inv(den, p, c0, c1, fp_ops), p, c0, c1, fp_ops);
    Fp3 rx = fp3_sub(fp3_sub(fp3_mul(lam, lam, p, c0, c1, fp_ops), P.x, p), Q_pt.x, p);
    Fp3 ry = fp3_sub(fp3_mul(lam, fp3_sub(P.x, rx, p), p, c0, c1, fp_ops), P.y, p);
    return { rx, ry, 0 };
}

static ECPt ec_mul(ECPt P, u64 k, const Fp3 &A, u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    ECPt res; res.inf = 1;
    while (k > 0) {
        if (k & 1) res = ec_add(res, P, A, p, c0, c1, fp_ops);
        P = ec_add(P, P, A, p, c0, c1, fp_ops);
        k >>= 1;
    }
    return res;
}

/* --- Semaev S4 + Grevlex Macaulay D=10 + Multiplication Matrix Solver --- */

struct Monom {
    int i, j, k;
};

struct S4Solver {
    u64 p, c0, c1;
    Fp3 A, B;
    std::vector<Monom> monoms4;    /* 35 monoms deg <= 4 */
    std::vector<u64> inv_V;        /* 35 x 35 inverse Vandermonde mod p */
    std::vector<u64> eval_pts[3];  /* 35 triples (x1, x2, x3) */

    /* Macaulay D=10 structures */
    std::vector<Monom> all_m;      /* 286 monoms deg <= 10 in grevlex desc */
    int m_idx[11][11][11];
    std::vector<Monom> mult_m;     /* 84 monoms deg <= 6 */
};

static void s3_c_fp3(u64 x1, u64 x2, const Fp3 &A, const Fp3 &B, u64 p, u64 c0, u64 c1,
                     Fp3 &a1, Fp3 &b1, Fp3 &c1_, u64 *fp_ops) {
    u64 dx = mod_sub(x1, x2, p);
    a1 = {{ mod_mul(dx, dx, p), 0, 0 }};
    u64 xy = mod_mul(x1, x2, p);
    u64 xp = mod_add(x1, x2, p);
    u64 neg2xp = mod_sub(0, mod_mul(2, xp, p), p);
    Fp3 xy_A = fp3_add({{ xy, 0, 0 }}, A, p);
    b1 = fp3_sub(fp3_scale(xy_A, neg2xp, p), fp3_scale(B, 4, p), p);
    Fp3 t1 = fp3_sub({{ xy, 0, 0 }}, A, p);
    c1_ = fp3_sub(fp3_mul(t1, t1, p, c0, c1, fp_ops), fp3_scale(B, mod_mul(4, xp, p), p), p);
}

static void s3_c_fp3_xR(u64 x3, const Fp3 &xR, const Fp3 &A, const Fp3 &B, u64 p, u64 c0, u64 c1,
                        Fp3 &a2, Fp3 &b2, Fp3 &c2, u64 *fp_ops) {
    Fp3 dx = fp3_sub({{ x3, 0, 0 }}, xR, p);
    a2 = fp3_mul(dx, dx, p, c0, c1, fp_ops);
    Fp3 xy = fp3_scale(xR, x3, p);
    Fp3 xp = fp3_add({{ x3, 0, 0 }}, xR, p);
    Fp3 neg2xp = fp3_scale(xp, p - 2, p);
    b2 = fp3_sub(fp3_mul(neg2xp, fp3_add(xy, A, p), p, c0, c1, fp_ops), fp3_scale(B, 4, p), p);
    Fp3 t1 = fp3_sub(xy, A, p);
    c2 = fp3_sub(fp3_mul(t1, t1, p, c0, c1, fp_ops), fp3_mul(B, fp3_scale(xp, 4, p), p, c0, c1, fp_ops), p);
}

static Fp3 eval_s4_fp3(u64 x1, u64 x2, u64 x3, const Fp3 &xR, const Fp3 &A, const Fp3 &B,
                       u64 p, u64 c0, u64 c1, u64 *fp_ops) {
    Fp3 a1, b1, c1_, a2, b2, c2;
    s3_c_fp3(x1, x2, A, B, p, c0, c1, a1, b1, c1_, fp_ops);
    s3_c_fp3_xR(x3, xR, A, B, p, c0, c1, a2, b2, c2, fp_ops);
    Fp3 t1 = fp3_sub(fp3_mul(a1, c2, p, c0, c1, fp_ops), fp3_mul(a2, c1_, p, c0, c1, fp_ops), p);
    Fp3 t2 = fp3_sub(fp3_mul(a1, b2, p, c0, c1, fp_ops), fp3_mul(a2, b1, p, c0, c1, fp_ops), p);
    Fp3 t3 = fp3_sub(fp3_mul(b1, c2, p, c0, c1, fp_ops), fp3_mul(b2, c1_, p, c0, c1, fp_ops), p);
    return fp3_sub(fp3_mul(t1, t1, p, c0, c1, fp_ops), fp3_mul(t2, t3, p, c0, c1, fp_ops), p);
}

static int invert_matrix(std::vector<u64> &M, int n, u64 p, std::vector<u64> &inv_out) {
    inv_out.assign(n * n, 0);
    for (int i = 0; i < n; i++) inv_out[i * n + i] = 1;
    for (int col = 0; col < n; col++) {
        int piv = -1;
        for (int r = col; r < n; r++) {
            if (M[r * n + col] != 0) { piv = r; break; }
        }
        if (piv < 0) return 0;
        if (piv != col) {
            for (int c = 0; c < n; c++) {
                std::swap(M[col * n + c], M[piv * n + c]);
                std::swap(inv_out[col * n + c], inv_out[piv * n + c]);
            }
        }
        u64 inv_d = mod_inv(M[col * n + col], p);
        for (int c = 0; c < n; c++) {
            M[col * n + c] = mod_mul(M[col * n + c], inv_d, p);
            inv_out[col * n + c] = mod_mul(inv_out[col * n + c], inv_d, p);
        }
        for (int r = 0; r < n; r++) {
            if (r != col && M[r * n + col] != 0) {
                u64 f = M[r * n + col];
                for (int c = 0; c < n; c++) {
                    M[r * n + c] = mod_sub(M[r * n + c], mod_mul(f, M[col * n + c], p), p);
                    inv_out[r * n + c] = mod_sub(inv_out[r * n + c], mod_mul(f, inv_out[col * n + c], p), p);
                }
            }
        }
    }
    return 1;
}

void *s4_solver_create(u64 p, u64 c0, u64 c1, u64 a0, u64 a1, u64 a2, u64 b0, u64 b1, u64 b2) {
    S4Solver *S = new S4Solver();
    S->p = p; S->c0 = c0; S->c1 = c1;
    S->A = {{ a0, a1, a2 }};
    S->B = {{ b0, b1, b2 }};

    for (int i = 0; i <= 4; i++)
        for (int j = 0; j <= 4 - i; j++)
            for (int k = 0; k <= 4 - i - j; k++)
                S->monoms4.push_back({ i, j, k });

    for (int i = 0; i <= 10; i++)
        for (int j = 0; j <= 10 - i; j++)
            for (int k = 0; k <= 10 - i - j; k++)
                S->all_m.push_back({ i, j, k });

    std::sort(S->all_m.begin(), S->all_m.end(), [](const Monom &a, const Monom &b) {
        int da = a.i + a.j + a.k, db = b.i + b.j + b.k;
        if (da != db) return da > db;
        if (a.k != b.k) return a.k < b.k;
        if (a.j != b.j) return a.j < b.j;
        return a.i < b.i;
    });

    memset(S->m_idx, -1, sizeof(S->m_idx));
    for (int idx = 0; idx < (int)S->all_m.size(); idx++) {
        const auto &m = S->all_m[idx];
        S->m_idx[m.i][m.j][m.k] = idx;
    }

    for (int i = 0; i <= 6; i++)
        for (int j = 0; j <= 6 - i; j++)
            for (int k = 0; k <= 6 - i - j; k++)
                S->mult_m.push_back({ i, j, k });

    /* Find 35 evaluation points giving invertible Vandermonde */
    u64 seed = 0x123456789ABCDEF0ULL;
    while (1) {
        S->eval_pts[0].clear(); S->eval_pts[1].clear(); S->eval_pts[2].clear();
        std::vector<u64> V(35 * 35);
        for (int r = 0; r < 35; r++) {
            seed = seed * 6364136223846793005ULL + 1442695040888963407ULL;
            u64 x1 = (seed >> 16) % p;
            seed = seed * 6364136223846793005ULL + 1442695040888963407ULL;
            u64 x2 = (seed >> 16) % p;
            seed = seed * 6364136223846793005ULL + 1442695040888963407ULL;
            u64 x3 = (seed >> 16) % p;
            S->eval_pts[0].push_back(x1);
            S->eval_pts[1].push_back(x2);
            S->eval_pts[2].push_back(x3);
            u64 e1 = mod_add(mod_add(x1, x2, p), x3, p);
            u64 e2 = mod_add(mod_add(mod_mul(x1, x2, p), mod_mul(x2, x3, p), p), mod_mul(x3, x1, p), p);
            u64 e3 = mod_mul(mod_mul(x1, x2, p), x3, p);
            for (int c = 0; c < 35; c++) {
                const auto &m = S->monoms4[c];
                u64 val = mod_mul(mod_mul(mod_pow(e1, m.i, p), mod_pow(e2, m.j, p), p), mod_pow(e3, m.k, p), p);
                V[r * 35 + c] = val;
            }
        }
        if (invert_matrix(V, 35, p, S->inv_V)) break;
    }
    return S;
}

void s4_solver_free(void *ptr) {
    delete (S4Solver *)ptr;
}

/* Polynomial mod p utilities for univariate root finding */
using Poly = std::vector<u64>;

static void poly_trim(Poly &a) {
    while (!a.empty() && a.back() == 0) a.pop_back();
}

static Poly poly_mul_mod(const Poly &a, const Poly &b, const Poly &m, u64 p) {
    if (a.empty() || b.empty()) return {};
    Poly res(a.size() + b.size() - 1, 0);
    for (size_t i = 0; i < a.size(); i++) {
        if (!a[i]) continue;
        for (size_t j = 0; j < b.size(); j++) {
            res[i + j] = mod_add(res[i + j], mod_mul(a[i], b[j], p), p);
        }
    }
    int dm = (int)m.size() - 1;
    u64 inv_lc = mod_inv(m[dm], p);
    for (int i = (int)res.size() - 1; i >= dm; i--) {
        if (!res[i]) continue;
        u64 q = mod_mul(res[i], inv_lc, p);
        for (int j = 0; j <= dm; j++) {
            res[i - dm + j] = mod_sub(res[i - dm + j], mod_mul(q, m[j], p), p);
        }
    }
    if ((int)res.size() > dm) res.resize(dm);
    poly_trim(res);
    return res;
}

static Poly poly_pow_mod(Poly base, u64 exp, const Poly &m, u64 p) {
    Poly res = { 1 };
    while (exp > 0) {
        if (exp & 1) res = poly_mul_mod(res, base, m, p);
        base = poly_mul_mod(base, base, m, p);
        exp >>= 1;
    }
    return res;
}

static Poly poly_gcd(Poly a, Poly b, u64 p) {
    poly_trim(a); poly_trim(b);
    while (!b.empty()) {
        int da = (int)a.size() - 1, db = (int)b.size() - 1;
        if (da >= db) {
            u64 inv_lc = mod_inv(b[db], p);
            for (int i = da; i >= db; i--) {
                if (!a[i]) continue;
                u64 q = mod_mul(a[i], inv_lc, p);
                for (int j = 0; j <= db; j++) {
                    a[i - db + j] = mod_sub(a[i - db + j], mod_mul(q, b[j], p), p);
                }
            }
            poly_trim(a);
        }
        std::swap(a, b);
    }
    if (!a.empty()) {
        u64 inv_lc = mod_inv(a.back(), p);
        for (u64 &c : a) c = mod_mul(c, inv_lc, p);
    }
    return a;
}

static Poly poly_div_exact(Poly a, const Poly &b, u64 p) {
    int da = (int)a.size() - 1, db = (int)b.size() - 1;
    Poly q(std::max(0, da - db + 1), 0);
    u64 inv_lc = mod_inv(b[db], p);
    for (int i = da; i >= db; i--) {
        if (!a[i]) continue;
        u64 c = mod_mul(a[i], inv_lc, p);
        q[i - db] = c;
        for (int j = 0; j <= db; j++) {
            a[i - db + j] = mod_sub(a[i - db + j], mod_mul(c, b[j], p), p);
        }
    }
    poly_trim(q);
    return q;
}

static void find_roots_cz(Poly f, u64 p, std::vector<u64> &roots, u64 &rng) {
    poly_trim(f);
    if (f.size() <= 1) return;
    if (f.size() == 2) {
        u64 r = mod_sub(0, mod_mul(f[0], mod_inv(f[1], p), p), p);
        roots.push_back(r);
        return;
    }
    /* Split via (x + a)^((p-1)/2) - 1 */
    while (1) {
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        u64 a = (rng >> 16) % p;
        Poly base = { a, 1 };
        Poly g = poly_pow_mod(base, (p - 1) / 2, f, p);
        if (g.empty()) g = { p - 1 };
        else g[0] = mod_sub(g[0], 1, p);
        Poly d = poly_gcd(f, g, p);
        if (d.size() > 1 && d.size() < f.size()) {
            Poly q = poly_div_exact(f, d, p);
            find_roots_cz(d, p, roots, rng);
            find_roots_cz(q, p, roots, rng);
            return;
        }
    }
}

static void poly_roots_fp(Poly f, u64 p, std::vector<u64> &roots) {
    roots.clear();
    poly_trim(f);
    if (f.size() <= 1) return;
    if (f[0] == 0) {
        roots.push_back(0);
        while (!f.empty() && f[0] == 0) f.erase(f.begin());
    }
    if (f.size() <= 1) return;
    /* g = gcd(f, x^p - x) */
    Poly xp = poly_pow_mod({ 0, 1 }, p, f, p);
    if (xp.size() < 2) xp.resize(2, 0);
    xp[1] = mod_sub(xp[1], 1, p);
    Poly split = poly_gcd(f, xp, p);
    u64 rng = 987654321ULL;
    find_roots_cz(split, p, roots, rng);
}

/* Attempt to decompose R = (xR, yR) into +-P1 +- P2 +- P3 with x(Pi) in F_p.
 * Returns 1 if decomposition found, filling out_x[0..2] (in F_p) and out_sign[0..2] (+1 or -1).
 */
int s4_decompose(void *ptr, u64 xr0, u64 xr1, u64 xr2, u64 yr0, u64 yr1, u64 yr2,
                 u64 *out_x, int *out_sign, u64 *out_fp_ops) {
    S4Solver *S = (S4Solver *)ptr;
    u64 p = S->p, c0 = S->c0, c1 = S->c1;
    Fp3 xR = {{ xr0, xr1, xr2 }};
    Fp3 yR = {{ yr0, yr1, yr2 }};
    ECPt R_pt = { xR, yR, 0 };
    u64 fp_ops = 0;

    /* 1. Evaluate S4 at 35 points and apply inv_V */
    Fp3 vals[35];
    for (int r = 0; r < 35; r++) {
        vals[r] = eval_s4_fp3(S->eval_pts[0][r], S->eval_pts[1][r], S->eval_pts[2][r],
                              xR, S->A, S->B, p, c0, c1, &fp_ops);
    }
    u64 F[3][35];
    for (int d = 0; d < 3; d++) {
        for (int c = 0; c < 35; c++) {
            u64 acc = 0;
            for (int r = 0; r < 35; r++) {
                acc = mod_add(acc, mod_mul(S->inv_V[c * 35 + r], vals[r].v[d], p), p);
                fp_ops++;
            }
            F[d][c] = acc;
        }
    }

    /* 2. Build grevlex Macaulay matrix D=10 (252 rows x 286 cols) */
    const int nrows = 252, ncols = 286;
    std::vector<u64> mat(nrows * ncols, 0);
    int r_idx = 0;
    for (int d = 0; d < 3; d++) {
        for (const auto &mm : S->mult_m) {
            for (int c = 0; c < 35; c++) {
                if (F[d][c] == 0) continue;
                const auto &m4 = S->monoms4[c];
                int col = S->m_idx[mm.i + m4.i][mm.j + m4.j][mm.k + m4.k];
                mat[r_idx * ncols + col] = mod_add(mat[r_idx * ncols + col], F[d][c], p);
            }
            r_idx++;
        }
    }

    /* RREF over F_p */
    int piv_row = 0;
    std::vector<int> piv_col_to_row(ncols, -1);
    std::vector<int> basis_cols;
    for (int col = 0; col < ncols; col++) {
        int piv = -1;
        for (int r = piv_row; r < nrows; r++) {
            if (mat[r * ncols + col] != 0) { piv = r; break; }
        }
        if (piv < 0) {
            basis_cols.push_back(col);
            continue;
        }
        if (piv != piv_row) {
            for (int c = col; c < ncols; c++) std::swap(mat[piv_row * ncols + c], mat[piv * ncols + c]);
        }
        u64 inv_d = mod_inv(mat[piv_row * ncols + col], p);
        for (int c = col; c < ncols; c++) {
            mat[piv_row * ncols + c] = mod_mul(mat[piv_row * ncols + c], inv_d, p);
            fp_ops++;
        }
        for (int r = 0; r < nrows; r++) {
            if (r != piv_row && mat[r * ncols + col] != 0) {
                u64 f = mat[r * ncols + col];
                for (int c = col; c < ncols; c++) {
                    if (mat[piv_row * ncols + c]) {
                        mat[r * ncols + c] = mod_sub(mat[r * ncols + c], mod_mul(f, mat[piv_row * ncols + c], p), p);
                        fp_ops++;
                    }
                }
            }
        }
        piv_col_to_row[col] = piv_row;
        piv_row++;
    }

    int dim = (int)basis_cols.size();
    if (dim == 0 || dim > 80) {
        if (out_fp_ops) *out_fp_ops = fp_ops;
        return 0;
    }

    std::vector<int> col_to_basis(ncols, -1);
    for (int b = 0; b < dim; b++) col_to_basis[basis_cols[b]] = b;

    /* Helper to build multiplication matrix M_{var} (var: 0=e1, 1=e2, 2=e3) */
    auto build_mul_mat = [&](int var, std::vector<u64> &M) {
        M.assign(dim * dim, 0);
        for (int b = 0; b < dim; b++) {
            const auto &bm = S->all_m[basis_cols[b]];
            int ni = bm.i + (var == 0 ? 1 : 0);
            int nj = bm.j + (var == 1 ? 1 : 0);
            int nk = bm.k + (var == 2 ? 1 : 0);
            if (ni + nj + nk > 10) return false;
            int tcol = S->m_idx[ni][nj][nk];
            if (col_to_basis[tcol] >= 0) {
                M[col_to_basis[tcol] * dim + b] = 1;
            } else {
                int pr = piv_col_to_row[tcol];
                for (int b2 = 0; b2 < dim; b2++) {
                    u64 v = mat[pr * ncols + basis_cols[b2]];
                    if (v) M[b2 * dim + b] = mod_sub(0, v, p);
                }
            }
        }
        return true;
    };

    std::vector<u64> M3, M2, M1;
    if (!build_mul_mat(2, M3) || !build_mul_mat(1, M2) || !build_mul_mat(0, M1)) {
        if (out_fp_ops) *out_fp_ops = fp_ops;
        return 0;
    }

    /* Find minimal/annihilating polynomial of M3 via Krylov on random vector */
    std::vector<std::vector<u64>> krylov;
    std::vector<u64> v0(dim, 0);
    for (int i = 0; i < dim; i++) v0[i] = (i * 131 + 17) % p;
    krylov.push_back(v0);

    /* Build Krylov basis + RREF to get minpoly */
    std::vector<std::vector<u64>> k_rref;
    std::vector<std::vector<u64>> k_comb;
    std::vector<int> k_piv;
    Poly minpoly;

    for (int step = 0; step <= dim; step++) {
        std::vector<u64> cur = (step == 0) ? v0 : std::vector<u64>(dim, 0);
        if (step > 0) {
            const auto &prev = krylov.back();
            for (int r = 0; r < dim; r++) {
                u64 acc = 0;
                for (int c = 0; c < dim; c++) {
                    acc = mod_add(acc, mod_mul(M3[r * dim + c], prev[c], p), p);
                    fp_ops++;
                }
                cur[r] = acc;
            }
            krylov.push_back(cur);
        }
        std::vector<u64> comb(dim + 1, 0);
        comb[step] = 1;
        for (size_t i = 0; i < k_rref.size(); i++) {
            int pc = k_piv[i];
            if (cur[pc] != 0) {
                u64 f = cur[pc];
                for (int c = 0; c < dim; c++) cur[c] = mod_sub(cur[c], mod_mul(f, k_rref[i][c], p), p);
                for (int c = 0; c <= step; c++) comb[c] = mod_sub(comb[c], mod_mul(f, k_comb[i][c], p), p);
            }
        }
        int pc = -1;
        for (int c = 0; c < dim; c++) if (cur[c] != 0) { pc = c; break; }
        if (pc < 0) {
            minpoly.assign(comb.begin(), comb.begin() + step + 1);
            break;
        }
        u64 inv_d = mod_inv(cur[pc], p);
        for (int c = 0; c < dim; c++) cur[c] = mod_mul(cur[c], inv_d, p);
        for (int c = 0; c <= step; c++) comb[c] = mod_mul(comb[c], inv_d, p);
        k_rref.push_back(cur);
        k_comb.push_back(comb);
        k_piv.push_back(pc);
    }

    std::vector<u64> e3_roots;
    poly_roots_fp(minpoly, p, e3_roots);

    /* For each e3 root, find nullspace of (M3 - e3*I) and extract (e1, e2) */
    for (u64 e3_val : e3_roots) {
        std::vector<u64> A_mat = M3;
        for (int i = 0; i < dim; i++) A_mat[i * dim + i] = mod_sub(A_mat[i * dim + i], e3_val, p);
        /* RREF A_mat to find nullspace */
        int pr = 0;
        std::vector<int> pcols;
        std::vector<int> is_piv(dim, 0);
        for (int col = 0; col < dim; col++) {
            int piv = -1;
            for (int r = pr; r < dim; r++) if (A_mat[r * dim + col] != 0) { piv = r; break; }
            if (piv < 0) continue;
            is_piv[col] = 1;
            pcols.push_back(col);
            if (piv != pr) for (int c = col; c < dim; c++) std::swap(A_mat[pr * dim + c], A_mat[piv * dim + c]);
            u64 inv_d = mod_inv(A_mat[pr * dim + col], p);
            for (int c = col; c < dim; c++) A_mat[pr * dim + c] = mod_mul(A_mat[pr * dim + c], inv_d, p);
            for (int r = 0; r < dim; r++) {
                if (r != pr && A_mat[r * dim + col] != 0) {
                    u64 f = A_mat[r * dim + col];
                    for (int c = col; c < dim; c++) A_mat[r * dim + c] = mod_sub(A_mat[r * dim + c], mod_mul(f, A_mat[pr * dim + c], p), p);
                }
            }
            pr++;
        }
        /* Build nullspace basis vectors */
        std::vector<std::vector<u64>> ns;
        for (int col = 0; col < dim; col++) {
            if (is_piv[col]) continue;
            std::vector<u64> w(dim, 0);
            w[col] = 1;
            for (size_t r = 0; r < pcols.size(); r++) {
                w[pcols[r]] = mod_sub(0, A_mat[r * dim + col], p);
            }
            ns.push_back(w);
        }
        if (ns.size() != 1) continue; /* handle generic 1D eigenspace */
        const auto &w = ns[0];
        int nz = 0;
        while (nz < dim && w[nz] == 0) nz++;
        if (nz == dim) continue;
        u64 inv_wnz = mod_inv(w[nz], p);
        u64 w1 = 0, w2 = 0;
        for (int c = 0; c < dim; c++) {
            w1 = mod_add(w1, mod_mul(M1[nz * dim + c], w[c], p), p);
            w2 = mod_add(w2, mod_mul(M2[nz * dim + c], w[c], p), p);
        }
        u64 e1_val = mod_mul(w1, inv_wnz, p);
        u64 e2_val = mod_mul(w2, inv_wnz, p);

        /* Solve X^3 - e1*X^2 + e2*X - e3 = 0 over F_p */
        Poly cubic = { mod_sub(0, e3_val, p), e2_val, mod_sub(0, e1_val, p), 1 };
        std::vector<u64> xs;
        poly_roots_fp(cubic, p, xs);
        if (xs.size() < 3) {
            /* Check if any root has multiplicity > 1 by dividing out */
            if (xs.empty()) continue;
            std::vector<u64> all_xs;
            Poly cur_c = cubic;
            for (u64 r : xs) {
                while (1) {
                    u64 val = 0;
                    for (int idx = (int)cur_c.size() - 1; idx >= 0; idx--) val = mod_add(mod_mul(val, r, p), cur_c[idx], p);
                    if (val != 0 || cur_c.size() <= 1) break;
                    all_xs.push_back(r);
                    cur_c = poly_div_exact(cur_c, { mod_sub(0, r, p), 1 }, p);
                }
            }
            if (all_xs.size() != 3) continue;
            xs = all_xs;
        }

        /* Lift x_0, x_1, x_2 to E(F_{p^3}) */
        ECPt P_pts[3];
        int lift_ok = 1;
        for (int idx = 0; idx < 3; idx++) {
            u64 xi = xs[idx];
            u64 x3 = mod_mul(mod_mul(xi, xi, p), xi, p);
            Fp3 rhs_pt = fp3_add(fp3_add({{ x3, 0, 0 }}, fp3_scale(S->A, xi, p), p), S->B, p);
            Fp3 yi;
            if (!fp3_sqrt(rhs_pt, p, c0, c1, &yi, &fp_ops)) {
                lift_ok = 0;
                break;
            }
            P_pts[idx] = { {{ xi, 0, 0 }}, yi, 0 };
        }
        if (!lift_ok) continue;

        /* Check the 4 sign combinations (fix s0 = 1, test +-P1 +- P2 == +-R - P0) */
        for (int s1 : {1, -1}) {
            for (int s2 : {1, -1}) {
                ECPt Q1 = P_pts[1]; if (s1 < 0) Q1.y = fp3_sub({{0,0,0}}, Q1.y, p);
                ECPt Q2 = P_pts[2]; if (s2 < 0) Q2.y = fp3_sub({{0,0,0}}, Q2.y, p);
                ECPt sum = ec_add(ec_add(P_pts[0], Q1, S->A, p, c0, c1, &fp_ops), Q2, S->A, p, c0, c1, &fp_ops);
                if (!sum.inf && fp3_eq(sum.x, R_pt.x)) {
                    int global_s = fp3_eq(sum.y, R_pt.y) ? 1 : -1;
                    out_x[0] = xs[0]; out_x[1] = xs[1]; out_x[2] = xs[2];
                    out_sign[0] = global_s;
                    out_sign[1] = global_s * s1;
                    out_sign[2] = global_s * s2;
                    if (out_fp_ops) *out_fp_ops = fp_ops;
                    return 1;
                }
            }
        }
    }

    if (out_fp_ops) *out_fp_ops = fp_ops;
    return 0;
}

/* Pollard rho baseline on E(F_{p^3}) with 16-branch additive walk */
int pollard_rho_fp3(u64 p, u64 c0, u64 c1, u64 a0, u64 a1, u64 a2,
                    u64 gx0, u64 gx1, u64 gx2, u64 gy0, u64 gy1, u64 gy2,
                    u64 qx0, u64 qx1, u64 qx2, u64 qy0, u64 qy1, u64 qy2,
                    u64 n, u64 max_steps, u64 seed, u64 *out_k, u64 *out_fp_ops) {
    Fp3 A = {{ a0, a1, a2 }};
    ECPt G = { {{ gx0, gx1, gx2 }}, {{ gy0, gy1, gy2 }}, 0 };
    ECPt Q_pt = { {{ qx0, qx1, qx2 }}, {{ qy0, qy1, qy2 }}, 0 };
    u64 fp_ops = 0;

    u64 rng = seed ? seed : 1;
    u64 r_a[16], r_b[16];
    ECPt r_pt[16];
    for (int i = 0; i < 16; i++) {
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        r_a[i] = (rng >> 16) % n;
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        r_b[i] = (rng >> 16) % n;
        r_pt[i] = ec_add(ec_mul(G, r_a[i], A, p, c0, c1, &fp_ops),
                         ec_mul(Q_pt, r_b[i], A, p, c0, c1, &fp_ops), A, p, c0, c1, &fp_ops);
    }

    auto step = [&](ECPt &X, u64 &a, u64 &b) {
        int idx = X.inf ? 0 : (int)((X.x.v[0] ^ X.x.v[1] ^ X.x.v[2]) & 15);
        X = ec_add(X, r_pt[idx], A, p, c0, c1, &fp_ops);
        a = (a + r_a[idx]) % n;
        b = (b + r_b[idx]) % n;
    };

    for (u64 restart = 0; restart < 10; restart++) {
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        u64 a1_v = (rng >> 16) % n;
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        u64 b1_v = (rng >> 16) % n;
        ECPt X1 = ec_add(ec_mul(G, a1_v, A, p, c0, c1, &fp_ops),
                         ec_mul(Q_pt, b1_v, A, p, c0, c1, &fp_ops), A, p, c0, c1, &fp_ops);
        ECPt X2 = X1;
        u64 a2_v = a1_v, b2_v = b1_v;

        for (u64 s = 0; s < max_steps; s++) {
            step(X1, a1_v, b1_v);
            step(X2, a2_v, b2_v);
            step(X2, a2_v, b2_v);
            if ((X1.inf && X2.inf) || (!X1.inf && !X2.inf && fp3_eq(X1.x, X2.x) && fp3_eq(X1.y, X2.y))) {
                u64 db = mod_sub(b1_v, b2_v, n);
                if (db == 0) break;
                u64 da = mod_sub(a2_v, a1_v, n);
                u64 k_cand = mod_mul(da, mod_inv(db, n), n);
                ECPt chk = ec_mul(G, k_cand, A, p, c0, c1, &fp_ops);
                if (!chk.inf && fp3_eq(chk.x, Q_pt.x) && fp3_eq(chk.y, Q_pt.y)) {
                    *out_k = k_cand;
                    if (out_fp_ops) *out_fp_ops = fp_ops;
                    return 1;
                }
                break;
            }
        }
    }
    if (out_fp_ops) *out_fp_ops = fp_ops;
    return 0;
}

} /* extern "C" */
