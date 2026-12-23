\p 19

/* Fast 2-Selmer / Sha[2] audit across all 3,656 rank-2 congruent-number curves
 * (1 <= n <= 100000), focusing on the 805 unresolved curves (eff = 0..1).
 *
 * Skips ellanalyticrank (using the verified Tunnell sieve minus the 4 rank-4
 * curves 29274, 46274, 46754, 57715) so all 3,656 curves run in ~30-60s.
 *
 * Checks res = ellrank(En, eff) -> [rmin, rmax, s, pts], where s = res[3] is
 * the Cassels-Tate / 2-isogeny Sha[2] lower bound already subtracted from rmax.
 */

{
fmt_fac(n) =
  my(f = factor(n)[, 1], s = "");
  for(i = 1, #f,
    my(p = f[i]);
    if(i > 1, s = Str(s, " * "));
    s = Str(s, p, "(", p % 8, ")");
  );
  s;
}

{
mod8_counts(n) =
  my(f = factor(n)[, 1], c2 = 0, c1 = 0, c3 = 0, c5 = 0, c7 = 0);
  for(i = 1, #f,
    my(p = f[i], r = p % 8);
    if(p == 2, c2++,
      if(r == 1, c1++,
        if(r == 3, c3++,
          if(r == 5, c5++, c7++))));
  );
  [c2, c1, c3, c5, c7, #f];
}

{
NMAX = 100000;
MMAX = NMAX \ 2;
t_sieve = getwalltime();

A = vector(NMAX, k, 0);
B = vector(NMAX, k, 0);
C = vector(MMAX, k, 0);
D = vector(MMAX, k, 0);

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

for(x = 0, sqrtint(MMAX \ 4),
  my(wx = if(x == 0, 1, 2), x2 = 4 * x^2);
  for(y = 0, sqrtint(MMAX - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((MMAX - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        D[v] += wxy * wz;
        if(z % 2 == 0, C[v] += wxy * wz);
      );
    );
  );
);

r4_set = [29274, 46274, 46754, 57715];
cands = List();
for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 2 && r8 != 3, next);
  if(!issquarefree(n), next);
  my(is_zero = if(n % 2 == 1, 2 * A[n] == B[n], 2 * C[n \ 2] == D[n \ 2]));
  if(is_zero && !vecsearch(r4_set, n),
    listput(cands, n);
  );
);
printf("Tunnell sieve done in %d ms | Rank-2 targets (1..100000, excl. 4 rank-4): %d\n",
       getwalltime() - t_sieve, #cands);

t0 = getwalltime();
res_map = Map();
unres_map = Map();
res_total = 0;
unres_total = 0;

/* Band counts for unresolved: [1..10k, 10k..30k, 30k..100k] */
band_unres = [0, 0, 0];
band_spos = [0, 0, 0];
band_s0 = [0, 0, 0];

/* Unresolved s>0 and s==0 lists */
unres_spos = List();
unres_s4p = List();
unres_b2gt2 = List();
unres_s0 = List();
unres_spos_p1 = vector(10, k, 0);
unres_s0_p1 = vector(10, k, 0);
unres_s0_sig = Map();
unres_spos_sig = Map();

for(i = 1, #cands,
  my(n = cands[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));

  my(res, pts = []);
  for(eff = 0, 1,
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );

  my(rmin = res[1], rmax = res[2], s = res[3]);
  my(key = Str("b2=", rmax, ", s=", s));

  if(#pts >= 2,
    res_total++;
    if(mapisdefined(res_map, key),
      mapput(res_map, key, mapget(res_map, key) + 1),
      mapput(res_map, key, 1));
  ,
    unres_total++;
    if(mapisdefined(unres_map, key),
      mapput(unres_map, key, mapget(unres_map, key) + 1),
      mapput(unres_map, key, 1));

    my(b = if(n <= 10000, 1, if(n <= 30000, 2, 3)));
    band_unres[b]++;
    my(mc = mod8_counts(n));
    my(sig = Str("2:", mc[1], " 1:", mc[2], " 3:", mc[3], " 5:", mc[4], " 7:", mc[5]));

    if(rmax > 2,
      listput(unres_b2gt2, [n, #pts, rmin, rmax, s, fmt_fac(n)]);
    );

    if(s > 0,
      band_spos[b]++;
      unres_spos_p1[min(10, mc[2] + 1)]++;
      if(mapisdefined(unres_spos_sig, sig),
        mapput(unres_spos_sig, sig, mapget(unres_spos_sig, sig) + 1),
        mapput(unres_spos_sig, sig, 1));
      listput(unres_spos, [n, #pts, rmin, rmax, s, fmt_fac(n)]);
      if(s >= 4,
        listput(unres_s4p, [n, #pts, rmin, rmax, s, fmt_fac(n)]);
      );
    ,
      band_s0[b]++;
      unres_s0_p1[min(10, mc[2] + 1)]++;
      if(mapisdefined(unres_s0_sig, sig),
        mapput(unres_s0_sig, sig, mapget(unres_s0_sig, sig) + 1),
        mapput(unres_s0_sig, sig, 1));
      listput(unres_s0, [n, #pts, rmin, rmax, s, fmt_fac(n)]);
    );
  );

  if(i % 500 == 0,
    printf("Progress: %d/%d (%d ms) | res=%d, unres=%d (s>0: %d, s=0: %d)\n",
           i, #cands, getwalltime() - t0, res_total, unres_total, #unres_spos, #unres_s0);
  );
);

printf("\n=== SUMMARY: 2-Selmer / Sha[2] Audit Across %d Rank-2 Curves (%d ms) ===\n",
       #cands, getwalltime() - t0);
printf("Resolved (2/2): %d | Unresolved (<2/2): %d\n", res_total, unres_total);

printf("\n--- Resolved curves by (b2 = res[2], s = res[3]) ---\n");
rm = Mat(res_map);
for(j = 1, matsize(rm)[1], printf("  %4d | %s\n", rm[j, 2], rm[j, 1]));

printf("\n--- Unresolved curves by (b2 = res[2], s = res[3]) ---\n");
um = Mat(unres_map);
for(j = 1, matsize(um)[1], printf("  %4d | %s\n", um[j, 2], um[j, 1]));

printf("\n--- Unresolved split by n-band ---\n");
printf("  1..10000:      total=%3d | s>0 (Sha[2]!=0): %3d | s=0: %3d\n",
       band_unres[1], band_spos[1], band_s0[1]);
printf("  10001..30000:  total=%3d | s>0 (Sha[2]!=0): %3d | s=0: %3d\n",
       band_unres[2], band_spos[2], band_s0[2]);
printf("  30001..100000: total=%3d | s>0 (Sha[2]!=0): %3d | s=0: %3d\n",
       band_unres[3], band_spos[3], band_s0[3]);
printf("  TOTAL:         total=%3d | s>0 (Sha[2]!=0): %3d | s=0: %3d\n",
       unres_total, #unres_spos, #unres_s0);

printf("\n--- Unresolved s>0 by #(p = 1 mod 8) ---\n  ");
for(k = 1, 8, if(unres_spos_p1[k] > 0, printf("p1=%d: %d | ", k - 1, unres_spos_p1[k])));
printf("\nTop mod-8 signatures for unresolved s>0:\n");
sm1 = Mat(unres_spos_sig);
sr1 = vecsort(vector(matsize(sm1)[1], j, [sm1[j, 2], sm1[j, 1]]), 1, 4);
for(j = 1, min(10, #sr1), printf("  %3d curves | %s\n", sr1[j][1], sr1[j][2]));

printf("\n--- Unresolved s=0 by #(p = 1 mod 8) ---\n  ");
for(k = 1, 8, if(unres_s0_p1[k] > 0, printf("p1=%d: %d | ", k - 1, unres_s0_p1[k])));
printf("\nTop mod-8 signatures for unresolved s=0:\n");
sm0 = Mat(unres_s0_sig);
sr0 = vecsort(vector(matsize(sm0)[1], j, [sm0[j, 2], sm0[j, 1]]), 1, 4);
for(j = 1, min(10, #sr0), printf("  %3d curves | %s\n", sr0[j][1], sr0[j][2]));

if(#unres_b2gt2 > 0,
  printf("\n--- Unresolved with b2 > 2 (%d total) ---\n", #unres_b2gt2);
  for(j = 1, min(20, #unres_b2gt2),
    my(r = unres_b2gt2[j]);
    printf("  Cong[%d] | pts=%d | bounds=[%d,%d] | s=%d | %s\n", r[1], r[2], r[3], r[4], r[5], r[6]);
  );
);

if(#unres_s4p > 0,
  printf("\n--- Unresolved with s >= 4 (potential |Sha| >= 16: %d total) ---\n", #unres_s4p);
  for(j = 1, min(30, #unres_s4p),
    my(r = unres_s4p[j]);
    printf("  Cong[%d] | pts=%d | bounds=[%d,%d] | s=%d | %s\n", r[1], r[2], r[3], r[4], r[5], r[6]);
  );
,
  printf("\n--- Unresolved with s >= 4: 0 ---\n");
);

printf("\n--- Smallest 20 unresolved with s > 0 (likely |Sha| = 4 or 16) ---\n");
for(j = 1, min(20, #unres_spos),
  my(r = unres_spos[j]);
  printf("  Cong[%5d] | pts=%d | bounds=[%d,%d] | s=%d | %s\n", r[1], r[2], r[3], r[4], r[5], r[6]);
);

printf("\n--- Smallest 20 unresolved with s = 0 (pure odd-Sha or high-height |Sha|=1 candidates) ---\n");
for(j = 1, min(20, #unres_s0),
  my(r = unres_s0[j]);
  printf("  Cong[%5d] | pts=%d | bounds=[%d,%d] | s=%d | %s\n", r[1], r[2], r[3], r[4], r[5], r[6]);
);
}
quit;
