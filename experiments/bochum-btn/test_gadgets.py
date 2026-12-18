"""Tests for Lemma 2, Theorem 3, and Lemma 8 BTN gadgets."""

import pytest

from btn import BTN, bits_to_int, contract, find_witness, int_to_bits
from gadgets import (
    add_gated_eq,
    add_int_add,
    add_int_mul,
    add_lt_const,
    add_mod_add,
    add_mod_mul,
    mul_params,
)


def _fix_word(edges, val: int) -> dict[int, int]:
    return {e: b for e, b in zip(edges, int_to_bits(val, len(edges)))}


def test_int_add_parsimonious():
    btn = BTN()
    a = btn.alloc_word("a", 3)
    b = btn.alloc_word("b", 3)
    z = btn.alloc_word("z", 4)
    add_int_add(btn, a, b, z)
    assert btn.stats()["edges"] == 4 * 3
    assert btn.stats()["max_degree"] <= 5

    for av in range(8):
        for bv in range(8):
            for zv in range(16):
                fixed = {**_fix_word(a, av), **_fix_word(b, bv), **_fix_word(z, zv)}
                cnt = contract(btn, fixed)
                assert cnt == (1 if av + bv == zv else 0)


def test_lt_const_parsimonious():
    btn = BTN()
    a = btn.alloc_word("a", 4)
    add_lt_const(btn, a, 11)
    assert contract(btn) == 11
    for av in range(16):
        assert contract(btn, _fix_word(a, av)) == (1 if av < 11 else 0)


def test_gated_eq_parsimonious():
    btn = BTN()
    sigma = btn.alloc_word("sigma", 1)[0]
    a = btn.alloc_word("a", 3)
    b = btn.alloc_word("b", 3)
    add_gated_eq(btn, sigma, a, b)
    assert btn.max_degree <= 3
    # When sigma=0, all 8*8=64 pairs (a,b) satisfy with 1 extension each.
    # When sigma=1, only 8 diagonal pairs satisfy with 1 extension each.
    assert contract(btn) == 64 + 8


@pytest.mark.parametrize("d", [2, 3, 4])
def test_theorem3_int_mul_bounds_and_parsimony(d: int):
    btn = BTN()
    a = btn.alloc_word("a", d)
    b = btn.alloc_word("b", d)
    z = btn.alloc_word("z", 2 * d)
    params = add_int_mul(btn, a, b, z)

    stats = btn.stats()
    # Lemma 7 bounds: < 1100(d+1) edges and degree < 136(d+1)^{3/4}
    assert stats["edges"] < 1100 * (d + 1)
    assert stats["max_degree"] < 136 * ((d + 1) ** 0.75)

    # Check parsimony on a sample of valid and invalid triples
    limit = 1 << d
    for av in range(limit):
        for bv in range(limit):
            fixed_ab = {**_fix_word(a, av), **_fix_word(b, bv)}
            w = find_witness(btn, fixed_ab)
            assert w is not None
            zv = bits_to_int([w[e] for e in z])
            assert zv == av * bv
            # Parsimony: exact 1 extension for (a, b, a*b)
            fixed_all = {**fixed_ab, **_fix_word(z, av * bv)}
            assert contract(btn, fixed_all) == 1
            # Invalid output has 0 extensions
            bad_z = (av * bv) ^ 1
            assert contract(btn, {**fixed_ab, **_fix_word(z, bad_z)}) == 0


def test_lemma8_mod_add_and_mul():
    q = 11
    d = 4  # 11 < 16 = 2^4
    # Mod add
    btn_add = BTN()
    x = btn_add.alloc_word("x", d)
    y = btn_add.alloc_word("y", d)
    z = btn_add.alloc_word("z", d)
    add_mod_add(btn_add, x, y, z, q)
    for xv in range(q):
        for yv in range(q):
            for zv in range(q):
                fixed = {**_fix_word(x, xv), **_fix_word(y, yv), **_fix_word(z, zv)}
                assert contract(btn_add, fixed) == (1 if (xv + yv) % q == zv else 0)

    # Mod mul (sample pairs)
    btn_mul = BTN()
    mx = btn_mul.alloc_word("x", d)
    my = btn_mul.alloc_word("y", d)
    mz = btn_mul.alloc_word("z", d)
    add_mod_mul(btn_mul, mx, my, mz, q)
    for xv, yv in [(0, 0), (3, 7), (10, 10), (5, 9)]:
        zv = (xv * yv) % q
        fixed = {**_fix_word(mx, xv), **_fix_word(my, yv), **_fix_word(mz, zv)}
        assert contract(btn_mul, fixed) == 1
        assert contract(btn_mul, {**_fix_word(mx, xv), **_fix_word(my, yv), **_fix_word(mz, (zv + 1) % q)}) == 0
