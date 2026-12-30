"""Merge strictly overlapping, half-open integer intervals."""

from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

_MAX_BYTES = 16 * 1024 * 1024


class InvalidInput(RuntimeError):
    """An input record failed validation in the worker."""


def _engine() -> Path:
    path = os.getenv("RATTLE_INTERVALS_BIN")

    if path:
        return Path(path).resolve()
    name = "_rattle_intervals_data"
    binary = Path(__file__).with_name(name) / "worker"
    if not binary.is_file():
        from importlib.metadata import distribution

        binary = Path(distribution("rattle-intervals").locate_file(name)) / "worker"
    return binary


def _send(request: bytearray) -> bytes:
    if not request:
        return b""
    binary = _engine()
    if not binary.is_file():
        raise FileNotFoundError("Install the wheel or set RATTLE_INTERVALS_BIN")
    run = subprocess.run(
        [str(binary)], check=False, input=request, capture_output=True, timeout=120
    )
    if run.returncode == 2:
        raise InvalidInput("Rattle worker failed with exit code 2")
    if run.returncode:
        raise RuntimeError(f"Rattle worker failed with exit code {run.returncode}")
    return run.stdout


_HEADER = struct.Struct("<III")
_PAIR = struct.Struct("<ii")


def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping ranges without joining adjacent ranges.

    Input and output consist of (start, end) pairs with signed 32-bit integer
    endpoints. The input order is arbitrary and the output is sorted.
    """
    if not isinstance(intervals, (list, tuple)):
        raise TypeError("Expected a list or tuple of intervals")
    n = len(intervals)
    if not n:
        return []
    size = _HEADER.size + n * _PAIR.size
    if n > 1_000_000 or size > _MAX_BYTES:
        raise ValueError("At most one million intervals")
    request = bytearray(size)
    _HEADER.pack_into(request, 0, 24, 2 * n, 0)
    offset = _HEADER.size
    for pair in intervals:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise TypeError("Expected endpoint pairs")
        x, y = pair
        if type(x) is not int or type(y) is not int:
            raise TypeError("Endpoints must be integers")
        if not -2147483648 <= x < y <= 2147483647:
            raise ValueError("Require signed 32-bit endpoints with start < end")
        _PAIR.pack_into(request, offset, x, y)
        offset += _PAIR.size
    try:
        raw = _send(request)
    except InvalidInput as exc:
        raise ValueError("Invalid interval batch") from exc
    if not raw or len(raw) % _PAIR.size or len(raw) > n * _PAIR.size:
        raise RuntimeError("Unexpected merged interval count")
    return list(_PAIR.iter_unpack(raw))


__all__ = ["merge_intervals"]
