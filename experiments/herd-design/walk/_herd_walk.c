/* Multi-herd SOTAv2 walk on the generic group of order 2^61 - 1 (Stage C, PROJECT.md).
 *
 * Copied on 2026-11-18 from kangaroo-n/src/kangaroo_n/_fast_gs.c (helpers, DP table, the sparse
 * pairwise-sum jump table and solve_sota_c with escape_mode 0, no SOTA+) and generalized:
 *   - herds: H herds, herd i has multiplier a_i (walkers start at d - a_i k'), residue r_i mod m
 *     (-1 = unrestricted), a kangaroo count, and a piecewise-constant start density given as
 *     integer bin edges (already shifted by a_i x32) with cumulative probabilities;
 *   - collision resolution: a DP shared by herds i (arriving, d) and j (stored, e) gives
 *     (a_i - a_j) k' = d - e (same sign) or (a_i + a_j) k' = d + e (opposite sign); every candidate
 *     in range is verified by a scalar multiplication (counted). Same point of the same herd, or a
 *     zero coefficient, is a merge: the arriving kangaroo restarts, as in SOTAv2;
 *   - jumps are multiples of m (m <= 2: the SOTAv2 even table unchanged; even m > 2: the even
 *     table scaled by m/2, extra point multiplications counted in table_ops);
 *   - dp_cap > 0 caps the distinguished-point table (Stage D): a full table takes no new entries.
 * With one tame herd (a=0, unrestricted, kang_cnt/3 kangaroos, one bin [0, x32)) and one wild herd
 * (a=1, r=0 mod 2, one bin [0, 34 x32)) the random draws, walk and candidate order are those of
 * solve_sota_c(escape_mode=0, jump_table=0), so operation counts agree exactly (tests).
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static const uint64_t Q = (UINT64_C(1) << 61) - 1;
static const uint64_t EMPTY_KEY = UINT64_MAX;

static inline uint64_t splitmix64(uint64_t z) {
    z += UINT64_C(0x9E3779B97F4A7C15);
    z = (z ^ (z >> 30)) * UINT64_C(0xBF58476D1CE4E5B9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94D049BB133111EB);
    return z ^ (z >> 31);
}
static inline uint64_t next_u64(uint64_t *state) {
    *state += UINT64_C(0x9E3779B97F4A7C15);
    return splitmix64(*state);
}
static inline uint64_t rand_below(uint64_t *state, uint64_t bound) {
    if (bound <= 1) return 0;
    uint64_t threshold = (-bound) % bound;
    for (;;) { uint64_t r = next_u64(state); if (r >= threshold) return r % bound; }
}
static inline double rand_unit(uint64_t *s) { return (double)(next_u64(s) >> 11) * (1.0 / 9007199254740992.0); }

static inline uint64_t g_add(uint64_t a, uint64_t b, uint64_t *ops) {
    (*ops)++;
    uint64_t s = a + b;
    return (s >= Q) ? (s - Q) : s;
}
static inline uint64_t g_neg(uint64_t a) { return a ? (Q - a) : 0; }
static inline int bitlen64(uint64_t k) { return k ? (64 - __builtin_clzll(k)) : 0; }
static inline uint64_t g_mul_u64(uint64_t k, uint64_t a, uint64_t *ops) {
    k %= Q;
    int bl = bitlen64(k);
    int cost = (int)(1.5 * bl);
    if (cost < 1) cost = 1;
    *ops += (uint64_t)cost;
    return (uint64_t)(((__uint128_t)k * (__uint128_t)a) % Q);
}

/* ---- distinguished-point table (open addressing) ---- */
typedef struct { uint64_t key; int64_t e; uint8_t kind; uint16_t owner; } DPEntry;
typedef struct { DPEntry *entries; size_t cap; size_t count; } DPTable;

