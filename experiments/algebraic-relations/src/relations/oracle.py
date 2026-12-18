def relation_triples(curve, points, x_scale=1):
    """All ordered rational zero-sum x-triples from the affine group law."""
    result = set()
    for left in points:
        for right in points:
            total = curve.add(left, right)
            if total is not None:
                # The third point is -total, which has the same x as total.
                result.add(tuple(point[0] * x_scale % curve.p
                                 for point in (left, right, total)))
    return result
