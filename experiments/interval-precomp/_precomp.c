#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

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
    while (1) {
        uint64_t r = next_u64(state);
        if (r >= threshold) return r % bound;
    }
}

static inline uint64_t g_add(uint64_t a, uint64_t b, uint64_t *ops) {
    (*ops)++;
    uint64_t s = a + b;
    return (s >= Q) ? (s - Q) : s;
}

static inline uint64_t g_neg(uint64_t a) {
    return a ? (Q - a) : 0;
}

static inline uint64_t canonical_pt(uint64_t a, int *negated) {
    uint64_t na = g_neg(a);
    if (na < a) {
        *negated = 1;
        return na;
    }
    *negated = 0;
    return a;
}

static inline int bitlen64(uint64_t k) {
    return k ? (64 - __builtin_clzll(k)) : 0;
}

static inline uint64_t g_mul_int64(int64_t k, uint64_t a, uint64_t *ops) {
    int64_t rem = k % (int64_t)Q;
    if (rem < 0) rem += (int64_t)Q;
    uint64_t ku = (uint64_t)rem;
    if (ops) {
        int bl = bitlen64(ku);
        int cost = (int)(1.5 * bl);
        if (cost < 1) cost = 1;
        *ops += (uint64_t)cost;
    }
    return (uint64_t)(((__uint128_t)ku * (__uint128_t)a) % Q);
}

typedef struct {
    uint64_t key;
    int64_t dist;
    uint64_t weight; /* Bernstein-Lange usefulness: sum of walk lengths + 4W per walk */
    uint64_t hits;   /* number of precomputation walks that reached this DP */
} DPEntry;

/* Build statistics, read with get_build_stats(). Indices: */
enum {
    ST_WALKS = 0,       /* walks started */
    ST_WALKS_NEW,       /* walks that ended at a DP not yet in the pool */
    ST_WALKS_DUP,       /* walks that ended at a DP already in the pool */
    ST_WALKS_ABORT,     /* walks that hit the walk cap without reaching a DP */
    ST_WALKS_CUT,       /* walks cut short because the ops budget ran out */
    ST_OPS_NEW,         /* ops (start multiplication included) in ST_WALKS_NEW walks */
    ST_OPS_DUP,         /* ops in ST_WALKS_DUP walks */
    ST_OPS_ABORT,       /* ops in ST_WALKS_ABORT walks */
    ST_OPS_CUT,         /* ops in ST_WALKS_CUT walks */
    ST_OPS_SETUP,       /* ops for the jump table */
    ST_POOL,            /* distinct DPs found before selection */
    ST_CAP_HIT,         /* 1 if the build stopped because the entry cap was reached */
    ST_NSTATS
};

typedef struct {
    DPEntry *entries;
    size_t cap;
    size_t count;
    int dp_bits;
    uint64_t dp_mask;
    uint64_t gen;
    uint64_t N;
    int use_neg;
    int jmp_cnt;
    int64_t *jmp_d;
    uint64_t *jmp_p;
    uint64_t precomp_ops;
    int walk_cap_mult;            /* walk cap = dp_len * walk_cap_mult + 64 (build and query) */
    uint64_t stats[ST_NSTATS];
} PrecompTable;

static inline size_t ht_hash(uint64_t key, size_t mask) {
    return (size_t)(splitmix64(key) & mask);
}

static int ht_insert(PrecompTable *tbl, uint64_t key, int64_t dist, size_t *out_idx) {
    size_t mask = tbl->cap - 1;
    size_t idx = ht_hash(key, mask);
    while (1) {
        if (tbl->entries[idx].key == EMPTY_KEY) {
            tbl->entries[idx].key = key;
            tbl->entries[idx].dist = dist;
            tbl->entries[idx].weight = 0;
            tbl->entries[idx].hits = 0;
            tbl->count++;
            if (out_idx) *out_idx = idx;
            return 1;
        }
        if (tbl->entries[idx].key == key) {
            if (out_idx) *out_idx = idx;
            return 0; /* already present */
        }
        idx = (idx + 1) & mask;
    }
}