static int dp_init(DPTable *t, size_t init_cap) {
    size_t cap = 4096;
    while (cap < init_cap) cap <<= 1;
    t->entries = (DPEntry *)malloc(cap * sizeof(DPEntry));
    if (!t->entries) return -1;
    for (size_t i = 0; i < cap; i++) t->entries[i].key = EMPTY_KEY;
    t->cap = cap; t->count = 0;
    return 0;
}
static void dp_free(DPTable *t) { free(t->entries); t->entries = NULL; t->cap = t->count = 0; }
static int dp_rehash(DPTable *t) {
    size_t new_cap = t->cap * 2;
    DPEntry *ne = (DPEntry *)malloc(new_cap * sizeof(DPEntry));
    if (!ne) return -1;
    for (size_t i = 0; i < new_cap; i++) ne[i].key = EMPTY_KEY;
    size_t mask = new_cap - 1;
    for (size_t i = 0; i < t->cap; i++) {
        if (t->entries[i].key != EMPTY_KEY) {
            size_t idx = (size_t)(splitmix64(t->entries[i].key)) & mask;
            while (ne[idx].key != EMPTY_KEY) idx = (idx + 1) & mask;
            ne[idx] = t->entries[i];
        }
    }
    free(t->entries); t->entries = ne; t->cap = new_cap;
    return 0;
}
static inline DPEntry *dp_find(const DPTable *t, uint64_t key) {
    size_t mask = t->cap - 1;
    size_t idx = (size_t)(splitmix64(key)) & mask;
    while (t->entries[idx].key != EMPTY_KEY) {
        if (t->entries[idx].key == key) return &t->entries[idx];
        idx = (idx + 1) & mask;
    }
    return NULL;
}
static inline int dp_insert(DPTable *t, uint64_t key, int64_t e, uint8_t kind, uint16_t owner) {
    if ((t->count + 1) * 10 >= t->cap * 7) { if (dp_rehash(t) != 0) return -1; }
    size_t mask = t->cap - 1;
    size_t idx = (size_t)(splitmix64(key)) & mask;
    while (t->entries[idx].key != EMPTY_KEY) {
        if (t->entries[idx].key == key) return 0;
        idx = (idx + 1) & mask;
    }
    t->entries[idx].key = key; t->entries[idx].e = e; t->entries[idx].kind = kind; t->entries[idx].owner = owner;
    t->count++;
    return 1;
}

/* ---- SOTAv2 sparse pairwise-sum jump table (verbatim draws) ---- */
static inline uint64_t sota_minjump(uint64_t N, int kang_cnt) {
    double sq = sqrt((double)N);
    uint64_t x32 = N >> 5;
    if (x32 < 2) x32 = 2;
    uint64_t minjump = (uint64_t)(sq * ((kang_cnt > 32) ? ((double)kang_cnt / 32.0) : 1.0));
    if (minjump > (x32 >> 1)) minjump = x32 >> 1;
    if (minjump < 4) minjump = 4;
    return minjump;
}

static int build_jumps(uint64_t N, int kang_cnt, int jmp_cnt, int m, uint64_t *rng,
                       int64_t *jmp_d, uint64_t *jumps, uint64_t *table_ops) {
    uint64_t ops = 0;
    uint64_t minjump = sota_minjump(N, kang_cnt);
    uint64_t half_min = minjump >> 1;
    if (half_min < 1) half_min = 1;
    int bits_needed = bitlen64(half_min) + 1;
    if (bits_needed < 3) bits_needed = 3;
    if (bits_needed > 60) bits_needed = 60;
    int basis_cnt = 20;
    while (basis_cnt * (basis_cnt - 1) / 2 < jmp_cnt) basis_cnt += 4;
    uint64_t *basis_bits = (uint64_t *)malloc((size_t)basis_cnt * sizeof(uint64_t));
    int64_t *basis_d = (int64_t *)malloc((size_t)basis_cnt * sizeof(int64_t));
    uint64_t *basis_p = (uint64_t *)malloc((size_t)basis_cnt * sizeof(uint64_t));
    int *pair_i = (int *)malloc((size_t)jmp_cnt * sizeof(int));
    int *pair_j = (int *)malloc((size_t)jmp_cnt * sizeof(int));
    if (!basis_bits || !basis_d || !basis_p || !pair_i || !pair_j) {
        free(basis_bits); free(basis_d); free(basis_p); free(pair_i); free(pair_j);
        return -1;
    }
    for (int i = 0; i < basis_cnt; i++) {
        uint64_t td = (half_min + rand_below(rng, half_min > 1 ? half_min : 2)) & ~UINT64_C(1);
        if (td < 2) td = 2;
        int top_bit = bitlen64(td >> 1) - 1;
        if (top_bit < 0) top_bit = 0;
        if (top_bit >= bits_needed) top_bit = bits_needed - 1;
        uint64_t mask_bits = UINT64_C(1) << top_bit;
        for (int k = 0; k < 2; k++) {
            int rb = (int)rand_below(rng, (uint64_t)(top_bit + 1));
            mask_bits |= UINT64_C(1) << rb;
        }
        basis_bits[i] = mask_bits;
        int64_t bd = 0;
        for (int b = 0; b < 64; b++) if (mask_bits & (UINT64_C(1) << b)) bd += (int64_t)(UINT64_C(1) << (b + 1));
        basis_d[i] = bd;
    }
    for (int k = 0; k < jmp_cnt; k++) {
        int i = (int)rand_below(rng, (uint64_t)basis_cnt);
        int j = (int)rand_below(rng, (uint64_t)(basis_cnt - 1));
        if (j >= i) j++;
        pair_i[k] = i; pair_j[k] = j;
        jmp_d[k] = basis_d[i] + basis_d[j];
    }
    uint64_t pow2[64];
    pow2[0] = g_add(1, 1, &ops);
    for (int b = 1; b < bits_needed; b++) pow2[b] = g_add(pow2[b - 1], pow2[b - 1], &ops);
    for (int i = 0; i < basis_cnt; i++) {
        uint64_t bp = 0; int has_p = 0;
        for (int b = 0; b < bits_needed; b++) {
            if (basis_bits[i] & (UINT64_C(1) << b)) { bp = has_p ? g_add(bp, pow2[b], &ops) : pow2[b]; has_p = 1; }
        }
        basis_p[i] = bp;
    }
    for (int k = 0; k < jmp_cnt; k++) jumps[k] = g_add(basis_p[pair_i[k]], basis_p[pair_j[k]], &ops);
    if (m > 2) {
        /* scale the even table to multiples of m (m even): d -> (m/2) d */
        uint64_t s = (uint64_t)(m / 2);
        for (int k = 0; k < jmp_cnt; k++) { jmp_d[k] *= (int64_t)s; jumps[k] = g_mul_u64(s, jumps[k], &ops); }
    }
    free(basis_bits); free(basis_d); free(basis_p); free(pair_i); free(pair_j);
    *table_ops = ops;
    return 0;
}

