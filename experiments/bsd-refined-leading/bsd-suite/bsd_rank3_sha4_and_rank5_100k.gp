\p 19

/* Odd-rank (n = 5, 6, 7 mod 8, squarefree) 2-Selmer >= 5 sweep for 1 <= n <= 100000.
 *
 * Targets:
 *   - Smallest rank-3 |Sha| = 4 (or |Sha| = 16) congruent-number curve
 *   - Any rank-5 congruent-number curve
 *   - Bonus: rank-1 curves with 2-Selmer rank >= 5 (e.g. Sha[2] = (Z/2Z)^4 or |Sha| = 64)
 *
 * Exact pre-filter (Monsky 1990): s_2(E_n) <= 2 * omega_odd(n), so s_2(E_n) >= 5
 * strictly requires omega_odd(n) >= 3 (zero false negatives, ~3x speedup).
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

mod8_counts(n) =
{
  my(f = factor(n)[, 1], c2 = 0, c1 = 0, c3 = 0, c5 = 0, c7 = 0);
  for(i = 1, #f,
    my(p = f[i], r = p % 8);
    if(p == 2, c2++,
      if(r == 1, c1++,
        if(r == 3, c3++,
          if(r == 5, c5++, c7++))));
  );
  [c2, c1, c3, c5, c7, #f];
};

{
NMAX = 100000;
t_s1 = getwalltime();

total_odd = 0;
scanned_k3 = 0;
selmer_map = Map();
cands_s5 = List();

for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 5 && r8 != 6 && r8 != 7, next);
  if(!issquarefree(n), next);
  total_odd++;

  my(f = factor(n)[, 1]);
  my(k_odd = #f - (n % 2 == 0));
  if(k_odd < 3, next);
  scanned_k3++;

  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 0));
  my(rmin = res[1], rmax = res[2], s = res[3], pts = res[4]);

  my(key = Str("b2=", rmax, ", s=", s));
  if(mapisdefined(selmer_map, key),
    mapput(selmer_map, key, mapget(selmer_map, key) + 1),
    mapput(selmer_map, key, 1));

  if(rmax + s >= 5,
    listput(cands_s5, [n, rmin, rmax, s, pts]);
  );

  if(scanned_k3 % 2000 == 0,
    printf("Stage 1 progress: %d scanned (n=%d, %d ms) | s_2 >= 5 hits: %d\n",
           scanned_k3, n, getwalltime() - t_s1, #cands_s5);
  );
);

printf("\n=== STAGE 1 COMPLETE (%d ms) ===\n", getwalltime() - t_s1);
printf("Total odd-rank squarefree (1..%d): %d | Scanned (omega_odd >= 3): %d\n",
       NMAX, total_odd, scanned_k3);
printf("Total candidates with 2-Selmer rank (b2 + s) >= 5: %d\n", #cands_s5);
printf("Global (b2 = res[2], s = res[3]) distribution across %d scanned curves:\n", scanned_k3);
sm = Mat(selmer_map);
for(j = 1, matsize(sm)[1], printf("  %5d | %s\n", sm[j, 2], sm[j, 1]));

/* =========================================================================
 * STAGE 2: Analytic rank & BSD verification on all s_2 >= 5 candidates
 * ========================================================================= */
t_s2 = getwalltime();
r1_hits = List();
r3_hits = List();
r5_hits = List();
r3_sig_map = Map();
r1_sha_map = Map();

