# Counting base-field zeros of the third summation polynomial

Let E be a nonsingular short Weierstrass curve with coefficients a,b over F_p, p>3. For an ordered affine x-triple let s1,s2,s3 denote its elementary symmetric functions. The third summation polynomial is (s2−a)²−4s1(s3+b). Expanding in the third coordinate gives Semaev's formula. Its zeros admit lifts P,Q,R over the algebraic closure with P+Q+R=O. [Primary source](../literature/semaev.md)

**Why only two groups occur.** For each base-field x, Frobenius sends a lift P to P or −P. A point can take either sign exactly when 2P=O. If both signs occur among points outside 2-torsion, choose a sign for any 2-torsion point so that the singleton sign class contains a point S outside 2-torsion. Applying Frobenius to the sum and adding or subtracting the original equation yields 2S=O, a contradiction. Thus the three lifts can be chosen in one Frobenius eigenspace. The positive eigenspace gives rational points on E. For any nonsquare d, the change (x,y) ↦ (dx,d√d y) maps the negative eigenspace to rational points on the curve with coefficients d²a,d³b. The twist oracle divides its x-coordinates by d before comparison. If the third coordinate has a rational lift with y≠0, it forces the positive eigenspace. Simultaneously negating the lifts permits either prescribed sign of that target.

**Counting fibers.** Write n for the rational group order and t for the number of rational points killed by 2, including O. There are (n−1)(n−2) ordered rational point triples summing to O with all points affine. Choose any nonidentity first point and any second point other than O or its inverse. The third is determined. Two sign choices over the same x-triple differ, up to simultaneous negation, at most in one place. For both sums to vanish the point in that place must equal its own negative. Hence the fibers are exactly the simultaneous-negation orbits. The number of fixed triples is h=(t−1)(t−2), obtained by the same pair count inside rational 2-torsion. The rational x-triple count is ((n−1)(n−2)+h)/2.

**Union and overlap.** A triple lifts on both curves precisely when all three coordinates correspond to rational 2-torsion, contributing h ordered triples. Write n' for the twist order. For each x the numbers of y-lifts on the two models (after rescaling x) add to two, giving n+n'=2(p+1). Applying the orbit count on each group and subtracting the overlap gives the total number of ordered zeros

```text
((n−1)(n−2) + (n'−1)(n'−2))/2 = p(p−1) + (p+1−n)².
```

The argument includes doubling, flexes and affine 2-torsion. Triples with a coordinate at infinity are outside the polynomial census. The singleton-sign argument specifically uses three points.
