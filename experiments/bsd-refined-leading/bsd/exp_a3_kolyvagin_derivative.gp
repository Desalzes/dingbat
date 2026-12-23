default(parisizemax, 512*1024*1024);
default(realprecision, 120);
'x; 'y;

E = ellinit([0, 1, 1, -2, 0]);
N = 389;
D0 = -7;
beta0 = 185;
an = ellan(E, 22000);

w1 = E.omega[1];
w2 = E.omega[2];
Wmat = [real(w1), real(w2); imag(w1), imag(w2)];
Winv = Wmat^-1;

phi2_pol = x^4 + 4*x^2 - 2*x + 3;
psi2_sq_pol = 4*x^3 + 4*x^2 - 8*x + 1;
phi3_pol = x^9 + 24*x^7 - 8*x^6 + 66*x^5 + 156*x^4 - 181*x^3 - 96*x^2 + 105*x - 11;
psi3_sq_pol = 9*x^8 + 24*x^7 - 56*x^6 - 78*x^5 + 150*x^4 - 96*x^3 + 81*x^2 - 18*x + 9;
psi3_pol = 3*x^4 + 4*x^3 - 12*x^2 + 3*x - 3;

{
  my(testpts = [[0, 0], [1, 0], [-1, 1], [3, 5]]);
  for(i = 1, #testpts,
    my(P = testpts[i], x0 = P[1], P2 = ellmul(E, P, 2), P3 = ellmul(E, P, 3));
    if(subst(phi2_pol, x, x0)/subst(psi2_sq_pol, x, x0) != P2[1], error("phi2 mismatch"));
    if(subst(phi3_pol, x, x0)/subst(psi3_sq_pol, x, x0) != P3[1], error("phi3 mismatch"));
  );
}

dist_lat(z) = {
  my(v = Winv * [real(z), imag(z)]~, m1 = round(v[1]), m2 = round(v[2]));
  abs(z - m1*w1 - m2*w2);
};

