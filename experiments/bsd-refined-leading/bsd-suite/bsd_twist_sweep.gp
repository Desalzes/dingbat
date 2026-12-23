\p 19

/* Small-conductor BSD family sweeps:
 * 1) Non-CM quadratic twists of 11a1 for fundamental |D| <= 500 (N <= 2.75e6)
 * 2) CM congruent-number family y^2 = x^3 - n^2*x for squarefree n <= 1000 (N <= 3.2e7)
 */

sweep_family(title, curves) =
{
  my(t0 = getwalltime(), total = #curves, maxN = 0);
  my(rcount = [0, 0, 0, 0, 0]); /* r = 0, 1, 2, 3, >=4 */
  my(sha_hits = List(), rank_jumps = List());
  my(max_sq_err = 0.0, sq_checked = 0);

  for(i = 1, total,
    my(param = curves[i][1], E = curves[i][2]);
    my(N = ellglobalred(E)[1]);
    if(N > maxN, maxN = N);
    my(w = ellrootno(E));
    my(r, Lstar);

    if(w == 1,
      my(L0 = lfun(E, 1));
      if(abs(L0) > 1e-6,
        r = 0;
        Lstar = L0;
        my(bsd_base = ellbsd(E));
        my(sha_an = Lstar / bsd_base);
        my(sq_root = round(sqrt(max(0.0, sha_an))));
        my(err = abs(sha_an - sq_root^2));
        if(err > max_sq_err, max_sq_err = err);
        sq_checked++;
        if(sha_an > 1.5, listput(sha_hits, [sha_an, param, N, Lstar, bsd_base]));
      ,
        my(ar = ellanalyticrank(E));
        r = ar[1];
        Lstar = ar[2] / r!;
        listput(rank_jumps, [r, param, N, w, Lstar]);
      );
    ,
      my(L1 = lfun(E, 1, 1));
      if(abs(L1) > 1e-6,
        r = 1;
        Lstar = L1;
      ,
        my(ar = ellanalyticrank(E));
        r = ar[1];
        Lstar = ar[2] / r!;
        listput(rank_jumps, [r, param, N, w, Lstar]);
      );
    );

    if(r <= 3, rcount[r + 1]++, rcount[5]++);
  );

  my(dt = getwalltime() - t0);
  printf("\n=== %s ===\n", title);
  printf("Curves: %d | Max N: %d | Time: %d ms (%.2f ms/curve)\n", total, maxN, dt, dt * 1.0 / total);
  printf("Ranks: r=0: %d | r=1: %d | r=2: %d | r=3: %d | r>=4: %d\n", rcount[1], rcount[2], rcount[3], rcount[4], rcount[5]);
  printf("Rank-0 Sha square check: %d curves checked | max |Sha_an - k^2| = %.2e\n", sq_checked, max_sq_err);

  my(shav = vecsort(Vec(sha_hits), 1, 4));
  my(ntop = min(10, #shav));
  printf("\nTop %d nontrivial |Sha|_an (rank 0, %d total with |Sha| > 1):\n", ntop, #shav);
  printf("%8s | %10s | %12s | %12s | %10s\n", "Param", "Conductor", "L(E,1)", "BSD_base", "Sha_an");
  printf("%s\n", concat(vector(64, k, "-")));
  for(k = 1, ntop,
    my(row = shav[k]);
    printf("%8d | %10d | %12.6f | %12.6f | %10.6f\n", row[2], row[3], row[4], row[5], row[1]);
  );

  my(rjv = vecsort(Vec(rank_jumps), [1, 3], 4));
  my(nrj = min(15, #rjv));
  printf("\nRank jumps (r >= 2): %d total (showing top %d by rank):\n", #rjv, nrj);
  printf("%8s | %10s | %3s | %2s | %14s\n", "Param", "Conductor", "w", "r", "L^(r)(1)/r!");
  printf("%s\n", concat(vector(50, k, "-")));
  for(k = 1, nrj,
    my(row = rjv[k]);
    printf("%8d | %10d | %3d | %2d | %14.6f\n", row[2], row[3], row[4], row[1], row[5]);
  );
};

{
/* 1) Quadratic twists of 11a1 (non-CM), fundamental |D| <= 500 */
E11 = ellinit([0, -1, 1, -10, -20]);
twists_11a1 = List();
for(D = -500, 500,
  if(D != 1 && isfundamental(D),
    my(E0 = ellinit(elltwist(E11, D)));
    my(Ed = ellchangecurve(E0, ellglobalred(E0)[2]));
    listput(twists_11a1, [D, Ed]);
  );
);
sweep_family("1/2 Non-CM Quadratic Twists of 11a1 (|D| <= 500)", Vec(twists_11a1));

/* 2) Congruent number curves y^2 = x^3 - n^2*x (CM), squarefree n <= 1000 */
cong_curves = List();
for(n = 1, 1000,
  if(issquarefree(n),
    my(E0 = ellinit([0, 0, 0, -n^2, 0]));
    my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
    listput(cong_curves, [n, En]);
  );
);
sweep_family("2/2 CM Congruent-Number Curves E_n (squarefree n <= 1000)", Vec(cong_curves));
}
quit;
