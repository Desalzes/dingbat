\p 19

/* Verify algebraic generators, Mordell-Weil regulators, and full BSD formula
 * on all 11 rank-3 curves discovered in bsd_twist_sweep_ext.gp.
 */

verify_r3(label, E) =
{
  my(t0 = getwalltime());
  my(N = ellglobalred(E)[1]);
  my(ar = ellanalyticrank(E));
  my(r = ar[1], Lstar = ar[2] / r!);
  my(bsd_base = ellbsd(E));

  my(res, pts = [], eff_used = 0);
  for(eff = 0, 2,
    eff_used = eff;
    res = ellrank(E, eff);
    pts = res[4];
    if(#pts >= r, break);
  );

  if(#pts >= r && r > 0,
    pts = pts[1..r];
    pts = iferr(ellsaturation(E, pts, 50), err, pts);
    my(H = ellheightmatrix(E, pts));
    my(reg = matdet(H));
    my(ratio = Lstar / (bsd_base * reg));
    my(dt = getwalltime() - t0);
    printf("%-14s | %10d | %d/%d | %1d | %11.5f | %11.5f | %10.6f | %6d ms\n",
           label, N, #pts, r, eff_used, Lstar, bsd_base * reg, ratio, dt);
    for(j = 1, #pts,
      printf("    P%d = %Ps\n", j, pts[j]);
    );
  ,
    my(dt = getwalltime() - t0);
    printf("%-14s | %10d | %d/%d | %1d | %11.5f | %11s | %10s | %6d ms (bounds=[%d,%d])\n",
           label, N, #pts, r, eff_used, Lstar, "N/A", "N/A", dt, res[1], res[2]);
    for(j = 1, #pts,
      printf("    P%d = %Ps\n", j, pts[j]);
    );
  );
};

{
printf("%-14s | %10s | %3s | %1s | %11s | %11s | %10s | %9s\n",
       "Curve", "Conductor", "Pts", "e", "L^(3)/3!", "BSD_base*R", "Sha_an", "Time");
printf("%s\n", concat(vector(91, k, "-")));

/* 1) Non-CM 11a1 quadratic twists (4 hits) */
E11 = ellinit([0, -1, 1, -10, -20]);
r3_11a1 = [-824, -1007, 1393, -1799];
for(i = 1, #r3_11a1,
  my(D = r3_11a1[i]);
  my(E0 = ellinit(elltwist(E11, D)));
  my(Ed = ellchangecurve(E0, ellglobalred(E0)[2]));
  verify_r3(Str("11a1[", D, "]"), Ed);
);

printf("%s\n", concat(vector(91, k, "-")));

/* 2) CM congruent-number curves (7 hits) */
r3_cong = [1254, 2774, 3502, 2605, 4199, 4669, 4895];
for(i = 1, #r3_cong,
  my(n = r3_cong[i]);
  my(E0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(E0, ellglobalred(E0)[2]));
  verify_r3(Str("Cong[", n, "]"), En);
);
}
quit;
