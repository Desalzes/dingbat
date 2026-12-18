import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from precomp import PrecompTable, Q


def test_exhaustive_small_plain_and_neg():
    gen = 7
    N = 1024
    T = 64
    dp_bits = 2
    mean_jump = 8
    max_ops = 50000

    for use_neg in (False, True):
        tbl = PrecompTable(gen=gen, N=N, target_T=T, dp_bits=dp_bits,
                           mean_jump=mean_jump, jmp_cnt=32, use_neg=use_neg, seed=42)
        assert tbl.count == T
        for k in (0, 1, 2, N // 2 - 1, N // 2, N // 2 + 1, N - 2, N - 1):
            target = (k * gen) % Q
            ok, rec_k, ops = tbl.solve(target, max_ops=max_ops, seed=100 + k)
            assert ok, f"Failed for k={k}, use_neg={use_neg}"
            assert rec_k == k
            assert (rec_k * gen) % Q == target
            assert ops > 0


def test_random_medium_2p20():
    gen = 13
    N = 1 << 20
    T = 256
    dp_bits = 5
    mean_jump = 256
    max_ops = 1 << 20
    rng = random.Random(12345)
    secrets = [rng.randrange(N) for _ in range(50)]

    for use_neg in (False, True):
        tbl = PrecompTable(gen=gen, N=N, target_T=T, dp_bits=dp_bits,
                           mean_jump=mean_jump, jmp_cnt=64, use_neg=use_neg, seed=99)
        assert tbl.count == T
        for idx, k in enumerate(secrets):
            target = (k * gen) % Q
            ok, rec_k, ops = tbl.solve(target, max_ops=max_ops, seed=1000 + idx)
            assert ok, f"Failed at idx={idx}, k={k}, use_neg={use_neg}"
            assert rec_k == k
            assert (rec_k * gen) % Q == target
