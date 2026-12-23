\p 19

{
/* Probe direct L-function evaluation ceiling on non-CM curves (N ~ 1e7 .. 1e12) */
/* Non-CM guaranteed by denominator(E.j) > 1 on family [0, 1, 1, -1, b] */
bands = [10^7, 10^8, 10^9, 10^10, 10^11, 10^12];

printf("Precision: 19 digits (non-CM curves, denominator(j) > 1)\n");
printf("%-10s | %15s | %12s | %10s | %12s | %s\n", "Target", "Conductor N", "sqrt(N)", "Time (ms)", "L(E,1)", "b");
printf("%s\n", concat(vector(82, i, "-")));

for(i=1, #bands,
  lo = bands[i];
  b0 = max(1, floor(sqrt(lo / 432)));
  found = 0;
  for(k=0, 500,
    b = b0 + k;
    E = ellinit([0, 1, 1, -1, b]);
    if(#E == 0, next());
    if(denominator(E.j) == 1, next());
    N = ellglobalred(E)[1];
    if(N >= lo && N <= 2*lo,
      found = 1;
      break();
    );
  );
  if(!found,
    printf("1e%-8d | %15s | %12s | %10s | %12s | -\n", i+6, "(not found)", "-", "-", "-");
    next();
  );
  t0 = getwalltime();
  L = lfuncreate(E);
  val = lfun(L, 1);
  dt = getwalltime() - t0;
  printf("1e%-8d | %15d | %12.1f | %10d | %12.6f | %d\n", i+6, N, sqrt(N), dt, val, b);
  if(dt > 45000,
    printf("[stopping: band exceeded 45s wall-clock ceiling]\n");
    break();
  );
);
}
quit;
