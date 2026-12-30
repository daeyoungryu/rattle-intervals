"""One-shot interval union, including tree construction and result extraction."""

from random import Random

from intervaltree import IntervalTree


def inputs(small: bool):
    """Eight or 20,000 unsorted ranges, with repeated and adjacent endpoints."""
    rng = Random(1333)
    n = 8 if small else 20_000
    return [
        (x, x + rng.randint(1, 15))
        for x in (rng.randrange(-2 * n, 2 * n) for _ in range(n))
    ]


def reference(data):
    tree = IntervalTree.from_tuples(data)
    tree.merge_overlaps(strict=True)
    return sorted((row.begin, row.end) for row in tree)


def baseline(data):
    merged = []
    for x, y in sorted(data):
        if merged and x < merged[-1][1]:
            if y > merged[-1][1]:
                merged[-1] = (merged[-1][0], y)
        else:
            merged.append((x, y))
    return merged


if __name__ == "__main__":
    from statistics import median
    from time import perf_counter_ns

    import pytest
    from rattle_intervals import merge_intervals

    for small in (True, False):
        data = inputs(small)
        expected = reference(data)
        funcs = [reference, merge_intervals] + [
            globals()[key] for key in ["other", "baseline"] if key in globals()
        ]
        times = {f.__name__: [] for f in funcs}
        for i in range(13):
            for f in funcs if i % 2 else reversed(funcs):
                t = perf_counter_ns()
                answer = f(data)
                ms = (perf_counter_ns() - t) / 1e6
                if answer != expected:
                    assert answer == pytest.approx(expected, abs=1e-12, rel=1e-12)
                if i:
                    times[f.__name__].append(ms)
        print(
            "small" if small else "large",
            "median ms",
            {key: median(vals) for key, vals in times.items()},
        )
