default(parisizemax, 1024*1024*1024);
default(realprecision, 38);

unit_root_ap(ap, p, prec) = {
  my(rts);
  rts = polrootspadic(x^2 - ap*x + p, p, prec);
  if(valuation(rts[1], p) == 0, return(rts[1]), return(rts[2]));
};

check_complex_bsd(label, E, pts) = {
  my(gr, N, tam, tors, c_inf, omega_plus, Omega_E, ar, r, L_r, L_lead, H, reg, sha_an);
  gr = ellglobalred(E);
  N = gr[1];
  tam = gr[3];
  tors = elltors(E)[1];
  c_inf = if(E.disc > 0, 2, 1);
  omega_plus = real(E.omega[1]);
  Omega_E = c_inf * omega_plus;
  ar = ellanalyticrank(E);
  r = ar[1];
  L_r = ar[2];
  L_lead = L_r / (r!);
  H = ellheightmatrix(E, pts);
  reg = matdet(H);
  sha_an = L_lead * tors^2 / (Omega_E * reg * tam);
  printf("\n[%s] N=%d  disc=%d  c_inf=%d  r_an=%d  |tors|=%d  prod(c_v)=%d\n", label, N, E.disc, c_inf, r, tors, tam);
  printf("  pts=%s\n", pts);
  printf("  Omega_E=%.15f  Reg_E=%.15f  L^(r)(E,1)/r!=%.15f\n", Omega_E, reg, L_lead);
  printf("  |Sha|_an=%.12f\n", sha_an);
  return([N, tam, tors, c_inf, r, reg, L_lead, sha_an]);
};

scan_padic_regs(label, E, pts, r, plist, prec) = {
  my(N, i, p, ap, alpha, e_fac, ve, s2, Hvec, H, Rp, vRp, flag);
  N = ellglobalred(E)[1];
  printf("  p-adic regulator scan for %s (r=%d):\n", label, r);
  for(i = 1, #plist,
    p = plist[i];
    if(N % p == 0, next());
    ap = ellap(E, p);
    if(ap % p == 0, next());
    alpha = unit_root_ap(ap, p, prec + 4);
    e_fac = (1 - 1/alpha)^2;
    ve = valuation(e_fac, p);
    s2 = ellpadics2(E, p, prec);
    Hvec = ellpadicheightmatrix(E, p, prec, pts);
    H = Hvec[1] - s2 * Hvec[2];
    Rp = matdet(H);
    vRp = valuation(Rp, p);
    flag = "";
    if(ve > 0, flag = " [ANOMALOUS]");
    if(ve + vRp > r, flag = Str(flag, " [EXCESS +", ve + vRp - r, "]"));
    if(ve + vRp < r, flag = Str(flag, " [DEFICIT ", ve + vRp - r, "]"));
    if(flag != "" || p <= 13, printf("    p=%d: a_p=%d  v_p(e_p)=%d  v_p(R_p)=%d  sum=%d%s\n", p, ap, ve, vRp, ve + vRp, flag));
  );
};

{
  print("=================================================================");
  print("TRACK A PART 2: 234446a1 SATURATED + E34 + MORDELL RANK-2 |Sha|>=4");
  print("=================================================================");

  plist_med = [5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97];

  print("\n### PART 1: RANK-4 234446.a1 SATURATED BASIS & p<=97 REGULATOR SCAN ###");
  E4 = ellinit([1, -1, 0, -79, 289]);
  rk4 = ellrank(E4);
  sat4 = ellsaturation(E4, rk4[4], 10);
  check_complex_bsd("234446.a1 (saturated)", E4, sat4);
  scan_padic_regs("234446.a1 (saturated)", E4, sat4, 4, plist_med, 6);

  print("\n### PART 2: JASWAL CONGRUENT NUMBER CURVE E34 (y^2=x^3-1156x) ###");
  E34 = ellinit([0, 0, 0, -1156, 0]);
  pts34 = [[-16, 120], [-2, 48]];
  check_complex_bsd("E34 (y^2=x^3-1156x)", E34, pts34);
  scan_padic_regs("E34", E34, pts34, 2, plist_med, 6);

  print("\n### PART 3: MORDELL CURVE HUNT FOR RANK-2 WITH |Sha|_an >= 4 ###");
  found = 0;
  scanned_r2 = 0;
  for(k = -500, 500,
    if(k == 0 || found >= 5, next());
    Ek = ellinit([0, 0, 0, 0, k]);
    grk = ellglobalred(Ek);
    Nk = grk[1];
    if(Nk > 150000, next());
    if(ellrootno(Ek) != 1, next());
    if(abs(lfun(Ek, 1)) > 1e-5, next());
    ark = ellanalyticrank(Ek);
    if(ark[1] != 2, next());
    scanned_r2++;
    rkk = ellrank(Ek);
    if(#rkk[4] != 2, next());
    satk = ellsaturation(Ek, rkk[4], 10);
    Hk = ellheightmatrix(Ek, satk);
    regk = matdet(Hk);
    cinfk = if(Ek.disc > 0, 2, 1);
    Omk = cinfk * real(Ek.omega[1]);
    torsk = elltors(Ek)[1];
    tamk = grk[3];
    shak = (ark[2] / 2) * torsk^2 / (Omk * regk * tamk);
    if(shak > 3.5,
      found++;
      printf("  [HIT] y^2 = x^3 + (%d)  N=%d  |Sha|_an=%.8f  |tors|=%d  prod(c_v)=%d  gens=%s\n", k, Nk, shak, torsk, tamk, satk);
      scan_padic_regs(Str("Mordell k=", k), Ek, satk, 2, [5, 7, 11, 13, 17, 19, 23, 29, 31], 6);
    );
  );
  printf("  Mordell scan complete: checked %d rank-2 curves, found %d hits with |Sha|_an >= 4.\n", scanned_r2, found);
  print("\nDONE.");
}
quit;