static int cmp_weight_desc(const void *a, const void *b) {
    const DPEntry *x = (const DPEntry *)a;
    const DPEntry *y = (const DPEntry *)b;
    if (x->weight != y->weight) return (x->weight > y->weight) ? -1 : 1;
    if (x->key != y->key) return (x->key < y->key) ? -1 : 1;
    return 0;
}

static int ht_lookup(const PrecompTable *tbl, uint64_t key, int64_t *out_dist) {
    size_t mask = tbl->cap - 1;
    size_t idx = ht_hash(key, mask);
    while (1) {
        uint64_t k = tbl->entries[idx].key;
        if (k == EMPTY_KEY) return 0;
        if (k == key) {
            *out_dist = tbl->entries[idx].dist;
            return 1;
        }
        idx = (idx + 1) & mask;
    }
}

static inline int is_dp(uint64_t pt, uint64_t dp_mask) {
    return (splitmix64(pt) & dp_mask) == 0;
}

/* Build a precomputed table of distinguished points (DPs).
 * If use_neg == 0: tame walks start uniformly in [-N/2, N/2).
 * If use_neg == 1: tame walks start uniformly in [0, N/2) and walk on canonical_pt(pt).
 *
 * Stop rule:
 *   budget_ops == 0: stop once the pool holds `cap_T` distinct DPs (the 2026-11-18 rule).
 *   budget_ops  > 0: stop once the precomputation has spent `budget_ops` group ops (a walk
 *                    in progress is cut and its partial work is counted but not stored), or
 *                    once the pool holds `cap_T` DPs (ST_CAP_HIT is then set).
 * Selection:
 *   keep_T == 0: keep every DP found.
 *   keep_T  > 0: keep the keep_T DPs with the largest Bernstein-Lange weight (total length of
 *                all walks reaching the DP plus 4 * 2^dp_bits per walk), ties by key.
 * walk_cap_mult: a walk with no DP after dp_len * walk_cap_mult + 64 steps is abandoned; the
 *                same cap is the restart length of the query walk (16 in the 2026-11-18 code).
 */
