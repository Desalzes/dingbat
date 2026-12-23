\p 19

/* Audit the n -> 2n quadratic twist across ALL odd squarefree rank-2 curves
 * with 2-primary |Sha| >= 4 for 1 <= n <= 100000 (n = 1, 3 mod 8).
 *
 * Method:
 *   1. Exact Tunnell ternary-form sieve up to NMAX = 100000 for both:
 *        - odd n:  2*A[n] == B[n]  <=> L(E_n, 1) = 0
 *        - even 2n: 2*C[n] == D[n] <=> L(E_{2n}, 1) = 0
 *   2. Run ellrank(E_n, 0) on all odd L(E_n, 1) = 0 curves and keep all
 *      s_2(E_n) = b2 + s >= 4 candidates (100% of 2-primary |Sha| >= 4 hits).
 *   3. Resolve E_n and its twist E_{2n}, classify every transition
 *      (r(n), |Sha(n)|, b2, s) -> (r(2n), |Sha(2n)|, b2', s'),
 *      split by prime mod-8 signature (especially p1*p2 with p_i = 1 mod 8),
 *      and record regulator ratios R(2n)/R(n) for rank-2 -> rank-2 jumps.
 */

fmt_fac(n) =
{
  my(f = factor(n)[, 1], s = "");
  for(i = 1, #f,
    my(p = f[i]);
    if(i > 1, s = Str(s, " * "));
    s = Str(s, p, "(", p % 8, ")");
  );
  s;
};

is_p1p2_mod8(n) =
{
  my(f = factor(n)[, 1]);
  #f == 2 && f[1] % 8 == 1 && f[2] % 8 == 1;
};

mod8_sig(n) =
{
  my(f = factor(n)[, 1], c1 = 0, c3 = 0, c5 = 0, c7 = 0);
  for(i = 1, #f,
    my(r = f[i] % 8);
    if(r == 1, c1++, if(r == 3, c3++, if(r == 5, c5++, c7++)));
  );
  Str("1:", c1, " 3:", c3, " 5:", c5, " 7:", c7);
};

inc_map(~M, k) =
{
  if(mapisdefined(M, k), mapput(M, k, mapget(M, k) + 1), mapput(M, k, 1));
};

