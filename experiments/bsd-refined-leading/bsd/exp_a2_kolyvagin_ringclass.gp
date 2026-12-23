default(realprecision, 57);
default(parisizemax, 512*1024*1024);

E = ellinit([0, 1, 1, -2, 0]);
N = 389;
epsN = -1;
om1 = E.omega[1];
om2 = E.omega[2];

M = 14000;
an = ellan(E, M);

dist_lat(z) = {
  my(v = imag(z) / imag(om2), u = (real(z) - v * real(om2)) / real(om1));
  abs((u - round(u)) * om1 + (v - round(v)) * om2);
};

eval_F(tau) = {
  my(q = exp(2*Pi*I*tau), s = 0, qk = q, n);
  for(n = 1, M,
    if(an[n] != 0, s += (an[n] / n) * qk);
    qk *= q;
    if(abs(qk) < 1e-62, break);
  );
  s;
};

reduced_forms(D) = {
  my(L = List(), bnd = sqrtint(abs(D) \ 3), a, b, c, num);
  for(a = 1, bnd,
    for(b = -a + 1, a,
      if((b - D) % 2 != 0, next);
      num = b^2 - D;
      if(num % (4*a) != 0, next);
      c = num \ (4*a);
      if(a > c, next);
      if(a == c && b < 0, next);
      if(gcd(gcd(a, b), c) != 1, next);
      listput(L, [a, b, c]);
    );
  );
  Vec(L);
};

heegner_tau_wn(qform, D, beta) = {
  my(a = qform[1], b = qform[2], c = qform[3], t, k, bp, cp, A, B, C);
  if(gcd(a, N) > 1,
    if(gcd(c, N) == 1,
      t = a; a = c; c = t; b = -b;
    ,
      a = a + b + c; b = b + 2*c;
    );
  );
  k = lift(Mod((-beta - b) \ 2, N) / Mod(a, N));
  if(k > N \ 2, k -= N);
  bp = b + 2*a*k;
  cp = (bp^2 - D) \ (4*a);
  A = cp;
  B = -bp;
  C = a;
  if(A % N != 0, error("N does not divide A"));
  if((B - beta) % (2*N) != 0, error("B != beta mod 2N"));
  [( -B + sqrt(D) ) / (2*A), ( B + sqrt(D) ) / (2*N*C), A \ N, B, C];
};

recognize_poly(roots, label) = {
  my(P = prod(i = 1, #roots, 'x - roots[i]), max_err = 0, Prat = 0, k, ck, rk, ek, fac);
  for(k = 0, #roots,
    ck = polcoef(P, k);
    rk = bestappr(real(ck), 10^20);
    ek = max(abs(real(ck) - rk), abs(imag(ck)));
    if(ek > max_err, max_err = ek);
    Prat += rk * 'x^k;
  );
  printf("  %s (deg %d): max rational coeff err = %.3e\n", label, #roots, max_err);
  if(max_err < 1e-18,
    fac = factor(Prat);
    printf("  %s exact in Q[x]: %s\n", label, Str(Prat));
    printf("  %s factorization: %s\n", label, Str(fac));
  ,
    printf("  (%s did not snap to denom <= 10^20; top 3 coeffs:)\n", label);
    for(k = max(0, #roots - 2), #roots,
      printf("    c_%d = %.15f (imag %.2e)\n", k, real(polcoef(P, k)), imag(polcoef(P, k)));
    );
  );
};

{
  D0 = -7;
  beta0 = 0;
  for(b = 1, 2*N - 1,
    if((b^2 - D0) % (4*N) == 0, beta0 = b; break);
  );
  printf("=== Experiment A2: Kolyvagin Ring-Class Probe on 389a1 (r=2, eps_N=-1) ===\n");
  printf("Base field K = Q(sqrt(%d)), beta0 = %d (check: (beta0^2 - D0)/(4N) = %d)\n\n", D0, beta0, (beta0^2 - D0) \ (4*N));

  my(f0 = reduced_forms(D0)[1], tw0 = heegner_tau_wn(f0, D0, beta0), z0);
  z0 = epsN * eval_F(tw0[2]);
  printf("[Sanity D0=-7] h=%d, A'=%d, C=%d, dist(z_K, Lambda)=%.3e\n\n", #reduced_forms(D0), tw0[3], tw0[5], dist_lat(z0));

  ell_list = [3, 5, 13];
  for(idx = 1, #ell_list,
    ell = ell_list[idx];
    D = ell^2 * D0;
    beta = (ell * beta0) % (2*N);
    if(beta < 0, beta += 2*N);
    if((beta - D) % 2 != 0, beta += N);
    forms = reduced_forms(D);
    printf("--- ell = %d | D_ell = %d | h(D_ell) = %d | a_ell = %d | kronecker(D0,ell) = %d ---\n", ell, D, #forms, ellap(E, ell), kronecker(D0, ell));
    zs = vector(#forms);
    xs = vector(#forms);
    z_sum = 0;
    min_tors_all = 1e9;
    for(i = 1, #forms,
      tw = heegner_tau_wn(forms[i], D, beta);
      z = epsN * eval_F(tw[2]);
      zs[i] = z;
      z_sum += z;
      pt = ellztopoint(E, z);
      xs[i] = pt[1];
      min_d = 1e9;
      best_m = 0;
      for(m = 1, 24,
        d = dist_lat(m * z);
        if(d < min_d, min_d = d; best_m = m);
      );
      if(min_d < min_tors_all, min_tors_all = min_d);
      if(i <= 6,
        printf("  i=%2d form=%-12s C=%2d | dist(z,Lam)=%.3e | min_{m<=24} dist(m*z,Lam)=%.3e (m=%d)\n", i, Str(forms[i]), tw[5], dist_lat(z), min_d, best_m);
      );
    );
    printf("  Trace check: dist(sum_i z_i, Lambda_E) = %.3e\n", dist_lat(z_sum));
    printf("  Non-torsion check (m<=24 across all %d conjugates): min dist = %.3e\n", #forms, min_tors_all);

    /* Deduplicate x-coordinates up to 1e-25 to check P_i / -P_i pairing */
    uniq = List();
    for(i = 1, #xs,
      found = 0;
      for(j = 1, #uniq,
        if(abs(xs[i] - uniq[j]) < 1e-25, found = 1; break);
      );
      if(!found, listput(uniq, xs[i]));
    );
    uniq = Vec(uniq);
    printf("  Distinct x-coordinates: %d out of %d\n", #uniq, #xs);
    recognize_poly(uniq, Str("G_", ell, "(x)"));
    recognize_poly(xs, Str("F_", ell, "(x)"));
    printf("\n");
  );
};
quit;