static inline uint64_t canon(uint64_t R, uint64_t mix_key, int *inv) {
    uint64_t nR = g_neg(R);
    uint64_t a = splitmix64(nR ^ mix_key);
    uint64_t b = splitmix64(R ^ mix_key);
    if (a < b || (a == b && nR < R)) { *inv = 1; return nR; }
    *inv = 0;
    return R;
}

typedef struct {
    int64_t x;
    uint64_t ops;
    uint64_t restarts;
    uint64_t dps_stored;
    uint64_t cycles;
    uint64_t merges;        /* same-kind DP merges (restarts not from cycles or timeouts) */
    uint64_t setup_ops;
    uint64_t table_ops;
    uint64_t dp_rejected;   /* stores refused by the dp_cap */
    int solved_i;           /* herds of the solving collision, -1 if unsolved */
    int solved_j;
    int solved_same;        /* 1 same sign, 0 opposite */
} HerdWalkResult;

typedef struct {
    uint64_t *pt; int64_t *dist; int *iters; int64_t *old;
} Herd;

/* Herd spec arrays (length H): herd_a, herd_r (-1 unrestricted), herd_cnt (kangaroos), bin_off (H+1
 * offsets into bin_lo/bin_hi/bin_cum). Bins are integer offsets in shifted coordinates. */
static inline void restart_kang(Herd *hd, int idx, int old_len, int kind, const int *herd_a, const int *herd_r,
                                const int *bin_off, const int64_t *bin_lo, const int64_t *bin_hi,
                                const double *bin_cum, int m, const uint64_t *base_pt,
                                uint64_t *rng, int sc, uint64_t *ops) {
    int b0 = bin_off[kind], nb = bin_off[kind + 1] - b0;
    int b = b0;
    if (nb > 1) {
        double v = rand_unit(rng);
        while (b < b0 + nb - 1 && v > bin_cum[b]) b++;
    }
    int64_t d = bin_lo[b] + (int64_t)rand_below(rng, (uint64_t)(bin_hi[b] - bin_lo[b]));
    if (herd_r[kind] >= 0) { int64_t rem = ((d - herd_r[kind]) % m + m) % m; d -= rem; }
    uint64_t scratch = 0;
    uint64_t p;
    if (d >= 0) p = d ? g_mul_u64((uint64_t)d, 1, &scratch) : 0;
    else p = g_neg(g_mul_u64((uint64_t)(-d), 1, &scratch));
    if (base_pt[kind] != 0) p = g_add(p, base_pt[kind], &scratch);
    hd->pt[idx] = p;
    hd->dist[idx] = d;
    *ops += (uint64_t)sc;
    hd->iters[idx] = 0;
    for (int o = 0; o < old_len; o++) hd->old[(size_t)idx * old_len + o] = INT64_MIN;
}

