"""Run from the track root with python3 -m benchmarks.s3_census."""
import argparse
import csv
import itertools
import json
import platform
import sys
import time
import tracemalloc
from pathlib import Path

from src.algebra.semaev import s3
from src.curve.tiny import Curve
from src.relations.oracle import relation_triples


def census(curve, expected_order, record=None):
    p = curve.p
    points = curve.affine_points()
    d, twist = curve.twist()
    twist_points = twist.affine_points()
    n, nt = len(points) + 1, len(twist_points) + 1
    if n != expected_order or n + nt != 2 * (p + 1):
        raise ValueError(f"order mismatch on {curve}: {n}, {nt}")
    rational = relation_triples(curve, points)
    twisted = relation_triples(twist, twist_points, pow(d, -1, p))
    overlap = len(rational & twisted)
    target_xs = {x for x, y in points if y != 0}
    conditioned_zeros = conditioned_failures = 0
    zeros = mismatches = 0
    first_mismatch = None
    for xyz in itertools.product(range(p), repeat=3):
        zero = s3(p, curve.a, curve.b, *xyz) == 0
        on_curve, on_twist = xyz in rational, xyz in twisted
        if zero != (on_curve or on_twist):
            mismatches += 1
            if first_mismatch is None:
                first_mismatch = xyz
        if zero and xyz[2] in target_xs:
            conditioned_zeros += 1
            conditioned_failures += not on_curve
        zeros += zero
        if record and (zero or on_curve or on_twist):
            record((p, curve.a, curve.b, *xyz, int(zero), int(on_curve), int(on_twist)))
    t = 1 + sum(y == 0 for _, y in points)
    all_torsion = (t - 1) * (t - 2)
    expected_rational = ((n - 1) * (n - 2) + all_torsion) // 2
    expected_zeros = p * (p - 1) + (p + 1 - n)**2
    if (mismatches or conditioned_failures or zeros != expected_zeros or overlap != all_torsion
            or len(rational) != expected_rational):
        raise ValueError(f"census failed for {curve}: {mismatches=} {first_mismatch=} "
                         f"{conditioned_failures=} {zeros=} {expected_zeros=} {overlap=} {all_torsion=} "
                         f"{len(rational)=} {expected_rational=}")
    return dict(p=p, a=curve.a, b=curve.b, order=n, twist_d=d, twist_order=nt,
                two_torsion_order=t, ordered_triples=p**3, zeros=zeros,
                rational=len(rational), twist_only=len(twisted) - overlap,
                both=overlap, mismatches=mismatches,
                rational_target_y_nonzero_zeros=conditioned_zeros,
                rational_target_y_nonzero_failures=conditioned_failures,
                oracle_affine_pair_calls=(n - 1)**2 + (nt - 1)**2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/s3.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    fixtures = json.loads(args.config.read_text())
    writer = csv.writer(args.rows, lineterminator="\n") if args.rows else None
    if writer:
        writer.writerow("p a b x1 x2 x3 s3_zero curve twist".split())
    for f in fixtures:
        if args.profile:
            tracemalloc.start()
            start = time.perf_counter()
        result = census(Curve(f["p"], f["a"], f["b"]), f["order"],
                        writer.writerow if writer else None)
        if args.profile:
            seconds = time.perf_counter() - start
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            result.update(seconds=seconds, peak_python_bytes=peak,
                          python=sys.version.split()[0], machine=platform.machine())
        print(json.dumps(result))


if __name__ == "__main__":
    main()
