\p 28

/* Push ellrank(E_2n, eff) for eff = 9, 10, 11, 12 on the last unresolved curve
 * from the 1M {1, 1, 3} mod 8 scan:
 *   n = 633859 -> 2n = 1267718  (19 * 73 * 457)
 *   R * |Sha| = 1163.6669752935  (implied h(P) ~ 72.73 if |Sha| = 16)
 */

{
n = 633859;
d = 2 * n;
printf("====================================================================\n");
printf("Target: Cong[%d] -> [%d] | 19(3) * 73(1) * 457(1)\n", n, d);
printf("====================================================================\n");

t0 = getwalltime();
E0 = ellinit([0, 0, 0, -d^2, 0]);
g0 = ellglobalred(E0);
E2 = ellchangecurve(E0, g0[2]);
N = g0[1];
cprod = g0[3];
bsd = ellbsd(E2);
ar = ellanalyticrank(E2);
r = ar[1];
Lstar = ar[2] / r!;
prod_R_Sha = Lstar / bsd;
printf("Conductor N = %d | cprod = %d | r_an = %d\n", N, cprod, r);
printf("L*(E_2n, 1) = %.10f | bsd = %.10e | R * |Sha| = %.10f (%d ms)\n",
       Lstar, bsd, prod_R_Sha, getwalltime() - t0);
printf("Implied h(P) if |Sha|=16: %.6f | if |Sha|=64: %.6f | if |Sha|=144: %.6f\n",
       prod_R_Sha / 16, prod_R_Sha / 64, prod_R_Sha / 144);

pt = [];
src = "none";

for(eff = 9, 12,
  my(te = getwalltime());
  printf("  Running ellrank(E_2n, %d)...\n", eff);
  my(res = iferr(ellrank(E2, eff), err, printf("  ellrank(eff=%d) error: %s\n", eff, err); []));
  if(#res >= 4,
    printf("  ellrank(eff=%d): rmin=%d rmax=%d s=%d pts=%d (%d ms)\n",
           eff, res[1], res[2], res[3], #res[4], getwalltime() - te);
    if(#res[4] >= 1,
      pt = res[4][1];
      src = Str("ellrank(eff=", eff, ")");
      break;
    );
  );
);

if(#pt == 0,
  printf("  RESULT: STILL UNRESOLVED after ellrank(eff=9..12)\n");
,
  h_raw = ellheight(E2, pt);
  sha_raw = prod_R_Sha / h_raw;
  printf("  Raw point (%s): oncurve=%d | h_raw = %.10f | (R*|Sha|)/h_raw = %.10f\n",
         src, ellisoncurve(E2, pt), h_raw, sha_raw);

  ts = getwalltime();
  psat_v = iferr(ellsaturation(E2, [pt], 200), err,
                 printf("  ellsaturation error: %s\n", err); [pt]);
  psat = psat_v[1];
  h_sat = ellheight(E2, psat);
  sha_sat = prod_R_Sha / h_sat;
  idx = round(sqrt(h_raw / h_sat));
  k = round(sqrt(max(0.0, sha_sat)));
  sha_int = if(abs(sha_sat - k^2) < 1e-4, k^2, -1);

  printf("  Saturated (B=200, %d ms): index=%d | h_sat = %.10f | |Sha|_an = %.10f | |Sha|_int = %d\n",
         getwalltime() - ts, idx, h_sat, sha_sat, sha_int);
  printf("  Generator x-digits: num=%d den=%d | y-digits: num=%d den=%d\n",
         #Str(numerator(psat[1])), #Str(denominator(psat[1])),
         #Str(numerator(psat[2])), #Str(denominator(psat[2])));
  if(#Str(psat) <= 400,
    printf("  Generator P = %s\n", Str(psat));
  );
);
}
quit;