HerdWalkResult solve_herd_c(
    uint64_t N, uint64_t x_secret, uint64_t mix_key, uint64_t seed,
    int kang_cnt, int dp_bits, int jmp_cnt, int old_len, int start_cost, double budget_factor,
    uint64_t dp_cap, int m, int H,
    const int *herd_a, const int *herd_r, const int *herd_cnt, const int *bin_off,
    const int64_t *bin_lo, const int64_t *bin_hi, const double *bin_cum
) {
    HerdWalkResult out; memset(&out, 0, sizeof out); out.x = -1; out.solved_i = out.solved_j = -1;
    uint64_t dummy = 0;
    uint64_t h = g_mul_u64(x_secret, 1, &dummy);
    uint64_t ops = 0;
    if (N <= 64 || N <= (uint64_t)(4 * jmp_cnt)) {
        uint64_t p = 0;
        for (uint64_t x = 0; x < N; x++) {
            if (p == h) { out.x = (int64_t)x; out.ops = ops; return out; }
            p = g_add(p, 1, &ops);
        }
        out.ops = ops; return out;
    }
    if (old_len < 2) old_len = 2;
    if (kang_cnt > 65535) kang_cnt = 65535;
    if (m < 1) m = 1;
    double sq = sqrt((double)N);
    uint64_t dp_mask = (dp_bits > 0) ? ((UINT64_C(1) << dp_bits) - 1) : 0;
    int max_iters = (1 << dp_bits) * 20;
    uint64_t budget = (uint64_t)(budget_factor * sq) + (uint64_t)(8 * kang_cnt + 2 * jmp_cnt);
    uint64_t rng = splitmix64(seed ^ UINT64_C(0xA0761D6478BD642F));
    uint64_t x32 = N >> 5;
    if (x32 < 2) x32 = 2;

    uint64_t pnt_solve = g_add(h, g_mul_u64(x32, 1, &ops), &ops);   /* k' G, k' = x + x32 */
    uint64_t *base_pt = (uint64_t *)calloc((size_t)H, sizeof(uint64_t));   /* -a_i k' G */
    int *kind_of = (int *)malloc((size_t)kang_cnt * sizeof(int));
    int64_t *jmp_d = (int64_t *)malloc((size_t)jmp_cnt * sizeof(int64_t));
    uint64_t *jumps = (uint64_t *)malloc((size_t)jmp_cnt * sizeof(uint64_t));
    uint64_t *neg_jumps = (uint64_t *)malloc((size_t)jmp_cnt * sizeof(uint64_t));
    Herd hd;
    hd.pt = (uint64_t *)malloc((size_t)kang_cnt * sizeof(uint64_t));
    hd.dist = (int64_t *)malloc((size_t)kang_cnt * sizeof(int64_t));
    hd.iters = (int *)calloc((size_t)kang_cnt, sizeof(int));
    hd.old = (int64_t *)malloc((size_t)kang_cnt * (size_t)old_len * sizeof(int64_t));
#define FREE_ALL() do { free(base_pt); free(kind_of); free(jmp_d); free(jumps); free(neg_jumps); \
        free(hd.pt); free(hd.dist); free(hd.iters); free(hd.old); } while (0)
    if (!base_pt || !kind_of || !jmp_d || !jumps || !neg_jumps || !hd.pt || !hd.dist || !hd.iters || !hd.old) {
        FREE_ALL(); return out;
    }
    for (int i = 0; i < H; i++) {
        if (herd_a[i] == 0) base_pt[i] = 0;
        else if (herd_a[i] == 1) base_pt[i] = g_neg(pnt_solve);
        else base_pt[i] = g_neg(g_mul_u64((uint64_t)herd_a[i], pnt_solve, &ops));
    }
    {
        int idx = 0;
        for (int i = 0; i < H; i++) for (int c = 0; c < herd_cnt[i] && idx < kang_cnt; c++) kind_of[idx++] = i;
        while (idx < kang_cnt) kind_of[idx++] = H - 1;
    }
    uint64_t table_ops = 0;
    if (build_jumps(N, kang_cnt, jmp_cnt, m, &rng, jmp_d, jumps, &table_ops) != 0) { FREE_ALL(); return out; }
    ops += table_ops;
    for (int k = 0; k < jmp_cnt; k++) neg_jumps[k] = g_neg(jumps[k]);
    int sc = (start_cost < 0) ? (int)(1.5 * bitlen64(N)) : start_cost;
    if (sc < 1 && start_cost < 0) sc = 1;
    for (int i = 0; i < kang_cnt; i++)
        restart_kang(&hd, i, old_len, kind_of[i], herd_a, herd_r, bin_off, bin_lo, bin_hi, bin_cum, m, base_pt, &rng, sc, &ops);
    uint64_t setup_ops = ops;

    DPTable db; memset(&db, 0, sizeof db);
    size_t est_dps = (size_t)(4.0 * sq / (double)(1ULL << dp_bits)) + 4096;
    if (dp_cap > 0 && est_dps > (size_t)dp_cap * 2 + 4096) est_dps = (size_t)dp_cap * 2 + 4096;
    if (dp_init(&db, est_dps) != 0) { FREE_ALL(); return out; }

    uint64_t restarts = 0, cycles = 0, merges = 0, dp_rejected = 0;