phi_wn(A, B, C, D) = {
  my(wtau = (B + I*sqrt(-D)) / (2*N*C),
     q = exp(2*Pi*I*wtau),
     M = min(#an, ceil(290 / (2*Pi*imag(wtau))) + 20),
     s = 0, qn = q);
  for(n = 1, M,
    s += (an[n]/n) * qn;
    qn *= q;
  );
  -s;
};

reduced_forms(D) = {
  my(L = List(), amax = floor(sqrt(-D/3)), num, c);
  for(a = 1, amax,
    for(b = -a, a,
      if((b - D) % 2 == 0,
        num = b^2 - D;
        if(num % (4*a) == 0,
          c = num / (4*a);
          if(c >= a && gcd(gcd(a, abs(b)), c) == 1,
            if(a < c || b >= 0,
              if(abs(b) < a || b == a,
                listput(L, Qfb(a, b, c));
              );
            );
          );
        );
      );
    );
  );
  Vec(L);
};

cyclic_forms(D) = {
  my(forms = reduced_forms(D), h = #forms,
     b0 = if(D % 2 == 0, 0, 1),
     idq = Qfb(1, b0, (b0^2 - D)/4),
     gen = 0, seq, cur, ok);
  for(idx = 1, h,
    my(q = forms[idx]);
    seq = vector(h);
    cur = idq;
    ok = 1;
    for(k = 1, h,
      seq[k] = cur;
      if(k > 1 && cur == idq, ok = 0; break);
      cur = qfbred(qfbcompraw(cur, q));
    );
    if(ok && cur == idq, gen = q; break);
  );
  if(gen == 0, error("Class group not cyclic for D=", D));
  [gen, seq];
};

heegner_abc(q, D, beta_ell) = {
  my(a = component(q, 1), b = component(q, 2), c = component(q, 3), k, A, B, C);
  k = lift(Mod(-(b + beta_ell), N) / Mod(2*a, N));
  A = a*k^2 + b*k + c;
  B = -(b + 2*a*k);
  C = a;
  if(A % N != 0 || (B - beta_ell) % (2*N) != 0 || B^2 - 4*A*C != D,
    error("heegner_abc verification failed")
  );
  [A, B, C];
};

min_torsion_dist(z, maxm) = {
  my(bestd = 1e99, bestm = 0, d);
  for(m = 1, maxm,
    d = dist_lat(m*z);
    if(d < bestd, bestd = d; bestm = m);
  );
  [bestd, bestm];
};

test_lindep(B, val) = {
  my(v = concat(B, [-val]), c = lindep(v), den = c[#v], res);
  res = abs(sum(k = 1, #v, c[k] * v[k])) / max(1, abs(den));
  [c, vecmax(abs(c)), abs(den), res];
};

run_a3(ell, p) = {
  my(D_ell = D0 * ell^2, a_ell = ellap(E, ell), kron = kronecker(D0, ell),
     beta_ell = (ell * beta0) % (2*N),
     cg, gen, forms, h, zs, pts, xs, ys, tr_err,
     F_num, F_rat, F_err, F_int, F_fac,
     w = I*sqrt(-D0), x0, B_Q, B_K,
     ld_sig, c_sig, sig_err = 0,
     zP, P, tdP, zP_orb, xP_orb, cob_err, nonK_dist,
     FP_num, FP_rat, FP_err, FP_int, FP_fac, dist_xP = 0,
     ld_xP_Q, ld_xP_K, ld_yP_K, cx, cy,
     comp, C, a_emb, b_emb, rC, theta = 0, best_th = 1e99,
     xP_alg, yP_alg, curve_chk, pr, rev, C_red_y, alpha_y, nf,
     tors_pol, tors_rts, xP_nf, H_p, div_rts, div_fac, fac_degs);

  printf("\n======================================================================\n");
  printf("Experiment A3: (ell=%d, p=%d) | D_ell=%d | a_ell=%d | (D0/ell)=%d\n",
    ell, p, D_ell, a_ell, kron);
  printf("Kolyvagin prime check: p|(ell+1)=%d, p|a_ell=%d, inert=%d\n",
    (ell+1)%p == 0, a_ell%p == 0, kron == -1);
  printf("======================================================================\n");

  cg = cyclic_forms(D_ell);
  gen = cg[1];
  forms = cg[2];
  h = #forms;
  printf("[Step 1] Cyclic class group Pic(O_%d) of order h=%d, generator g=[%d,%d,%d]\n",
    ell, h, component(gen,1), component(gen,2), component(gen,3));

  zs = vector(h);
  pts = vector(h);
  xs = vector(h);
  ys = vector(h);
  for(i = 1, h,
    my(q = forms[i], abc = heegner_abc(q, D_ell, beta_ell));
    zs[i] = phi_wn(abc[1], abc[2], abc[3], D_ell);
    pts[i] = ellztopoint(E, zs[i]);
    xs[i] = pts[i][1];
    ys[i] = pts[i][2];
    printf("  sigma^%d: form=[%d,%d,%d] -> A'=%d, C=%d | dist(z,Lam)=%.3e | x=%.6f%+.6fi\n",
      i-1, component(q,1), component(q,2), component(q,3),
      abc[1]/N, abc[3], dist_lat(zs[i]), real(xs[i]), imag(xs[i]));
  );

  tr_err = dist_lat(vecsum(zs));
  printf("  Trace collapse dist(Tr(y_ell), Lam) = %.3e\n", tr_err);

  F_num = prod(i = 1, h, x - xs[i]);
  F_rat = bestappr(real(F_num), 10^30);
  F_err = vecmax(abs(Vec(F_num - F_rat)));
  F_int = F_rat * denominator(content(F_rat));
  F_fac = factor(F_int);
  printf("  F_%d(x) coeff err = %.3e | irreducible deg=%d (num factors=%d)\n",
    ell, F_err, poldegree(F_int), matsize(F_fac)[1]);
  printf("  F_%d(x) = %Ps\n", ell, F_int);

  x0 = xs[1];
  B_Q = vector(h, j, x0^(j-1));
  B_K = concat(B_Q, vector(h, j, w * x0^(j-1)));

  /* Verify Galois action sigma(x_i) = x_{i+1} */
  ld_sig = test_lindep(B_K, xs[2]);
  c_sig = ld_sig[1];
  for(i = 1, h,
    my(xi = xs[i], nxt = xs[(i % h) + 1], val);
    val = (sum(j = 1, h, c_sig[j]*xi^(j-1)) + w*sum(j = 1, h, c_sig[h+j]*xi^(j-1))) / c_sig[2*h+1];
    sig_err = max(sig_err, abs(val - nxt));
  );
  printf("  Galois cycle check max_i |sigma(x_i) - x_{i+1}| = %.3e (lindep max|c|=%Ps)\n",
    sig_err, ld_sig[2]);

  /* Step 2: Kolyvagin derivative P_ell = sum_{i=1}^ell i * sigma^i(y_ell) */
  zP = sum(i = 1, ell, i * zs[i+1]);
  P = ellztopoint(E, zP);
  tdP = min_torsion_dist(zP, 24);
  printf("\n[Step 2] Kolyvagin derivative P_%d = D_%d y_%d:\n", ell, ell, ell);
  printf("  dist(z(P_%d), Lam) = %.3e | min_{m<=24} dist(m*zP, Lam) = %.3e (m=%d)\n",
    ell, dist_lat(zP), tdP[1], tdP[2]);
  printf("  x(P_%d) = %.10f %+.10fi\n", ell, real(P[1]), imag(P[1]));
  printf("  y(P_%d) = %.10f %+.10fi\n", ell, real(P[2]), imag(P[2]));

  zP_orb = vector(h, k, sum(i = 1, ell, i * zs[((i + k - 1) % h) + 1]));
  xP_orb = vector(h, k, ellztopoint(E, zP_orb[k])[1]);
  for(k = 1, h,
    my(is_new = 1);
    for(j = 1, k-1, if(abs(xP_orb[k] - xP_orb[j]) < 1e-40, is_new = 0));
    if(is_new, dist_xP++);
  );
  printf("  Distinct x-coordinates in Gal(K[%d]/K)-orbit of P_%d: %d / %d\n",
    ell, ell, dist_xP, h);

  FP_num = prod(k = 1, h, x - xP_orb[k]);
  FP_rat = bestappr(real(FP_num), 10^40);
  FP_err = vecmax(abs(Vec(FP_num - FP_rat)));
  printf("  Orbit poly of x(P_%d) over Q: coeff err = %.3e\n", ell, FP_err);
  if(FP_err < 1e-40,
    FP_int = FP_rat * denominator(content(FP_rat));
    FP_fac = factor(FP_int);
    printf("  Orbit poly factor degrees over Q: %Ps\n", [poldegree(f) | f <- Vec(FP_fac[,1])]);
  );

  ld_xP_Q = test_lindep(B_Q, P[1]);
  ld_xP_K = test_lindep(B_K, P[1]);
  ld_yP_K = test_lindep(B_K, P[2]);
  printf("  Field membership of x(P_%d):\n", ell);
  printf("    in Q(x0) [deg %d]: max|c|=%Ps, |den|=%Ps, res=%.3e\n",
    h, ld_xP_Q[2], ld_xP_Q[3], ld_xP_Q[4]);
  printf("    in K[%d]  [deg %d]: max|c|=%Ps, |den|=%Ps, res=%.3e\n",
    ell, 2*h, ld_xP_K[2], ld_xP_K[3], ld_xP_K[4]);
  printf("  Field membership of y(P_%d) in K[%d]: max|c|=%Ps, |den|=%Ps, res=%.3e\n",
    ell, ell, ld_yP_K[2], ld_yP_K[3], ld_yP_K[4]);

  /* Step 3: Coboundary identity (sigma - 1) P_ell = (ell + 1) y_ell */
  cob_err = dist_lat(zP_orb[2] - zP_orb[1] - (ell + 1)*zs[1]);
  nonK_dist = dist_lat(zP_orb[2] - zP_orb[1]);
  printf("\n[Step 3] Kolyvagin coboundary identity:\n");
  printf("  dist((sigma - 1) P_%d - (%d)*y_%d, Lam) = %.3e\n", ell, ell+1, ell, cob_err);
  printf("  dist((sigma - 1) P_%d, Lam) = %.3e (non-zero => P_%d not in E(K))\n",
    ell, nonK_dist, ell);

  /* Step 4a: Numerical p-divisibility test via p^2 complex division points */
  printf("\n[Step 4a] Numerical p-divisibility test (%d^2 = %d candidates Q with %d*Q = P_%d):\n",
    p, p^2, p, ell);
  for(a = 0, p-1,
    for(b = 0, p-1,
      my(zQ = (zP + a*w1 + b*w2)/p, Q = ellztopoint(E, zQ),
         chk = dist_lat(p*zQ - zP), ldQ = test_lindep(B_K, Q[1]));
      printf("  Q(%d,%d): dist(p*zQ-zP)=%.2e | x(Q) in K[%d] lindep: max|c|=%Ps, |den|=%Ps, res=%.3e\n",
        a, b, chk, ell, ldQ[2], ldQ[3], ldQ[4]);
    );
  );

  /* Step 4b: Exact algebraic certification over K[ell] */
  printf("\n[Step 4b] Exact algebraic certification over K[%d]:\n", ell);
  comp = polcompositum(x^2 + 7, F_int, 1)[1];
  C = comp[1]; a_emb = comp[2]; b_emb = comp[3];
  rC = polroots(C);
  for(i = 1, #rC,
    my(d = abs(subst(lift(a_emb), x, rC[i]) - w) + abs(subst(lift(b_emb), x, rC[i]) - x0));
    if(d < best_th, best_th = d; theta = rC[i]);
  );
  printf("  Compositum K[%d] deg=%d | embedding match err = %.3e\n",
    ell, poldegree(C), best_th);

  cx = ld_xP_K[1];
  cy = ld_yP_K[1];
  xP_alg = (sum(j = 1, h, cx[j]*b_emb^(j-1)) + a_emb*sum(j = 1, h, cx[h+j]*b_emb^(j-1))) / cx[2*h+1];
  yP_alg = (sum(j = 1, h, cy[j]*b_emb^(j-1)) + a_emb*sum(j = 1, h, cy[h+j]*b_emb^(j-1))) / cy[2*h+1];
  curve_chk = yP_alg^2 + yP_alg - (xP_alg^3 + xP_alg^2 - 2*xP_alg);
  printf("  EXACT Weierstrass check y(P)^2+y(P)-(x(P)^3+x(P)^2-2*x(P)) == 0 in K[%d]: %d\n",
    ell, curve_chk == 0);

  if(curve_chk == 0,
    pr = polredbest(C, 1);
    rev = modreverse(pr[2]);
    C_red_y = subst(pr[1], x, y);
    alpha_y = Mod(subst(lift(rev), x, y), C_red_y);
    if(subst(C, x, alpha_y) != 0, error("polredbest modreverse mismatch"));
    nf = nfinit(C_red_y);
    tors_pol = if(p == 2, psi2_sq_pol, psi3_pol);
    tors_rts = nfroots(nf, tors_pol);
    printf("  EXACT torsion check: roots of psi_%d(x) in K[%d] = %d (E(K[%d])[%d] = 0 => res injective)\n",
      p, ell, #tors_rts, ell, p);

    xP_nf = subst(lift(xP_alg), x, alpha_y);
    H_p = if(p == 2, phi2_pol - xP_nf * psi2_sq_pol, phi3_pol - xP_nf * psi3_sq_pol);
    div_rts = nfroots(nf, H_p);
    div_fac = nffactor(nf, H_p);
    fac_degs = [poldegree(f) | f <- Vec(div_fac[,1])];
    printf("  EXACT %d-division poly H_%d(x) over K[%d]:\n", p, p, ell);
    printf("    number of roots in K[%d] = %d\n", ell, #div_rts);
    printf("    irreducible factor degrees over K[%d] = %Ps\n", ell, fac_degs);
    if(#div_rts > 0,
      for(r = 1, #div_rts,
        my(xr = div_rts[r], disc_y = 4*xr^3 + 4*xr^2 - 8*xr + 1,
           yrts = nfroots(nf, x^2 - disc_y));
        printf("    root #%d: 4x^3+4x^2-8x+1 is square in K[%d]? %d\n", r, ell, #yrts > 0);
      );
    );
  );
};

printf("=== Experiment A3: Kolyvagin Derivative & Non-Triviality of kappa_ell on 389a1 ===\n");
printf("Curve: 389a1 [0,1,1,-2,0], N=389, r=2, w_N=-1 | K = Q(sqrt(-7)), beta0=185\n");
run_a3(3, 2);
run_a3(5, 3);
quit;
