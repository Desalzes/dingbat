def s3(p, a, b, x, y, z):
    """Third summation polynomial on y² = x³ + ax + b in symmetric form."""
    xy = x * y
    pair_sum = x + y
    s1 = pair_sum + z
    s2 = xy + pair_sum * z
    s3_product = xy * z
    return ((s2 - a)**2 - 4 * (s1 * (s3_product + b))) % p


def _s3_quadratic_coeffs(p, a, b, x, y):
    """Coefficients (A, B, C) of S3(x, y, Z) = A*Z^2 + B*Z + C mod p."""
    a_coef = (x - y) ** 2 % p
    b_coef = (-2 * (x + y) * (x * y + a) - 4 * b) % p
    c_coef = ((x * y - a) ** 2 - 4 * b * (x + y)) % p
    return a_coef, b_coef, c_coef


def s4(p, a, b, x1, x2, x3, x4):
    """Fourth summation polynomial via Res_Z(S3(x1, x2, Z), S3(x3, x4, Z)) mod p."""
    a1, b1, c1 = _s3_quadratic_coeffs(p, a, b, x1, x2)
    a2, b2, c2 = _s3_quadratic_coeffs(p, a, b, x3, x4)
    return ((a1 * c2 - a2 * c1) ** 2 - (a1 * b2 - a2 * b1) * (b1 * c2 - b2 * c1)) % p
