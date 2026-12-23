default(parisizemax, 4*1024*1024*1024);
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
    if(flag != "" || p <= 19, printf("    p=%d: a_p=%d  v_p(e_p)=%d  v_p(R_p)=%d  sum=%d%s\n", p, ap, ve, vRp, ve + vRp, flag));
  );
};

check_padic_bsd_full(label, E, pts, r, p, prec) = {
  my(N, tam, tors, c_inf, ap, alpha, e_fac, s2, Hvec, H, Rp, vRp, M, xsym, Mp, mu, Lser, k, ck, logp, log_ratio, bsd_rhs_const);
  N = ellglobalred(E)[1];
  tam = ellglobalred(E)[3];
  tors = elltors(E)[1];
  c_inf = if(E.disc > 0, 2, 1);
  ap = ellap(E, p);
  alpha = unit_root_ap(ap, p, prec + 6);
  e_fac = (1 - 1/alpha)^2;
  s2 = ellpadics2(E, p, prec + 2);
  Hvec = ellpadicheightmatrix(E, p, prec + 2, pts);
  H = Hvec[1] - s2 * Hvec[2];
  Rp = matdet(H);
  vRp = valuation(Rp, p);
  printf("\n--- p-adic BSD full check: %s at p=%d (prec=%d) ---\n", label, p, prec);
  gettime();
  [M, xsym] = msfromell(E, 1);
  Mp = mspadicinit(M, p, prec);
  mu = mspadicmoments(Mp, xsym);
  Lser = mspadicseries(mu, 0);
  printf("  modular symbols + series done (%d ms)\n", gettime());
  for(k = 0, r, ck = polcoef(Lser, k); printf("  c_%d: val=%s  %s\n", k, valuation(ck, p), ck));
  ck = polcoef(Lser, r);
  logp = log(1 + p + O(p^(prec + 4)));
  bsd_rhs_const = e_fac * Rp * tam / tors^2;
  log_ratio = (ck * logp^r) / bsd_rhs_const;
  printf("  expected c_inf*|Sha| (if |Sha|=1): %d  |  log_ratio = %s\n", c_inf, log_ratio);
};

{
  print("=================================================================");
  print("TRACK A: RANK-4 234446a1, 5077a1 HIGH-PREC & RANK-2 |Sha|>=4 HUNT");
  print("=================================================================");

  plist_med = [5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97];

  print("\n### PART 1: RANK-4 CURVE 234446.a1 ([1, -1, 0, -79, 289]) ###");
  E4 = ellinit([1, -1, 0, -79, 289]);
  rk4 = ellrank(E4);
  printf("  ellrank(234446a1) = [%d, %d], #gens=%d\n", rk4[1], rk4[2], #rk4[4]);
  if(#rk4[4] == 4,
    check_complex_bsd("234446.a1", E4, rk4[4]);
    scan_padic_regs("234446.a1", E4, rk4[4], 4, [5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47], 5);
  );

  print("\n### PART 2: RANK-3 5077a1 REGULATOR SCAN (p<=97) & PREC=5 P-ADIC BSD ###");
  E3 = ellinit([0, 0, 1, -7, 6]);
  pts3 = [[1, 0], [2, 0], [0, 2]];
  scan_padic_regs("5077a1", E3, pts3, 3, plist_med, 6);
  check_padic_bsd_full("5077a1", E3, pts3, 3, 5, 5);
  check_padic_bsd_full("5077a1", E3, pts3, 3, 7, 5);

  print("\n### PART 3: JASWAL CONGRUENT NUMBER CURVE E34 (y^2=x^3-1156x) ###");
  E34 = ellinit([0, 0, 0, -1156, 0]);
  pts34 = [[-16, 120], [-2, 48]];
  check_complex_bsd("E34 (y^2=x^3-1156x)", E34, pts34);
  scan_padic_regs("E34", E34, pts34, 2, plist_med, 6);

  print("\n### PART 4: MORDELL CURVE HUNT FOR RANK-2 WITH |Sha|_an >= 4 ###");
  found = 0;
  for(k = -350, 350,
    if(k == 0 || found >= 4, next());
    Ek = ellinit([0, 0, 0, 0, k]);
    grk = ellglobalred(Ek);
    Nk = grk[1];
    if(Nk > 120000, next());
    if(ellrootno(Ek) != 1, next());
    if(abs(lfun(Ek, 1)) > 1e-5, next());
    ark = ellanalyticrank(Ek);
    if(ark[1] != 2, next());
    rkk = ellrank(Ek);
    if(#rkk[4] != 2, next());
    Hk = ellheightmatrix(Ek, rkk[4]);
    regk = matdet(Hk);
    cinfk = if(Ek.disc > 0, 2, 1);
    Omk = cinfk * real(Ek.omega[1]);
    torsk = elltors(Ek)[1];
    tamk = grk[3];
    shak = (ark[2] / 2) * torsk^2 / (Omk * regk * tamk);
    if(shak > 3.5,
      found++;
      printf("  [HIT] y^2 = x^3 + (%d)  N=%d  |Sha|_an=%.8f  |tors|=%d  prod(c_v)=%d  gens=%s\n", k, Nk, shak, torsk, tamk, rkk[4]);
      scan_padic_regs(Str("Mordell k=", k), Ek, rkk[4], 2, [5, 7, 11, 13, 17, 19, 23, 29, 31], 6);
    );
  );
  printf("  Mordell scan complete: found %d hits with |Sha|_an >= 4.\n", found);
  print("\nDONE.");
}
quit;
