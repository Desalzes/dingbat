\p 19

/* Rank-2 Mordell-Weil regulator & nontrivial |Sha| > 1 hunt across:
 * 1) Non-CM quadratic twists of 11a1 (|D| <= 2000) -> 74 rank-2 curves
 * 2) CM congruent-number curves E_n (squarefree n <= 5000) -> 241 rank-2 curves
 */

hunt_r2(title, curves) =
{
  my(t0 = getwalltime(), total_r2 = 0, resolved = 0, sq_ok = 0);
  my(max_sq_err = 0.0);
  my(sha_hits = List(), non_sq = List(), unresolved = List());

  for(i = 1, #curves,
    my(param = curves[i][1], E = curves[i][2]);
    if(ellrootno(E) != 1, next);
    my(L0 = lfun(E, 1));
    if(abs(L0) > 1e-7, next);

    my(ar = ellanalyticrank(E));
    if(ar[1] != 2, next);
    total_r2++;

    my(N = ellglobalred(E)[1]);
    my(Lstar = ar[2] / 2);
    my(bsd_base = ellbsd(E));

    my(res, pts = []);
    for(eff = 0, 1,
      res = ellrank(E, eff);
      pts = res[4];
      if(#pts >= 2, break);
    );

    if(#pts >= 2,
      resolved++;
      pts = pts[1..2];
      pts = iferr(ellsaturation(E, pts, 20), err, pts);
      my(reg = matdet(ellheightmatrix(E, pts)));
      my(sha_an = Lstar / (bsd_base * reg));
      my(k = round(sqrt(max(0.0, sha_an))));
      my(err = abs(sha_an - k^2));

      if(err < 1e-4,
        sq_ok++;
        if(err > max_sq_err, max_sq_err = err);
        if(k >= 2,
          listput(sha_hits, [sha_an, param, N, Lstar, reg, bsd_base * reg, pts]);
        );
      ,
        listput(non_sq, [sha_an, param, N, Lstar, reg, bsd_base * reg, pts]);
      );
    ,
      listput(unresolved, [param, N, Lstar, #pts, res[1], res[2]]);
    );
  );

  my(dt = getwalltime() - t0);
  printf("\n=== %s ===\n", title);
  printf("Rank-2 found: %d | Resolved 2/2: %d | Unresolved: %d | Time: %d ms\n",
         total_r2, resolved, #unresolved, dt);
  printf("Square-Sha verified: %d/%d (max |Sha_an - k^2| = %.2e) | Non-square/unsat: %d\n",
         sq_ok, resolved, max_sq_err, #non_sq);

  printf("\nNontrivial |Sha|_an > 1 hits: %d total\n", #sha_hits);
  if(#sha_hits > 0,
    my(shav = vecsort(Vec(sha_hits), [1, 3], 4));
    printf("%8s | %11s | %11s | %10s | %11s | %10s\n",
           "Param", "Conductor", "L''(1)/2!", "Regulator", "BSD_base*R", "Sha_an");
    printf("%s\n", concat(vector(76, j, "-")));
    for(j = 1, #shav,
      my(row = shav[j]);
      printf("%8d | %11d | %11.5f | %10.5f | %11.5f | %10.6f\n",
             row[2], row[3], row[4], row[5], row[6], row[1]);
      printf("    P1 = %Ps\n    P2 = %Ps\n", row[7][1], row[7][2]);
    );
  );

  if(#non_sq > 0,
    my(nsv = vecsort(Vec(non_sq), 1, 4));
    printf("\nNon-square ratios (likely unsaturation index > 1): %d total\n", #nsv);
    printf("%8s | %11s | %11s | %10s | %10s\n",
           "Param", "Conductor", "L''(1)/2!", "Regulator", "Ratio");
    printf("%s\n", concat(vector(62, j, "-")));
    for(j = 1, min(15, #nsv),
      my(row = nsv[j]);
      printf("%8d | %11d | %11.5f | %10.5f | %10.6f\n",
             row[2], row[3], row[4], row[5], row[1]);
    );
  );

  if(#unresolved > 0,
    printf("\nUnresolved at effort <= 1: %d total (showing up to 15):\n", #unresolved);
    printf("%8s | %11s | %11s | %3s | %8s\n", "Param", "Conductor", "L''(1)/2!", "Pts", "Bounds");
    printf("%s\n", concat(vector(53, j, "-")));
    for(j = 1, min(15, #unresolved),
      my(row = unresolved[j]);
      printf("%8d | %11d | %11.5f | %3d | [%d, %d]\n",
             row[1], row[2], row[3], row[4], row[5], row[6]);
    );
  );
};

{
/* 1) Quadratic twists of 11a1 (non-CM), fundamental |D| <= 2000 */
E11 = ellinit([0, -1, 1, -10, -20]);
twists_11a1 = List();
for(D = -2000, 2000,
  if(D != 1 && isfundamental(D),
    my(E0 = ellinit(elltwist(E11, D)));
    my(Ed = ellchangecurve(E0, ellglobalred(E0)[2]));
    listput(twists_11a1, [D, Ed]);
  );
);
hunt_r2("1/2 Non-CM 11a1 Rank-2 Twists (|D| <= 2000)", Vec(twists_11a1));

/* 2) Congruent number curves E_n (CM), squarefree n <= 5000 */
cong_curves = List();
for(n = 1, 5000,
  if(issquarefree(n),
    my(E0 = ellinit([0, 0, 0, -n^2, 0]));
    my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
    listput(cong_curves, [n, En]);
  );
);
hunt_r2("2/2 CM Congruent-Number Rank-2 Curves (squarefree n <= 5000)", Vec(cong_curves));
}
quit;