printf("\n=== STAGE 2: Analytic Rank & BSD Verification of %d Candidates (b2 + s >= 5) ===\n",
       #cands_s5);

for(i = 1, #cands_s5,
  my(row = cands_s5[i]);
  my(n = row[1], rmin = row[2], rmax = row[3], s = row[4], pts = row[5]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(ar = ellanalyticrank(En));
  my(r = ar[1], Lstar = ar[2] / r!);
  my(bsd = ellbsd(En));
  my(eff_used = 0);

  if(#pts < r,
    my(max_eff = if(r >= 3, 3, 2));
    for(eff = 1, max_eff,
      eff_used = eff;
      my(res_e = ellrank(En, eff));
      rmin = res_e[1]; rmax = res_e[2]; s = res_e[3]; pts = res_e[4];
      if(#pts >= r, break);
    );
  );

  my(sha_an = -1.0, k = 0, reg = 0.0, resolved = (#pts >= r));
  if(resolved,
    pts = iferr(ellsaturation(En, pts[1..r], 50), err, pts[1..r]);
    reg = matdet(ellheightmatrix(En, pts));
    sha_an = Lstar / (bsd * reg);
    k = round(sqrt(max(0.0, sha_an)));
  );

  if(r == 1,
    my(kkey = if(!resolved, "unres",
                 if(abs(sha_an - k^2) < 1e-3, Str("Sha=", k^2), "non-sq")));
    if(mapisdefined(r1_sha_map, kkey),
      mapput(r1_sha_map, kkey, mapget(r1_sha_map, kkey) + 1),
      mapput(r1_sha_map, kkey, 1));
    listput(r1_hits, [n, resolved, if(resolved, k^2, 0), sha_an, rmin, rmax, s, fmt_fac(n)]);
    if(resolved && k >= 8,
      printf("  *** [r=1 |Sha|=%d] Cong[%5d] | b=[%d,%d] s=%d | R=%.4f | %s\n",
             k^2, n, rmin, rmax, s, reg, fmt_fac(n));
    );
  );

  if(r == 3,
    my(mc = mod8_counts(n));
    my(sig = Str("2:", mc[1], " 1:", mc[2], " 3:", mc[3], " 5:", mc[4], " 7:", mc[5]));
    if(mapisdefined(r3_sig_map, sig),
      mapput(r3_sig_map, sig, mapget(r3_sig_map, sig) + 1),
      mapput(r3_sig_map, sig, 1));
    listput(r3_hits, [n, resolved, if(resolved, k^2, 0), sha_an, reg, rmin, rmax, s, eff_used, fmt_fac(n), pts]);
    if(resolved,
      my(h1 = ellheight(En, pts[1]), h2 = ellheight(En, pts[2]), h3 = ellheight(En, pts[3]));
      printf("  *** [r=3 |Sha|=%2d] Cong[%5d] | eff=%d | b=[%d,%d] s=%d | R=%8.3f | h=(%.2f,%.2f,%.2f) | Sha=%.8f | %s\n",
             k^2, n, eff_used, rmin, rmax, s, reg, h1, h2, h3, sha_an, fmt_fac(n));
    ,
      printf("  *** [r=3 UNRES %d/3] Cong[%5d] | eff=%d | b=[%d,%d] s=%d | L^(3)/6/bsd=%.3f | %s\n",
             #pts, n, eff_used, rmin, rmax, s, Lstar / bsd, fmt_fac(n));
    );
  );

  if(r >= 5,
    listput(r5_hits, [n, r, resolved, if(resolved, k^2, 0), sha_an, reg, rmin, rmax, s, eff_used, fmt_fac(n), pts]);
    printf("  !!! [RANK %d HIT!] Cong[%5d] | resolved=%d (%d/%d) | b=[%d,%d] s=%d | Sha=%.8f | %s\n",
           r, n, resolved, #pts, r, rmin, rmax, s, sha_an, fmt_fac(n));
  );
);

printf("\n========================================================================\n");
printf("ODD-RANK 2-SELMER >= 5 SUMMARY (1 <= n <= %d, Stage 2: %d ms)\n",
       NMAX, getwalltime() - t_s2);
printf("========================================================================\n");
printf("Total b2 + s >= 5 candidates: %d\n", #cands_s5);
printf("  -> Analytic rank 1:         %d\n", #r1_hits);
printf("  -> Analytic rank 3:         %d\n", #r3_hits);
printf("  -> Analytic rank >= 5:      %d\n", #r5_hits);

if(#r3_hits > 0,
  printf("\n--- Rank-3 (b2 + s >= 5) Prime Mod-8 Signatures ---\n");
  sgm = Mat(r3_sig_map);
  sgr = vecsort(vector(matsize(sgm)[1], j, [sgm[j, 2], sgm[j, 1]]), 1, 4);
  for(j = 1, #sgr, printf("  %3d curves | %s\n", sgr[j][1], sgr[j][2]));

  my(first_r3 = r3_hits[1]);
  printf("\nSmallest rank-3 nontrivial-Sha hit: Cong[%d] (|Sha|=%d, b=[%d,%d], s=%d, fac=%s)\n",
         first_r3[1], first_r3[3], first_r3[6], first_r3[7], first_r3[8], first_r3[10]);
  if(first_r3[2],
    for(j = 1, #first_r3[11],
      printf("  P%d = %Ps\n", j, first_r3[11][j]);
    );
  );
);

if(#r1_hits > 0,
  printf("\n--- Rank-1 (b2 + s >= 5) |Sha| Distribution (%d total) ---\n", #r1_hits);
  r1m = Mat(r1_sha_map);
  for(j = 1, matsize(r1m)[1], printf("  %4d | %s\n", r1m[j, 2], r1m[j, 1]));
  printf("Smallest 15 rank-1 (b2 + s >= 5) hits:\n");
  for(j = 1, min(15, #r1_hits),
    my(x = r1_hits[j]);
    printf("  Cong[%5d] | res=%d | |Sha|=%2d | b=[%d,%d] s=%d | %s\n",
           x[1], x[2], x[3], x[5], x[6], x[7], x[8]);
  );
);
}
quit;