analyze_curve(n, tunnell_zero) =
{
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(bsd = ellbsd(En));
  my(r, Lstar);

  if(!tunnell_zero,
    r = 0;
    Lstar = elllseries(En, 1);
    if(abs(Lstar) < 1e-6,
      my(ar = ellanalyticrank(En));
      r = ar[1]; Lstar = ar[2] / r!;
    );
  ,
    my(ar = ellanalyticrank(En));
    r = ar[1]; Lstar = ar[2] / r!;
  );

  my(res = ellrank(En, 0));
  my(pts = res[4], eff_used = 0);
  if(r > 0 && #pts < r,
    for(eff = 1, 2,
      eff_used = eff;
      res = ellrank(En, eff);
      pts = res[4];
      if(#pts >= r, break);
    );
  );

  my(rmin = res[1], rmax = res[2], s = res[3], s2 = rmax + s);
  my(reg = -1.0, sha_an = -1.0, sha_int = -1, resolved = 0);
  if(r == 0,
    resolved = 1;
    reg = 1.0;
    sha_an = Lstar / bsd;
    my(k = round(sqrt(max(0.0, sha_an))));
    if(abs(sha_an - k^2) < 1e-2, sha_int = k^2);
  ,
    if(#pts >= r,
      resolved = 1;
      pts = iferr(ellsaturation(En, pts[1..r], 50), err, pts[1..r]);
      reg = matdet(ellheightmatrix(En, pts));
      sha_an = Lstar / (bsd * reg);
      my(k = round(sqrt(max(0.0, sha_an))));
      if(abs(sha_an - k^2) < 1e-2, sha_int = k^2);
    );
  );
  [r, resolved, sha_int, sha_an, reg, rmin, rmax, s, s2, eff_used];
};

{
NMAX = 100000;
t0 = getwalltime();

A = vector(NMAX, k, 0);
B = vector(NMAX, k, 0);
C = vector(NMAX, k, 0);
D = vector(NMAX, k, 0);

/* Odd n: A[n] = #{2x^2 + y^2 + 32z^2 = n}, B[n] = #{2x^2 + y^2 + 8z^2 = n} */
for(x = 0, sqrtint(NMAX \ 2),
  my(wx = if(x == 0, 1, 2), x2 = 2 * x^2);
  for(y = 0, sqrtint(NMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((NMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        B[v] += wxy * wz;
        if(z % 2 == 0, A[v] += wxy * wz);
      );
    );
  );
);

/* Even 2n (n odd): C[n] = #{4x^2 + y^2 + 32z^2 = n}, D[n] = #{4x^2 + y^2 + 8z^2 = n} */
for(x = 0, sqrtint(NMAX \ 4),
  my(wx = if(x == 0, 1, 2), x2 = 4 * x^2);
  for(y = 0, sqrtint(NMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((NMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        D[v] += wxy * wz;
        if(z % 2 == 0, C[v] += wxy * wz);
      );
    );
  );
);

odd_zero = List();
for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 3, next);
  if(!issquarefree(n), next);
  if(2 * A[n] == B[n], listput(odd_zero, n));
);
printf("Tunnell sieve done in %d ms | Odd L(E_n,1)=0 candidates (1..%d): %d\n",
       getwalltime() - t0, NMAX, #odd_zero);

/* Stage 1: Filter to s_2(E_n) = b2 + s >= 4 */
t1 = getwalltime();
cands_s4 = List();
for(i = 1, #odd_zero,
  my(n = odd_zero[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 0));
  if(res[2] + res[3] >= 4, listput(cands_s4, n));
);
printf("Stage 1 (ellrank eff=0) done in %d ms | Odd s_2(E_n) >= 4 candidates: %d\n",
       getwalltime() - t1, #cands_s4);

/* Stage 2: Resolve E_n and E_{2n} for every odd s_2 >= 4 candidate */
t2 = getwalltime();
trans_all = Map();
trans_p1p2 = Map();
trans_other = Map();
sha4_count = 0;
sha16_count = 0;
other_s4_count = 0;
p1p2_total = 0;
other_total = 0;

big_jumps = List();
r2_r2_sha16 = List();
r0_sha64 = List();
r4_twists = List();

for(i = 1, #cands_s4,
  my(n = cands_s4[i]);
  my(a = analyze_curve(n, 1));
  my(rn = a[1], resn = a[2], shan = a[3], regn = a[5], b2n = a[7], sn = a[8], s2n = a[9]);

  if(rn != 2 || !resn || shan < 4,
    other_s4_count++;
    next;
  );

  if(shan == 4, sha4_count++, if(shan == 16, sha16_count++));

  my(tz2 = (2 * C[n] == D[n]));
  my(b = analyze_curve(2 * n, tz2));
  my(r2 = b[1], res2 = b[2], sha2 = b[3], reg2 = b[5], b2_2 = b[7], s_2 = b[8], s2_2 = b[9]);

  my(dst = if(res2, Str("r=", r2, " Sha=", sha2, " (b2=", b2_2, ",s=", s_2, ")"),
                    Str("r=", r2, " UNRES (b2=", b2_2, ",s=", s_2, ")")));
  my(key = Str("r=2 Sha=", shan, " -> ", dst));
  inc_map(~trans_all, key);
  if(is_p1p2_mod8(n),
    p1p2_total++;
    inc_map(~trans_p1p2, key);
  ,
    other_total++;
    inc_map(~trans_other, key);
  );

  if(r2 >= 4,
    listput(r4_twists, [n, shan, r2, sha2, b2_2, s_2, fmt_fac(n)]);
  );

  if(res2 && r2 == 2 && sha2 >= 16,
    listput(r2_r2_sha16, [n, shan, sha2, regn, reg2, reg2 / regn, b2n, sn, b2_2, s_2, fmt_fac(n)]);
  );

  if(res2 && r2 == 0 && sha2 >= 64,
    listput(r0_sha64, [n, shan, sha2, b2n, sn, b2_2, s_2, fmt_fac(n)]);
  );

  if(res2 && sha2 > shan,
    listput(big_jumps, [n, shan, r2, sha2, b2n, sn, b2_2, s_2, regn, reg2, fmt_fac(n)]);
  );

  if(i % 40 == 0,
    printf("Stage 2 progress: %d / %d (%d ms) | r2->r2 Sha>=16: %d | r2->r0 Sha>=64: %d\n",
           i, #cands_s4, getwalltime() - t2, #r2_r2_sha16, #r0_sha64);
  );
);

printf("\n========================================================================\n");
printf("ODD RANK-2 |Sha|>=4 UNDER n -> 2n SUMMARY (1 <= n <= %d, Stage 2: %d ms)\n",
       NMAX, getwalltime() - t2);
printf("========================================================================\n");
printf("Total odd s_2 >= 4 resolved: r=2 |Sha|=4: %d | r=2 |Sha|=16: %d | other (r!=2/Sha=1/unres): %d\n",
       sha4_count, sha16_count, other_s4_count);

printf("\n--- ALL Transitions (n -> 2n) [total = %d] ---\n", p1p2_total + other_total);
if(#trans_all > 0,
  m1 = Mat(trans_all);
  r1 = vecsort(vector(matsize(m1)[1], j, [m1[j, 2], m1[j, 1]]), 1, 4);
  for(j = 1, #r1, printf("  %4d | %s\n", r1[j][1], r1[j][2]));
);

printf("\n--- Sub-family: n = p1 * p2 with p1, p2 = 1 mod 8 [total = %d] ---\n", p1p2_total);
if(#trans_p1p2 > 0,
  m2 = Mat(trans_p1p2);
  r2v = vecsort(vector(matsize(m2)[1], j, [m2[j, 2], m2[j, 1]]), 1, 4);
  for(j = 1, #r2v, printf("  %4d | %s\n", r2v[j][1], r2v[j][2]));
);

printf("\n--- Sub-family: All Other Odd Factorizations [total = %d] ---\n", other_total);
if(#trans_other > 0,
  m3 = Mat(trans_other);
  r3v = vecsort(vector(matsize(m3)[1], j, [m3[j, 2], m3[j, 1]]), 1, 4);
  for(j = 1, #r3v, printf("  %4d | %s\n", r3v[j][1], r3v[j][2]));
);

printf("\n--- Rank-2 -> Rank-2 |Sha| >= 16 Jumps (%d hits) ---\n", #r2_r2_sha16);
for(j = 1, #r2_r2_sha16,
  my(x = r2_r2_sha16[j]);
  printf("  Cong[%5d]->[%6d] | Sha: %2d->%2d | (b2,s): (%d,%d)->(%d,%d) | R: %6.2f->%6.2f (ratio=%.4f) | %s\n",
         x[1], 2 * x[1], x[2], x[3], x[7], x[8], x[9], x[10], x[4], x[5], x[6], x[11]);
);

printf("\n--- Rank-2 -> Rank-0 |Sha| >= 64 Jumps (%d hits) ---\n", #r0_sha64);
for(j = 1, #r0_sha64,
  my(x = r0_sha64[j]);
  printf("  Cong[%5d]->[%6d] | Sha: %2d->%3d | (b2,s): (%d,%d)->(%d,%d) | %s\n",
         x[1], 2 * x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8]);
);

if(#r4_twists > 0,
  printf("\n--- Rank-2 -> Rank >= 4 Twists (%d hits) ---\n", #r4_twists);
  for(j = 1, #r4_twists,
    my(x = r4_twists[j]);
    printf("  Cong[%5d]->[%6d] | Sha(n)=%d -> r(2n)=%d Sha(2n)=%d (b2=%d,s=%d) | %s\n",
           x[1], 2 * x[1], x[2], x[3], x[4], x[5], x[6], x[7]);
  );
);
}
quit;