PrecompTable *build_table_ex(uint64_t gen, uint64_t N, size_t cap_T, int dp_bits,
                             uint64_t mean_jump, int jmp_cnt, int use_neg, uint64_t seed,
                             uint64_t budget_ops, size_t keep_T, int walk_cap_mult) {
    PrecompTable *tbl = (PrecompTable *)calloc(1, sizeof(PrecompTable));
    if (!tbl) return NULL;
    if (walk_cap_mult < 1) walk_cap_mult = 16;

    size_t cap = 16;
    while (cap < cap_T * 2) cap <<= 1;
    tbl->entries = (DPEntry *)malloc(cap * sizeof(DPEntry));
    if (!tbl->entries) { free(tbl); return NULL; }
    for (size_t i = 0; i < cap; i++) tbl->entries[i].key = EMPTY_KEY;

    tbl->cap = cap;
    tbl->count = 0;
    tbl->dp_bits = dp_bits;
    tbl->dp_mask = (dp_bits >= 64) ? UINT64_MAX : ((UINT64_C(1) << dp_bits) - 1);
    tbl->gen = gen;
    tbl->N = N;
    tbl->use_neg = use_neg;
    tbl->jmp_cnt = jmp_cnt;
    tbl->walk_cap_mult = walk_cap_mult;
    tbl->jmp_d = (int64_t *)malloc((size_t)jmp_cnt * sizeof(int64_t));
    tbl->jmp_p = (uint64_t *)malloc((size_t)jmp_cnt * sizeof(uint64_t));
    if (!tbl->jmp_d || !tbl->jmp_p) {
        free(tbl->jmp_d); free(tbl->jmp_p); free(tbl->entries); free(tbl);
        return NULL;
    }

    uint64_t ops = 0;
    uint64_t rng = seed ? seed : 1;

    /* Build jump table with mean ~ mean_jump */
    uint64_t max_j = mean_jump * 2;
    if (max_j < 2) max_j = 2;
    for (int i = 0; i < jmp_cnt; i++) {
        int64_t d = (int64_t)(1 + rand_below(&rng, max_j));
        tbl->jmp_d[i] = d;
        tbl->jmp_p[i] = g_mul_int64(d, gen, &ops);
    }
    tbl->stats[ST_OPS_SETUP] = ops;

    uint64_t dp_len = UINT64_C(1) << dp_bits;
    uint64_t max_walk = dp_len * (uint64_t)walk_cap_mult + 64;
    uint64_t half_N = N / 2;
    uint64_t jmp_mask = (uint64_t)(jmp_cnt - 1);

    uint64_t max_attempts = cap_T * 32 + 1024;
    uint64_t attempts = 0;
    int budget_out = 0;

    while (tbl->count < cap_T && attempts < max_attempts) {
        if (budget_ops && ops >= budget_ops) { budget_out = 1; break; }
        attempts++;
        tbl->stats[ST_WALKS]++;
        uint64_t ops_walk0 = ops;
        int64_t d;
        if (use_neg) {
            d = (int64_t)rand_below(&rng, half_N > 0 ? half_N : 1);
        } else {
            d = (int64_t)rand_below(&rng, N) - (int64_t)half_N;
        }
        uint64_t pt = g_mul_int64(d, gen, &ops);
        if (use_neg) {
            int neg = 0;
            pt = canonical_pt(pt, &neg);
            if (neg) d = -d;
        }

        uint64_t prev_pt = UINT64_MAX;
        uint64_t prev2_pt = UINT64_MAX;
        int outcome = 0; /* 0 aborted, 1 new DP, 2 duplicate DP, 3 cut by budget */
        for (uint64_t step = 0; step < max_walk; step++) {
            if (is_dp(pt, tbl->dp_mask)) {
                size_t slot = 0;
                outcome = ht_insert(tbl, pt, d, &slot) ? 1 : 2;
                tbl->entries[slot].hits++;
                tbl->entries[slot].weight += step + 4 * dp_len;
                break;
            }
            if (budget_ops && ops >= budget_ops) { outcome = 3; break; }
            uint64_t jidx = splitmix64(pt) & jmp_mask;
            uint64_t next_pt = g_add(pt, tbl->jmp_p[jidx], &ops);
            int64_t next_d = d + tbl->jmp_d[jidx];

            if (use_neg) {
                int neg = 0;
                next_pt = canonical_pt(next_pt, &neg);
                if (neg) next_d = -next_d;
                /* Immediate 2-cycle / 3-cycle escape during precomp */
                if (next_pt == prev_pt || next_pt == prev2_pt) {
                    jidx = (jidx + 1) & jmp_mask;
                    next_pt = g_add(pt, tbl->jmp_p[jidx], &ops);
                    next_d = d + tbl->jmp_d[jidx];
                    next_pt = canonical_pt(next_pt, &neg);
                    if (neg) next_d = -next_d;
                }
            }
            prev2_pt = prev_pt;
            prev_pt = pt;
            pt = next_pt;
            d = next_d;
        }
        uint64_t wops = ops - ops_walk0;
        switch (outcome) {
            case 1: tbl->stats[ST_WALKS_NEW]++;   tbl->stats[ST_OPS_NEW] += wops;   break;
            case 2: tbl->stats[ST_WALKS_DUP]++;   tbl->stats[ST_OPS_DUP] += wops;   break;
            case 3: tbl->stats[ST_WALKS_CUT]++;   tbl->stats[ST_OPS_CUT] += wops;   break;
            default: tbl->stats[ST_WALKS_ABORT]++; tbl->stats[ST_OPS_ABORT] += wops; break;
        }
        if (outcome == 3) { budget_out = 1; break; }
    }
    tbl->stats[ST_POOL] = tbl->count;
    tbl->stats[ST_CAP_HIT] = (budget_ops && !budget_out && tbl->count >= cap_T) ? 1 : 0;

    if (keep_T > 0 && tbl->count > keep_T) {
        DPEntry *pool = (DPEntry *)malloc(tbl->count * sizeof(DPEntry));
        size_t ncap = 16;
        while (ncap < keep_T * 2) ncap <<= 1;
        DPEntry *ne = pool ? (DPEntry *)malloc(ncap * sizeof(DPEntry)) : NULL;
        if (!pool || !ne) {
            free(pool); free(ne);
            free(tbl->entries); free(tbl->jmp_d); free(tbl->jmp_p); free(tbl);
            return NULL;
        }
        size_t n = 0;
        for (size_t i = 0; i < tbl->cap; i++)
            if (tbl->entries[i].key != EMPTY_KEY) pool[n++] = tbl->entries[i];
        qsort(pool, n, sizeof(DPEntry), cmp_weight_desc);
        for (size_t i = 0; i < ncap; i++) ne[i].key = EMPTY_KEY;
        free(tbl->entries);
        tbl->entries = ne;
        tbl->cap = ncap;
        tbl->count = 0;
        for (size_t i = 0; i < keep_T; i++) {
            size_t slot = 0;
            ht_insert(tbl, pool[i].key, pool[i].dist, &slot);
            tbl->entries[slot].weight = pool[i].weight;
            tbl->entries[slot].hits = pool[i].hits;
        }
        free(pool);
    }

    tbl->precomp_ops = ops;
    return tbl;
}

