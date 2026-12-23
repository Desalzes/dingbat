\p 19

/* Odd-rank (n = 5, 6, 7 mod 8, squarefree) congruent-number sweep for 1 <= n <= 20000.
 *
 * Stage 1: Fast 2-Selmer pre-filter via ellrank(En, 0) across all ~6,079 odd-rank curves.
 *          Since rmax = res[2] is a rigorous upper bound on rank(E(Q)), any curve with
 *          rmax < 3 has algebraic rank <= 1 (hence rank 1) and is skipped.
 * Stage 2: Run ellanalyticrank(En) on all rmax >= 3 candidates to separate true rank-3
 *          (and rank >= 5) curves from rank-1 curves with undetected 2-Selmer excess.
 * Stage 3: Resolve rank-3 curves (ellrank eff 0..2), saturate 3 generators (p <= 50),
 *          compute exact analytic |Sha|, and tabulate |Sha| = 1, 4, 9, 16, >=25 rates
 *          plus prime mod-8 and (b2, s) structure for comparison against rank 2.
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
NMAX = 20000;
t_s1 = getwalltime();

total_odd = 0;
cnt_r8 = vector(8, k, 0);
selmer_all = Map();
cands_rmax3 = List();

for(n = 1, NMAX,
  my(r8 = n % 8);
  if(r8 != 5 && r8 != 6 && r8 != 7, next);
  if(!issquarefree(n), next);
  total_odd++;
  cnt_r8[r8]++;

  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 0));
  my(rmin = res[1], rmax = res[2], s = res[3], pts = res[4]);

  my(key = Str("b2=", rmax, ", s=", s));
  if(mapisdefined(selmer_all, key),
    mapput(selmer_all, key, mapget(selmer_all, key) + 1),
    mapput(selmer_all, key, 1));

  if(rmax >= 3,
    listput(cands_rmax3, [n, rmin, rmax, s, pts]);
  );

  if(total_odd % 1500 == 0,
    printf("Stage 1 progress: %d odd-rank curves (n=%d, %d ms) | rmax>=3 candidates: %d\n",
           total_odd, n, getwalltime() - t_s1, #cands_rmax3);
  );
);

printf("\n=== STAGE 1 COMPLETE (%d ms) ===\n", getwalltime() - t_s1);
printf("Total squarefree odd-rank curves (1..%d): %d (n=5: %d, n=6: %d, n=7: %d)\n",
       NMAX, total_odd, cnt_r8[5], cnt_r8[6], cnt_r8[7]);
printf("Candidates with rmax >= 3 passed to Stage 2: %d\n", #cands_rmax3);
printf("Global (b2 = res[2], s = res[3]) distribution across all %d odd-rank curves:\n", total_odd);
sm = Mat(selmer_all);
for(j = 1, matsize(sm)[1], printf("  %5d | %s\n", sm[j, 2], sm[j, 1]));

/* =========================================================================
 * STAGE 2 & 3: Analytic rank + BSD verification on all rmax >= 3 candidates
 * ========================================================================= */
t_s2 = getwalltime();
r1_excess = 0;
r1_sha_map = Map();
r1_sha16_list = List();

r3_total = 0;
r3_r8 = vector(8, k, 0);
r3_res = 0;
r3_unres = 0;
r3_sha1 = 0;
r3_sha4 = List();
r3_sha9 = List();
r3_sha16 = List();
r3_sha25p = List();
r3_anom = List();
r3_unres_list = List();
r3_bs_map = Map();
r3_sig_map = Map();
r5_list = List();

