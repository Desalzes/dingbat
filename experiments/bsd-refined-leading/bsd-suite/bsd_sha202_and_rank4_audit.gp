\p 19

/* Audit script:
 *  1) Verify rank-4 BSD for Cong[29274] (and summarize all 4 rank-4 curves <= 100000).
 *  2) Recover the 13 |Sha|=4 curves in 1..10000 via Tunnell sieve and combine with
 *     the 28 (10001..30000), 156 (30001..100000), and 5 (|Sha|>=9) hits = 202 curves.
 *  3) Factor all 202 nontrivial Sha curves, classify prime mod-8 structure, inspect
 *     2-Selmer bounds (including Sha[2^inf] group structure for |Sha|=16), and list
 *     all (n, 2n) twist pairs and prime-n hits.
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
/* =========================================================================
 * PART 1: Rank-4 BSD verification (Cong[29274] + 46274, 46754, 57715)
 * ========================================================================= */
printf("=== PART 1: Rank-4 Congruent-Number BSD Verification (n <= 100000) ===\n");
r4_list = [29274, 46274, 46754, 57715];
for(i = 1, #r4_list,
  my(n = r4_list[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(N = ellglobalred(En)[1]);
  my(ar = ellanalyticrank(En));
  my(Lstar = ar[2] / ar[1]!);
  my(bsd = ellbsd(En));
  my(res = ellrank(En, 1));
  my(pts = res[4][1..ar[1]]);
  pts = iferr(ellsaturation(En, pts, 100), err, pts);
  my(reg = matdet(ellheightmatrix(En, pts)));
  my(sha_an = Lstar / (bsd * reg));
  printf("Cong[%d] | n%%8=%d | N=%d | r_an=%d | bounds=[%d,%d] (s=%d)\n",
         n, n % 8, N, ar[1], res[1], res[2], res[3]);
  printf("  Factorization (p mod 8): %s\n", fmt_fac(n));
  printf("  L^(4)(1)/4! = %.8f | ellbsd = %.8f | R = %.8f | Sha_an = %.12f (err=%.2e)\n",
         Lstar, bsd, reg, sha_an, abs(sha_an - round(sha_an)));
  if(n == 29274,
    for(k = 1, #pts,
      printf("  Saturated P%d (h=%.4f) = %Ps\n", k, ellheight(En, pts[k]), pts[k]);
    );
  );
);

/* =========================================================================
 * PART 2: Recover the 13 |Sha|=4 curves in 1..10000 via Tunnell sieve
 * ========================================================================= */
t0 = getwalltime();
N10K = 10000;
M10K = N10K \ 2;
A = vector(N10K, k, 0);
B = vector(N10K, k, 0);
C = vector(M10K, k, 0);
D = vector(M10K, k, 0);

for(x = 0, sqrtint(N10K \ 2),
  my(wx = if(x == 0, 1, 2), x2 = 2 * x^2);
  for(y = 0, sqrtint(N10K - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((N10K - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        B[v] += wxy * wz;
        if(z % 2 == 0, A[v] += wxy * wz);
      );
    );
  );
);
for(x = 0, sqrtint(M10K \ 4),
  my(wx = if(x == 0, 1, 2), x2 = 4 * x^2);
  for(y = 0, sqrtint(M10K - x2),
    my(wy = if(y == 0, 1, 2), xy = x2 + y^2, wxy = wx * wy);
    for(z = 0, sqrtint((M10K - xy) \ 8),
      my(wz = if(z == 0, 1, 2), v = xy + 8 * z^2);
      if(v > 0 && v % 2 == 1,
        D[v] += wxy * wz;
        if(z % 2 == 0, C[v] += wxy * wz);
      );
    );
  );
);

sha4_10k = List();
for(n = 1, N10K,
  my(r8 = n % 8);
  if(r8 != 1 && r8 != 2 && r8 != 3, next);
  if(!issquarefree(n), next);
  my(is_zero = if(n % 2 == 1, 2 * A[n] == B[n], 2 * C[n \ 2] == D[n \ 2]));
  if(!is_zero, next);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(ar = ellanalyticrank(En));
  if(ar[1] != 2, next);
  my(res, pts = []);
  for(eff = 0, 1,
    res = ellrank(En, eff);
    pts = res[4];
    if(#pts >= 2, break);
  );
  if(#pts >= 2,
    pts = iferr(ellsaturation(En, pts[1..2], 30), err, pts[1..2]);
    my(reg = matdet(ellheightmatrix(En, pts)));
    my(sha_an = (ar[2] / 2) / (ellbsd(En) * reg));
    my(k = round(sqrt(max(0.0, sha_an))));
    if(k >= 2 && abs(sha_an - k^2) < 1e-4,
      listput(sha4_10k, n);
    );
  );
);
sha4_10k = Vec(sha4_10k);
printf("\nRecovered %d nontrivial |Sha| curves in 1..10000 in %d ms: %Ps\n",
       #sha4_10k, getwalltime() - t0, sha4_10k);

sha4_30k = [
  10001, 10074, 10961, 11713, 12505, 12937, 12994, 14722, 17266, 17402,
  17561, 17753, 18761, 19762, 20002, 20162, 22321, 23329, 23585, 24521,
  25177, 26329, 26441, 27354, 28067, 28946, 29041, 29233
];

sha4_100k = [
  30617, 31098, 31201, 31529, 31595, 31858, 32402, 32882, 32929, 33218,
  33361, 34241, 34697, 34945, 35122, 35209, 35483, 35689, 36121, 36401,
  37513, 37522, 38081, 39065, 39889, 40745, 41474, 41665, 41881, 42211,
  42347, 43435, 43555, 44489, 45313, 45746, 46169, 46658, 46793, 47299,
  48505, 48913, 49042, 49601, 50537, 50609, 51017, 52658, 55555, 55801,
  56785, 57043, 58123, 58145, 58361, 58466, 58546, 59321, 59849, 60347,
  60721, 60722, 60977, 61754, 61937, 62146, 62402, 63058, 63865, 64226,
  64297, 65041, 65042, 65161, 65641, 65969, 66722, 67009, 67721, 67762,
  68401, 68441, 69146, 69569, 69577, 69667, 70561, 70738, 71026, 71545,
  71689, 72001, 72242, 72289, 72802, 73474, 73595, 74465, 75026, 75545,
  76465, 76843, 76994, 77129, 78521, 78937, 79169, 79441, 79745, 79778,
  80699, 81185, 81403, 81481, 81713, 82042, 82297, 83129, 83762, 84082,
  84706, 85321, 86578, 87106, 87601, 87841, 87953, 88465, 88978, 89522,
  89609, 89954, 91001, 91083, 91177, 91417, 92537, 92786, 92874, 93041,
  94177, 94546, 94963, 95034, 96169, 96265, 96385, 96889, 97194, 97546,
  97826, 98258, 98617, 98714, 98810, 99977
];

sha4_all = concat(sha4_10k, concat(sha4_30k, sha4_100k));
sha9_all = [94402, 97026];
sha16_all = [68482, 93193, 99202];

all_entries = List();
for(i = 1, #sha4_all, listput(all_entries, [sha4_all[i], 4]));
for(i = 1, #sha9_all, listput(all_entries, [sha9_all[i], 9]));
for(i = 1, #sha16_all, listput(all_entries, [sha16_all[i], 16]));
all_entries = vecsort(Vec(all_entries), 1);
all_n = vector(#all_entries, i, all_entries[i][1]);
all_sha = vector(#all_entries, i, all_entries[i][2]);

printf("Total nontrivial |Sha| curves assembled: %d (|Sha|=4: %d, |Sha|=9: %d, |Sha|=16: %d)\n",
       #all_entries, #sha4_all, #sha9_all, #sha16_all);

/* =========================================================================
 * PART 3: Spotlight on |Sha|>=9, (n, 2n) twist pairs, and prime n
 * ========================================================================= */
printf("\n=== PART 3A: High |Sha| >= 9 Spotlight (Factorization & 2-Selmer Structure) ===\n");
for(i = 1, #all_entries,
  my(n = all_entries[i][1], sha = all_entries[i][2]);
  if(sha < 9, next);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 1));
  my(mc = mod8_counts(n));
  my(grp = if(sha == 9, "(Z/3Z)^2 (no 2-Selmer excess)",
              if(res[2] == 6, "(Z/2Z)^4 (2-Selmer excess = 4)",
                 if(res[2] == 4, "(Z/4Z)^2 (2-Selmer excess = 2)", "unexpected"))));
  printf("Cong[%d] | |Sha|=%2d | n%%8=%d | omega=%d (2:%d, 1:%d, 3:%d, 5:%d, 7:%d) | bounds=[%d,%d] (s=%d)\n",
         n, sha, n % 8, mc[6], mc[1], mc[2], mc[3], mc[4], mc[5], res[1], res[2], res[3]);
  printf("  Factorization: %s\n  Implied Sha group: %s\n", fmt_fac(n), grp);
);

printf("\n=== PART 3B: All (n, 2n) Twist Pairs Among the %d Nontrivial |Sha| Curves ===\n", #all_entries);
pair_cnt = 0;
for(i = 1, #all_entries,
  my(n = all_n[i], sha1 = all_sha[i]);
  if(n % 2 == 0, next);
  my(idx = vecsearch(all_n, 2 * n));
  if(idx > 0,
    pair_cnt++;
    my(sha2 = all_sha[idx]);
    printf("  (%5d, %5d) | |Sha|=(%2d, %2d) | odd fac: %s\n", n, 2 * n, sha1, sha2, fmt_fac(n));
  );
);
printf("Total (n, 2n) nontrivial-Sha pairs: %d\n", pair_cnt);

printf("\n=== PART 3C: Prime-n Hits Among the %d Nontrivial |Sha| Curves ===\n", #all_entries);
prime_cnt = 0;
for(i = 1, #all_entries,
  my(n = all_n[i], sha = all_sha[i]);
  if(isprime(n),
    prime_cnt++;
    printf("  Cong[%d] | |Sha|=%d | p%%8=%d\n", n, sha, n % 8);
  );
);
printf("Total prime-n nontrivial-Sha hits: %d\n", prime_cnt);

/* =========================================================================
 * PART 4: Aggregate Mod-8, Omega(n), and 2-Selmer Audit Across All 202 Curves
 * ========================================================================= */
t_sel = getwalltime();
cnt_r8 = vector(8, k, 0);
cnt_omega = vector(10, k, 0);
cnt_p1 = vector(10, k, 0);
cnt_s2_sha4 = vector(10, k, 0);
no_p1_list = List();
sig_map = Map();
s2_anomalies = List();

for(i = 1, #all_entries,
  my(n = all_n[i], sha = all_sha[i]);
  my(mc = mod8_counts(n));
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  my(res = ellrank(En, 0));
  my(rmax = res[2]);

  if(sha == 4,
    cnt_r8[n % 8]++;
    cnt_omega[min(10, mc[6])]++;
    cnt_p1[min(10, mc[2] + 1)]++;
    cnt_s2_sha4[min(10, rmax + 1)]++;
    if(mc[2] == 0, listput(no_p1_list, [n, fmt_fac(n), rmax]));
    if(rmax != 4, listput(s2_anomalies, [n, sha, res[1], rmax, res[3], fmt_fac(n)]));
    my(sig = Str("2:", mc[1], " 1:", mc[2], " 3:", mc[3], " 5:", mc[4], " 7:", mc[5]));
    if(mapisdefined(sig_map, sig),
      mapput(sig_map, sig, mapget(sig_map, sig) + 1),
      mapput(sig_map, sig, 1));
  );
);

printf("\n=== PART 4: Aggregate Structure of All %d |Sha| = 4 Curves (%d ms) ===\n",
       #sha4_all, getwalltime() - t_sel);
printf("By n mod 8:  n=1: %d | n=2: %d | n=3: %d\n", cnt_r8[1], cnt_r8[2], cnt_r8[3]);
printf("By omega(n): ");
for(k = 1, 8, if(cnt_omega[k] > 0, printf("w=%d: %d | ", k, cnt_omega[k])));
printf("\nBy #(p = 1 mod 8): ");
for(k = 1, 8, if(cnt_p1[k] > 0, printf("p1=%d: %d | ", k - 1, cnt_p1[k])));
printf("\nBy 2-Selmer upper bound (bounds[2]) for |Sha|=4: ");
for(k = 1, 10, if(cnt_s2_sha4[k] > 0, printf("b2=%d: %d | ", k - 1, cnt_s2_sha4[k])));
printf("\n");

sig_mat = Mat(sig_map);
sig_rows = vector(matsize(sig_mat)[1], j, [sig_mat[j, 2], sig_mat[j, 1]]);
sig_rows = vecsort(sig_rows, 1, 4);
printf("\nPrime mod-8 signature distribution for |Sha|=4 (format '2:c2 1:c1 3:c3 5:c5 7:c7'):\n");
for(j = 1, #sig_rows,
  printf("  %3d curves | %s\n", sig_rows[j][1], sig_rows[j][2]);
);

if(#no_p1_list > 0,
  printf("\n|Sha|=4 curves with ZERO primes p = 1 mod 8 (%d total):\n", #no_p1_list);
  for(j = 1, #no_p1_list,
    printf("  Cong[%d] | b2=%d | %s\n", no_p1_list[j][1], no_p1_list[j][3], no_p1_list[j][2]);
  );
,
  printf("\n|Sha|=4 curves with ZERO primes p = 1 mod 8: 0 (100%% have at least one p = 1 mod 8)\n");
);

if(#s2_anomalies > 0,
  printf("\n|Sha|=4 curves with bounds[2] != 4 (%d total):\n", #s2_anomalies);
  for(j = 1, #s2_anomalies,
    my(row = s2_anomalies[j]);
    printf("  Cong[%d] | bounds=[%d,%d] (s=%d) | %s\n", row[1], row[3], row[4], row[5], row[6]);
  );
,
  printf("\n|Sha|=4 2-Selmer check: 100%% (%d/%d) have bounds[2] == 4 (exact 2-Selmer excess = 2)\n",
         #sha4_all, #sha4_all);
);
}
quit;