/* The 2026-11-18 entry point: stop at target_T distinct DPs, keep all, walk cap 16. */
PrecompTable *build_table(uint64_t gen, uint64_t N, size_t target_T, int dp_bits,
                          uint64_t mean_jump, int jmp_cnt, int use_neg, uint64_t seed) {
    return build_table_ex(gen, N, target_T, dp_bits, mean_jump, jmp_cnt, use_neg, seed,
                          0, 0, 16);
}

void get_build_stats(const PrecompTable *tbl, uint64_t *out, int n) {
    for (int i = 0; i < n; i++) out[i] = (tbl && i < ST_NSTATS) ? tbl->stats[i] : 0;
}

uint64_t get_entry_weight(const PrecompTable *tbl, uint64_t key, uint64_t *out_hits) {
    size_t mask = tbl->cap - 1;
    size_t idx = ht_hash(key, mask);
    while (1) {
        uint64_t k = tbl->entries[idx].key;
        if (k == EMPTY_KEY) { if (out_hits) *out_hits = 0; return 0; }
        if (k == key) { if (out_hits) *out_hits = tbl->entries[idx].hits; return tbl->entries[idx].weight; }
        idx = (idx + 1) & mask;
    }
}

/* Copy up to n stored DP keys into out (any order); returns the number copied. */
size_t get_table_keys(const PrecompTable *tbl, uint64_t *out, size_t n) {
    size_t m = 0;
    for (size_t i = 0; i < tbl->cap && m < n; i++)
        if (tbl->entries[i].key != EMPTY_KEY) out[m++] = tbl->entries[i].key;
    return m;
}

void free_table(PrecompTable *tbl) {
    if (!tbl) return;
    free(tbl->entries);
    free(tbl->jmp_d);
    free(tbl->jmp_p);
    free(tbl);
}

uint64_t get_precomp_ops(const PrecompTable *tbl) {
    return tbl ? tbl->precomp_ops : 0;
}

size_t get_table_count(const PrecompTable *tbl) {
    return tbl ? tbl->count : 0;
}

/* Solve for k in [0, N) given target = k * gen.
 * Returns 1 on success (with *out_k = k), 0 on failure.
 * *out_ops receives total group ops spent in this query.
 */
