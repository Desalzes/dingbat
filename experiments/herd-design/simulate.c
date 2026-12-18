/* Idealized point-collision simulation of a multi-herd start design (Stage B, PROJECT.md).
 *
 * Each step picks a herd by weight, draws an integer offset d from the herd's piecewise-constant
 * density (bin edges scaled to N, residue r mod m enforced), and records the negation class
 * |d - a k| together with (herd, d). The trial ends at the first useful collision: two records of
 * the same class with (a_i - a_j) k = d_i - d_j (same sign) or (a_i + a_j) k = d_i + d_j (opposite
 * sign) with a non-zero coefficient. Same-point duplicates and zero-coefficient matches count
 * nothing (they are merges in the real walk). The secret k is uniform on [0, N) and derived from
 * the trial seed alone, so designs run on identical secrets with identical seeds.
 *
 * Usage: simulate <design.spec> <bits> <trials> <seed0> <out.bin>
 * design.spec (text): line 1 "m H"; then per herd: "a r w nbins" followed by nbins lines
 * "edge_lo edge_hi prob" (edges as fractions of N; r = -1 for unrestricted).
 * out.bin: trials records of {uint64 steps; int32 herd_i; int32 herd_j; int32 same_sign; int32 pad}.
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static inline uint64_t splitmix64(uint64_t z) {
    z += UINT64_C(0x9E3779B97F4A7C15);
    z = (z ^ (z >> 30)) * UINT64_C(0xBF58476D1CE4E5B9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94D049BB133111EB);
    return z ^ (z >> 31);
}
static inline uint64_t next_u64(uint64_t *s) { *s += UINT64_C(0x9E3779B97F4A7C15); return splitmix64(*s); }
static inline uint64_t rand_below(uint64_t *s, uint64_t bound) {
    if (bound <= 1) return 0;
    uint64_t threshold = (-bound) % bound;
    for (;;) { uint64_t r = next_u64(s); if (r >= threshold) return r % bound; }
}
static inline double rand_unit(uint64_t *s) { return (double)(next_u64(s) >> 11) * (1.0 / 9007199254740992.0); }

typedef struct {
    int a, r;
    double w;
    int nb;
    int64_t *lo, *hi;     /* integer bin edges */
    double *cum;          /* cumulative bin probabilities */
} HerdSpec;

typedef struct { uint64_t key; int64_t d; int32_t herd; int32_t stamp; } Slot;

int main(int argc, char **argv) {
    if (argc != 6) { fprintf(stderr, "usage: simulate design.spec bits trials seed0 out.bin\n"); return 2; }
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror("spec"); return 2; }
    int bits = atoi(argv[2]);
    long trials = atol(argv[3]);
    uint64_t seed0 = strtoull(argv[4], NULL, 10);
    uint64_t N = UINT64_C(1) << bits;
    int m, H;
    if (fscanf(f, "%d %d", &m, &H) != 2) { fprintf(stderr, "bad spec\n"); return 2; }
    HerdSpec *hs = calloc(H, sizeof(HerdSpec));
    double *wcum = calloc(H, sizeof(double));
    double wsum = 0;
    for (int i = 0; i < H; i++) {
        if (fscanf(f, "%d %d %lf %d", &hs[i].a, &hs[i].r, &hs[i].w, &hs[i].nb) != 4) { fprintf(stderr, "bad herd\n"); return 2; }
        hs[i].lo = malloc(hs[i].nb * sizeof(int64_t));
        hs[i].hi = malloc(hs[i].nb * sizeof(int64_t));
        hs[i].cum = malloc(hs[i].nb * sizeof(double));
        double c = 0;
        for (int b = 0; b < hs[i].nb; b++) {
            double elo, ehi, p;
            if (fscanf(f, "%lf %lf %lf", &elo, &ehi, &p) != 3) { fprintf(stderr, "bad bin\n"); return 2; }
            hs[i].lo[b] = (int64_t)llround(elo * (double)N);
            hs[i].hi[b] = (int64_t)llround(ehi * (double)N);
            if (hs[i].hi[b] <= hs[i].lo[b]) hs[i].hi[b] = hs[i].lo[b] + 1;
            c += p;
            hs[i].cum[b] = c;
        }
        for (int b = 0; b < hs[i].nb; b++) hs[i].cum[b] /= c;
        wsum += hs[i].w;
        wcum[i] = wsum;
    }
    for (int i = 0; i < H; i++) wcum[i] /= wsum;
    fclose(f);

    FILE *out = fopen(argv[5], "wb");
    if (!out) { perror("out"); return 2; }
    size_t cap = 1;
    double expect = 4.0 * sqrt((double)N);
    while ((double)cap < 2.0 * expect) cap <<= 1;
    if (cap < 4096) cap = 4096;
    Slot *tab = calloc(cap, sizeof(Slot));
    size_t mask = cap - 1;

    for (long t = 0; t < trials; t++) {
        uint64_t seed = seed0 + (uint64_t)t;
        uint64_t ks = splitmix64(seed ^ UINT64_C(0xC0FFEE1234567890));
        int64_t k = (int64_t)rand_below(&ks, N);
        uint64_t rs = splitmix64(seed ^ UINT64_C(0xA0761D6478BD642F));
        int32_t stamp = (int32_t)(t + 1);
        uint64_t steps = 0;
        int hi_res = -1, hj_res = -1, same_res = 0;
        for (;;) {
            steps++;
            double u = rand_unit(&rs);
            int i = 0;
            while (i < H - 1 && u > wcum[i]) i++;
            HerdSpec *h = &hs[i];
            double v = rand_unit(&rs);
            int b = 0;
            while (b < h->nb - 1 && v > h->cum[b]) b++;
            int64_t d = h->lo[b] + (int64_t)rand_below(&rs, (uint64_t)(h->hi[b] - h->lo[b]));
            if (h->r >= 0) {
                int64_t rem = ((d - h->r) % m + m) % m;
                d -= rem;
            }
            int64_t pos = d - (int64_t)h->a * k;
            uint64_t key = (uint64_t)(pos < 0 ? -pos : pos) + 1;   /* class |pos|, +1 so 0 is unused */
            size_t idx = (size_t)splitmix64(key) & mask;
            int done = 0;
            for (;;) {
                Slot *s = &tab[idx];
                if (s->stamp != stamp) {
                    s->stamp = stamp; s->key = key; s->d = d; s->herd = i;
                    break;
                }
                if (s->key == key) {
                    HerdSpec *hj = &hs[s->herd];
                    int64_t posj = s->d - (int64_t)hj->a * k;
                    if (s->herd == i && s->d == d) break;          /* same point: merge, useless */
                    int same = (posj == pos);
                    int c = same ? (h->a - hj->a) : (h->a + hj->a);
                    if (c != 0) {
                        int64_t v = same ? (d - s->d) : (d + s->d);
                        if (v != (int64_t)c * k) { fprintf(stderr, "internal: relation mismatch\n"); return 3; }
                        done = 1; hi_res = i; hj_res = s->herd; same_res = same;
                    }
                    break;   /* zero coefficient: useless, keep the stored record */
                }
                idx = (idx + 1) & mask;
            }
            if (done) break;
            if (steps > 64 * (uint64_t)sqrt((double)N) + 1000000) { fprintf(stderr, "runaway trial\n"); return 4; }
        }
        struct { uint64_t steps; int32_t hi, hj, same, pad; } rec = {steps, hi_res, hj_res, same_res, 0};
        fwrite(&rec, sizeof rec, 1, out);
    }
    fclose(out);
    return 0;
}
