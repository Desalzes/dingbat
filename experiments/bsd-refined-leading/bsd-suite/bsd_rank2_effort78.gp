\p 19

/* Push ellrank to effort 7 -> 8 on Cong[1858] (min h(P2) >= 61.882)
 * and Cong[3778] (min h(P2) >= 77.878).
 * Runs effort 7 across both curves first, then effort 8 on any still at 1/2.
 */

{
targets = [1858, 3778];
curves = List();
resolved = vector(#targets, k, 0);

for(i = 1, #targets,
  my(n = targets[i]);
  my(Ec0 = ellinit([0, 0, 0, -n^2, 0]));
  my(En = ellchangecurve(Ec0, ellglobalred(Ec0)[2]));
  my(N = ellglobalred(En)[1]);
  my(ar = ellanalyticrank(En));
  my(Lstar = ar[2] / 2);
  my(bsd_base = ellbsd(En));
  listput(curves, [n, En, N, Lstar, bsd_base]);
);

printf("%-10s | %3s | %1s | %10s | %10s | %10s | %10s\n",
       "Curve", "Pts", "e", "Regulator", "BSD_base*R", "Sha_an", "Time");
printf("%s\n", concat(vector(76, k, "-")));

for(eff = 7, 8,
  for(i = 1, #curves,
    if(resolved[i], next);
    my(n = curves[i][1], En = curves[i][2], Lstar = curves[i][4], bsd_base = curves[i][5]);
    my(t0 = getwalltime());
    my(res = ellrank(En, eff));
    my(pts = res[4]);
    my(dt = getwalltime() - t0);
    if(#pts >= 2,
      resolved[i] = 1;
      pts = pts[1..2];
      pts = iferr(ellsaturation(En, pts, 50), err, pts);
      my(reg = matdet(ellheightmatrix(En, pts)));
      my(sha_an = Lstar / (bsd_base * reg));
      printf("Cong[%-4d] | 2/2 | %1d | %10.4f | %10.5f | %10.6f | %7d ms\n",
             n, eff, reg, bsd_base * reg, sha_an, dt);
      printf("    P1 (h=%.3f) = %Ps\n", ellheight(En, pts[1]), pts[1]);
      printf("    P2 (h=%.3f) = %Ps\n", ellheight(En, pts[2]), pts[2]);
    ,
      printf("Cong[%-4d] | %d/2 | %1d | %10s | %10s | %10s | %7d ms (bounds=[%d,%d])\n",
             n, #pts, eff, "N/A", "N/A", "N/A", dt, res[1], res[2]);
    );
  );
);
}
quit;