for(i = 1, #cands_rmax3,
  my(row = cands_rmax3[i]);
  my(n = row[1], rmin = row[2], rmax = row[3], s = row[4], pts = row[5]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(ar = ellanalyticrank(En));
  my(r = ar[1], Lstar = ar[2] / r!);
  my(bsd = ellbsd(En));

  if(r == 1,
    r1_excess++;
    /* Quick |Sha| check for rank-1 curves with rmax >= 3 */
    if(#pts == 0,
      my(res1 = ellrank(En, 1));
      pts = res1[4];
    );
    if(#pts >= 1,
      my(p1 = iferr(ellsaturation(En, pts[1..1], 30), err, pts[1..1]));
      my(reg1 = ellheight(En, p1[1]));
      my(sh1 = Lstar / (bsd * reg1));
      my(k1 = round(sqrt(max(0.0, sh1))));
      my(kkey = if(abs(sh1 - k1^2) < 1e-3, Str("Sha=", k1^2), "non-sq"));
      if(mapisdefined(r1_sha_map, kkey),
        mapput(r1_sha_map, kkey, mapget(r1_sha_map, kkey) + 1),
        mapput(r1_sha_map, kkey, 1));
      if(k1 >= 4 && abs(sh1 - k1^2) < 1e-3,
        listput(r1_sha16_list, [n, k1^2, rmax, s, fmt_fac(n)]);
      );
    ,
      if(mapisdefined(r1_sha_map, "unres"),
        mapput(r1_sha_map, "unres", mapget(r1_sha_map, "unres") + 1),
        mapput(r1_sha_map, "unres", 1));
    );
    next;
  );

  if(r >= 5,
    listput(r5_list, [n, r, rmax, s, Lstar, bsd, fmt_fac(n)]);
    printf("  *** [RANK %d HIT!] Cong[%d] | bounds=[%d,%d] s=%d | %s\n",
           r, n, rmin, rmax, s, fmt_fac(n));
    next;
  );

  if(r == 3,
    r3_total++;
    r3_r8[n % 8]++;

    my(eff_used = 0);
    if(#pts < 3,
      for(eff = 1, 2,
        eff_used = eff;
        my(res_e = ellrank(En, eff));
        rmin = res_e[1]; rmax = res_e[2]; s = res_e[3]; pts = res_e[4];
        if(#pts >= 3, break);
      );
    );

    my(bs_key = Str("b2=", rmax, ", s=", s));
    if(mapisdefined(r3_bs_map, bs_key),
      mapput(r3_bs_map, bs_key, mapget(r3_bs_map, bs_key) + 1),
      mapput(r3_bs_map, bs_key, 1));

    my(mc = mod8_counts(n));
    my(sig = Str("2:", mc[1], " 1:", mc[2], " 3:", mc[3], " 5:", mc[4], " 7:", mc[5]));
    if(mapisdefined(r3_sig_map, sig),
      mapput(r3_sig_map, sig, mapget(r3_sig_map, sig) + 1),
      mapput(r3_sig_map, sig, 1));

    if(#pts >= 3,
      r3_res++;
      pts = iferr(ellsaturation(En, pts[1..3], 50), err, pts[1..3]);
      my(reg = matdet(ellheightmatrix(En, pts)));
      my(sha_an = Lstar / (bsd * reg));
      my(k = round(sqrt(max(0.0, sha_an))));
      my(h1 = ellheight(En, pts[1]), h2 = ellheight(En, pts[2]), h3 = ellheight(En, pts[3]));

      if(abs(sha_an - k^2) < 1e-4,
        if(k == 1,
          r3_sha1++;
        ,
          if(k == 2,
            listput(r3_sha4, [n, sha_an, reg, h1, h2, h3, rmin, rmax, s, eff_used, fmt_fac(n)]);
            printf("  [r=3 |Sha|=4]  Cong[%5d] | eff=%d | b=[%d,%d] s=%d | R=%8.3f | h=(%.2f,%.2f,%.2f) | %s\n",
                   n, eff_used, rmin, rmax, s, reg, h1, h2, h3, fmt_fac(n));
          ,
            if(k == 3,
              listput(r3_sha9, [n, sha_an, reg, h1, h2, h3, rmin, rmax, s, eff_used, fmt_fac(n)]);
              printf("  *** [r=3 |Sha|=9]  Cong[%5d] | eff=%d | b=[%d,%d] s=%d | R=%8.3f | h=(%.2f,%.2f,%.2f) | %s\n",
                     n, eff_used, rmin, rmax, s, reg, h1, h2, h3, fmt_fac(n));
            ,
              if(k == 4,
                listput(r3_sha16, [n, sha_an, reg, h1, h2, h3, rmin, rmax, s, eff_used, fmt_fac(n)]);
                printf("  *** [r=3 |Sha|=16] Cong[%5d] | eff=%d | b=[%d,%d] s=%d | R=%8.3f | h=(%.2f,%.2f,%.2f) | %s\n",
                       n, eff_used, rmin, rmax, s, reg, h1, h2, h3, fmt_fac(n));
              ,
                listput(r3_sha25p, [n, k^2, sha_an, reg, h1, h2, h3, rmin, rmax, s, eff_used, fmt_fac(n)]);
                printf("  *** [r=3 |Sha|=%d] Cong[%5d] | eff=%d | b=[%d,%d] s=%d | R=%8.3f | %s\n",
                       k^2, n, eff_used, rmin, rmax, s, reg, fmt_fac(n));
              );
            );
          );
        );
      ,
        listput(r3_anom, [n, sha_an, reg, rmin, rmax, s, fmt_fac(n)]);
        printf("  [r=3 ANOM] Cong[%5d] | Sha_an=%.6f | R=%.4f | %s\n", n, sha_an, reg, fmt_fac(n));
      );
    ,
      r3_unres++;
      listput(r3_unres_list, [n, #pts, rmin, rmax, s, Lstar / bsd, fmt_fac(n)]);
    );
  );

  if(i % 100 == 0,
    printf("Stage 2 progress: %d/%d candidates (%d ms) | r=1(exc): %d | r=3: %d (res=%d, unres=%d, Sha4=%d, Sha9=%d, Sha16=%d)\n",
           i, #cands_rmax3, getwalltime() - t_s2, r1_excess, r3_total, r3_res, r3_unres,
           #r3_sha4, #r3_sha9, #r3_sha16);
  );
);

printf("\n========================================================================\n");
printf("ODD-RANK CONGRUENT-NUMBER SWEEP SUMMARY (1 <= n <= %d, Stage 2: %d ms)\n",
       NMAX, getwalltime() - t_s2);
printf("========================================================================\n");
printf("Total odd-rank squarefree curves: %d\n", total_odd);
printf("  rmax >= 3 candidates:           %d\n", #cands_rmax3);
printf("    -> r_an = 1 (Sha[2] excess):  %d\n", r1_excess);
printf("    -> r_an = 3:                  %d (n=5: %d, n=6: %d, n=7: %d)\n",
       r3_total, r3_r8[5], r3_r8[6], r3_r8[7]);
printf("    -> r_an >= 5:                 %d\n", #r5_list);

printf("\n--- Rank-3 Resolution & |Sha| Distribution (n <= %d) ---\n", NMAX);
printf("  Total rank-3 curves:  %d\n", r3_total);
printf("  Resolved (3/3):       %d (%.1f%%)\n", r3_res, if(r3_total > 0, 100.0 * r3_res / r3_total, 0.0));
printf("  Unresolved (<3/3):    %d (%.1f%%)\n", r3_unres, if(r3_total > 0, 100.0 * r3_unres / r3_total, 0.0));
printf("  |Sha| = 1:            %d (%.2f%% of resolved)\n", r3_sha1, if(r3_res > 0, 100.0 * r3_sha1 / r3_res, 0.0));
printf("  |Sha| = 4:            %d (%.2f%% of resolved | %.2f%% of all r=3)\n",
       #r3_sha4, if(r3_res > 0, 100.0 * #r3_sha4 / r3_res, 0.0), if(r3_total > 0, 100.0 * #r3_sha4 / r3_total, 0.0));
printf("  |Sha| = 9:            %d (%.2f%% of resolved | %.2f%% of all r=3)\n",
       #r3_sha9, if(r3_res > 0, 100.0 * #r3_sha9 / r3_res, 0.0), if(r3_total > 0, 100.0 * #r3_sha9 / r3_total, 0.0));
printf("  |Sha| = 16:           %d (%.2f%% of resolved | %.2f%% of all r=3)\n",
       #r3_sha16, if(r3_res > 0, 100.0 * #r3_sha16 / r3_res, 0.0), if(r3_total > 0, 100.0 * #r3_sha16 / r3_total, 0.0));
printf("  |Sha| >= 25:          %d\n", #r3_sha25p);
printf("  Non-square anomalies: %d\n", #r3_anom);

printf("\n--- Rank-3 (b2, s) Breakdown ---\n");
bsm = Mat(r3_bs_map);
for(j = 1, matsize(bsm)[1], printf("  %4d | %s\n", bsm[j, 2], bsm[j, 1]));

printf("\n--- Top 12 Prime Mod-8 Signatures Among All %d Rank-3 Curves ---\n", r3_total);
sgm = Mat(r3_sig_map);
sgr = vecsort(vector(matsize(sgm)[1], j, [sgm[j, 2], sgm[j, 1]]), 1, 4);
for(j = 1, min(12, #sgr), printf("  %4d curves | %s\n", sgr[j][1], sgr[j][2]));

if(#r3_unres_list > 0,
  printf("\n--- Unresolved Rank-3 Curves (%d total, showing up to 25) ---\n", #r3_unres_list);
  for(j = 1, min(25, #r3_unres_list),
    my(u = r3_unres_list[j]);
    printf("  Cong[%5d] | %d/3 | b=[%d,%d] s=%d | R_sha1=%8.2f | %s\n",
           u[1], u[2], u[3], u[4], u[5], u[6], u[7]);
  );
);

printf("\n--- Bonus: Rank-1 Curves with rmax >= 3 (%d total) ---\n", r1_excess);
r1m = Mat(r1_sha_map);
for(j = 1, matsize(r1m)[1], printf("  %4d | %s\n", r1m[j, 2], r1m[j, 1]));
if(#r1_sha16_list > 0,
  printf("  Rank-1 |Sha| >= 16 hits (%d total, showing up to 15):\n", #r1_sha16_list);
  for(j = 1, min(15, #r1_sha16_list),
    my(x = r1_sha16_list[j]);
    printf("    Cong[%5d] | |Sha|=%2d | b2=%d s=%d | %s\n", x[1], x[2], x[3], x[4], x[5]);
  );
);
}
quit;