#define RETURN(_x, _i, _j, _same) do { \
        out.x = (_x); out.ops = ops; out.restarts = restarts; out.dps_stored = db.count; out.cycles = cycles; \
        out.merges = merges; out.setup_ops = setup_ops; out.table_ops = table_ops; out.dp_rejected = dp_rejected; \
        out.solved_i = (_i); out.solved_j = (_j); out.solved_same = (_same); \
        dp_free(&db); FREE_ALL(); return out; } while (0)

    while (ops < budget) {
        for (int idx = 0; idx < kang_cnt; idx++) {
            if (ops >= budget) break;
            size_t base = (size_t)idx * old_len;
            int64_t d = hd.dist[idx];
            int it = hd.iters[idx];
            int kind = kind_of[idx];
            int timeout_hit = (it > max_iters);
            int inv = 0;
            uint64_t x_rep = canon(hd.pt[idx], mix_key, &inv);
            int cyc = 0;
            if (!timeout_hit) {
                int n = it < old_len ? it : old_len;
                for (int o = 0; o < n; o++) if (hd.old[base + o] == d) { cyc = 1; break; }
            }
            if (cyc) cycles++;
            if (timeout_hit || cyc) {
                restarts++;
                restart_kang(&hd, idx, old_len, kind, herd_a, herd_r, bin_off, bin_lo, bin_hi, bin_cum, m, base_pt, &rng, sc, &ops);
                continue;
            }
            hd.old[base + (size_t)(it % old_len)] = d;
            hd.iters[idx] = it + 1;
            int j = (int)((splitmix64(x_rep ^ mix_key) >> 32) % (uint64_t)jmp_cnt);
            uint64_t add_p = inv ? neg_jumps[j] : jumps[j];
            int64_t delta = inv ? -jmp_d[j] : jmp_d[j];
            hd.pt[idx] = g_add(hd.pt[idx], add_p, &ops);
            d += delta;
            hd.dist[idx] = d;
            int dinv = 0;
            x_rep = canon(hd.pt[idx], mix_key, &dinv);
            if ((splitmix64(x_rep ^ mix_key) & dp_mask) != 0) continue;

            DPEntry *seen = dp_find(&db, x_rep);
            if (seen) {
                int kj = seen->kind;
                int64_t e = seen->e;
                int ai = herd_a[kind], aj = herd_a[kj];
                if (!(kj == kind && e == d)) {
                    /* same sign: (ai - aj) k' = d - e; opposite: (ai + aj) k' = d + e */
                    int cs[2] = {ai - aj, ai + aj};
                    int64_t vs[2] = {d - e, d + e};
                    for (int c = 0; c < 2; c++) {
                        if (cs[c] == 0) continue;
                        int64_t cc = cs[c], v = vs[c];
                        if (cc < 0) { cc = -cc; v = -v; }
                        if (v % cc != 0) continue;
                        int64_t kp = v / cc;
                        int64_t cand = kp - (int64_t)x32;
                        if (cand >= 0 && (uint64_t)cand < N) {
                            if (g_mul_u64((uint64_t)cand, 1, &ops) == h) RETURN(cand, kind, kj, c == 0);
                        }
                    }
                }
                if (kj == kind && e == d && seen->owner == (uint16_t)idx) cycles++;
                else merges++;
                restarts++;
                restart_kang(&hd, idx, old_len, kind, herd_a, herd_r, bin_off, bin_lo, bin_hi, bin_cum, m, base_pt, &rng, sc, &ops);
            } else {
                if (dp_cap == 0 || db.count < dp_cap) dp_insert(&db, x_rep, d, (uint8_t)kind, (uint16_t)idx);
                else dp_rejected++;
                hd.iters[idx] = 0;
                for (int o = 0; o < old_len; o++) hd.old[base + o] = INT64_MIN;
            }
        }
    }
    out.ops = ops; out.restarts = restarts; out.dps_stored = db.count; out.cycles = cycles; out.merges = merges;
    out.setup_ops = setup_ops; out.table_ops = table_ops; out.dp_rejected = dp_rejected;
    dp_free(&db); FREE_ALL();
    return out;
#undef RETURN
#undef FREE_ALL
}
