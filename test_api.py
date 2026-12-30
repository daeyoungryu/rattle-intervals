import random

import pytest
from rattle_intervals import merge_intervals


def test_empty_and_single():
    assert merge_intervals([]) == []
    assert merge_intervals([(2, 8)]) == [(2, 8)]


def test_touching_intervals_are_separate():
    assert merge_intervals([(1, 3), (-1, 1), (3, 4)]) == [(-1, 1), (1, 3), (3, 4)]


def test_bridge_and_nested_intervals():
    rows = [(2, 5), (3, 5), (2, 5), (1, 3), (5, 6), (4, 9), (9, 16)]
    snapshot = rows.copy()
    assert merge_intervals(rows) == [(1, 9), (9, 16)]
    assert rows == snapshot


def test_signed_order():
    lo, hi = (-(2**31), 2**31 - 1)
    assert merge_intervals([(10, hi), (lo, -1), (-2, 10)]) == [(lo, 10), (10, hi)]
    assert merge_intervals([(lo, hi), (1, 2)]) == [(lo, hi)]


def test_against_intervaltree():
    tree_cls = pytest.importorskip("intervaltree").IntervalTree
    rng = random.Random(4125)
    for _ in range(40):
        rows = []
        for _ in range(rng.randrange(1, 80)):
            x = rng.randrange(-150, 150)
            rows.append((x, x + rng.randrange(1, 12)))
        tree = tree_cls.from_tuples(rows)
        tree.merge_overlaps(strict=True)
        expected = sorted(((item.begin, item.end) for item in tree))
        assert merge_intervals(rows) == expected
        assert merge_intervals(expected) == expected


@pytest.mark.parametrize("row", [(1, 1), (2, 0), (-(2**31) - 1, -1), (0, 2**31)])
def test_out_of_bounds(row):
    with pytest.raises(ValueError):
        merge_intervals([row])


@pytest.mark.parametrize("row", [(0,), (0, 1, 2), None, (False, 2), (0.0, 2), ("1", 3)])
def test_invalid_pair(row):
    with pytest.raises(TypeError):
        merge_intervals([row])


def test_count_limit():
    with pytest.raises(ValueError):
        merge_intervals([(0, 1)] * 1000001)


def test_reject_foreign_operation():
    import struct

    import pytest
    import rattle_intervals as local

    with pytest.raises(local.InvalidInput):
        local._send(bytearray(struct.pack("<III", 9999, 0, 0)))