int solve_target(const PrecompTable *tbl, uint64_t target, uint64_t max_ops,
                 uint64_t seed, uint64_t *out_k, uint64_t *out_ops) {
    uint64_t ops = 0;
    uint64_t rng = seed ? seed : 1;
    uint64_t half_N = tbl->N / 2;
    uint64_t jmp_mask = (uint64_t)(tbl->jmp_cnt - 1);
    uint64_t dp_len = UINT64_C(1) << tbl->dp_bits;
    uint64_t restart_len = dp_len * (uint64_t)tbl->walk_cap_mult + 64;

    /* Shift target to centered interval [-N/2, N/2): P0 = target - half_N * gen */
    uint64_t neg_shift = g_neg(g_mul_int64((int64_t)half_N, tbl->gen, &ops));
    uint64_t p_center = g_add(target, neg_shift, &ops);

    uint64_t pt = p_center;
    int64_t d = 0;
    int sign = 1; /* tracks whether current pt = sign * p_center + d * gen */

    if (tbl->use_neg) {
        int neg = 0;
        pt = canonical_pt(pt, &neg);
        if (neg) sign = -1;
    }

    uint64_t steps_since_restart = 0;
    uint64_t prev_pt = UINT64_MAX;
    uint64_t prev2_pt = UINT64_MAX;

    while (ops < max_ops) {
        if (is_dp(pt, tbl->dp_mask)) {
            int64_t tbl_d = 0;
            if (ht_lookup(tbl, pt, &tbl_d)) {
                /* In plain mode: pt = p_center + d*G = tbl_d*G => k' = tbl_d - d
                 * In neg mode: pt = sign*p_center + d*G = +/- tbl_d*G
                 *   => sign*k' + d = +/- tbl_d => k' = sign*(+/- tbl_d - d)
                 */
                int64_t cands[2];
                int ncands = 1;
                if (tbl->use_neg) {
                    cands[0] = (int64_t)sign * (tbl_d - d);
                    cands[1] = (int64_t)sign * (-tbl_d - d);
                    ncands = 2;
                } else {
                    cands[0] = tbl_d - d;
                }
                for (int c = 0; c < ncands; c++) {
                    int64_t k_cand = cands[c] + (int64_t)half_N;
                    if (k_cand >= 0 && (uint64_t)k_cand < tbl->N) {
                        uint64_t check = g_mul_int64(k_cand, tbl->gen, &ops);
                        if (check == target) {
                            *out_k = (uint64_t)k_cand;
                            *out_ops = ops;
                            return 1;
                        }
                    }
                }
            }
            /* Collision miss or false DP without table hit: restart at random small offset */
            if (steps_since_restart > 0) {
                uint64_t span = (tbl->N / 8) + 1;
                int64_t r_off = (int64_t)rand_below(&rng, span) - (int64_t)(span / 2);
                uint64_t r_pt = g_mul_int64(r_off, tbl->gen, &ops);
                pt = g_add(p_center, r_pt, &ops);
                d = r_off;
                sign = 1;
                if (tbl->use_neg) {
                    int neg = 0;
                    pt = canonical_pt(pt, &neg);
                    if (neg) { sign = -1; d = -d; }
                }
                steps_since_restart = 0;
                prev_pt = UINT64_MAX;
                prev2_pt = UINT64_MAX;
                continue;
            }
        }

        if (steps_since_restart >= restart_len) {
            uint64_t span = (tbl->N / 8) + 1;
            int64_t r_off = (int64_t)rand_below(&rng, span) - (int64_t)(span / 2);
            uint64_t r_pt = g_mul_int64(r_off, tbl->gen, &ops);
            pt = g_add(p_center, r_pt, &ops);
            d = r_off;
            sign = 1;
            if (tbl->use_neg) {
                int neg = 0;
                pt = canonical_pt(pt, &neg);
                if (neg) { sign = -1; d = -d; }
            }
            steps_since_restart = 0;
            prev_pt = UINT64_MAX;
            prev2_pt = UINT64_MAX;
            continue;
        }

        uint64_t jidx = splitmix64(pt) & jmp_mask;
        uint64_t next_pt = g_add(pt, tbl->jmp_p[jidx], &ops);
        int64_t next_d = d + tbl->jmp_d[jidx];
        int next_sign = sign;

        if (tbl->use_neg) {
            int neg = 0;
            next_pt = canonical_pt(next_pt, &neg);
            if (neg) { next_sign = -next_sign; next_d = -next_d; }
            if (next_pt == prev_pt || next_pt == prev2_pt) {
                jidx = (jidx + 1) & jmp_mask;
                next_pt = g_add(pt, tbl->jmp_p[jidx], &ops);
                next_d = d + tbl->jmp_d[jidx];
                next_sign = sign;
                next_pt = canonical_pt(next_pt, &neg);
                if (neg) { next_sign = -next_sign; next_d = -next_d; }
            }
        }

        prev2_pt = prev_pt;
        prev_pt = pt;
        pt = next_pt;
        d = next_d;
        sign = next_sign;
        steps_since_restart++;
    }

    *out_ops = ops;
    return 0;
}
