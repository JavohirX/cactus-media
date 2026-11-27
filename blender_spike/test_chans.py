"""Unit tests for chans.py (no bpy import).

Checks channel parsing on frame 310, verifies known values, line count match,
and tests pure math helpers (mix3, mix, lin, clamp01, sstep).
"""

import math
import os
import sys

from chans import clamp01, inc_path, lin, mix, mix3, parse_inc, sstep


def test_frame_310():
    path = inc_path(310)
    assert os.path.isfile(path), f"File not found: {path}"

    with open(path, 'r', encoding='utf-8') as f:
        file_lines = [l for l in f if l.strip()]

    chans = parse_inc(path)

    # 1. Total channel count equals number of non-empty lines in the file
    assert len(chans) == len(file_lines), (
        f"Channel count mismatch: got {len(chans)}, expected {len(file_lines)}"
    )
    assert len(chans) == 80, f"Expected 80 channels in f0310.inc, got {len(chans)}"

    # 2. Check 8 known values read directly from not_yet/anim/f0310.inc
    assert math.isclose(chans['frame'], 310.0), f"frame: {chans['frame']}"
    assert math.isclose(chans['time'], 12.875), f"time: {chans['time']}"
    assert math.isclose(chans['bx'], 0.499471, rel_tol=1e-5), f"bx: {chans['bx']}"
    assert math.isclose(chans['bz'], 1.196384, rel_tol=1e-5), f"bz: {chans['bz']}"
    assert math.isclose(chans['yaw'], -35.0, rel_tol=1e-5), f"yaw: {chans['yaw']}"
    assert math.isclose(chans['fov'], 44.0, rel_tol=1e-5), f"fov: {chans['fov']}"
    assert math.isclose(chans['mound'], 1.0, rel_tol=1e-5), f"mound: {chans['mound']}"
    assert math.isclose(chans['blush'], 0.35, rel_tol=1e-5), f"blush: {chans['blush']}"
    assert math.isclose(chans['sq'], -0.032285, rel_tol=1e-5), f"sq: {chans['sq']}"
    assert math.isclose(chans['camx'], 4.831055, rel_tol=1e-5), f"camx: {chans['camx']}"
    assert math.isclose(chans['lookx'], 0.884180, rel_tol=1e-5), f"lookx: {chans['lookx']}"


def test_mix3():
    # Scalar tests
    assert math.isclose(mix3(0.0, 5.0, 10.0, 0.0), 0.0)
    assert math.isclose(mix3(0.0, 5.0, 10.0, 0.25), 2.5)
    assert math.isclose(mix3(0.0, 5.0, 10.0, 0.5), 5.0)
    assert math.isclose(mix3(0.0, 5.0, 10.0, 0.75), 7.5)
    assert math.isclose(mix3(0.0, 5.0, 10.0, 1.0), 10.0)

    # Clamping behavior for t < 0 and t > 1
    assert math.isclose(mix3(0.0, 5.0, 10.0, -0.5), 0.0)
    assert math.isclose(mix3(0.0, 5.0, 10.0, 1.5), 10.0)

    # Vector / tuple tests (colors)
    a = (1.0, 0.0, 0.5)
    mid = (0.5, 0.5, 0.5)
    b = (0.0, 1.0, 0.0)

    res_0 = mix3(a, mid, b, 0.0)
    assert math.isclose(res_0[0], 1.0) and math.isclose(res_0[1], 0.0) and math.isclose(res_0[2], 0.5)

    res_half = mix3(a, mid, b, 0.5)
    assert math.isclose(res_half[0], 0.5) and math.isclose(res_half[1], 0.5) and math.isclose(res_half[2], 0.5)

    res_1 = mix3(a, mid, b, 1.0)
    assert math.isclose(res_1[0], 0.0) and math.isclose(res_1[1], 1.0) and math.isclose(res_1[2], 0.0)


def test_helpers():
    assert clamp01(-0.2) == 0.0
    assert clamp01(1.4) == 1.0
    assert clamp01(0.7) == 0.7

    assert math.isclose(sstep(0.0, 1.0, 0.0), 0.0)
    assert math.isclose(sstep(0.0, 1.0, 0.5), 0.5)
    assert math.isclose(sstep(0.0, 1.0, 1.0), 1.0)

    # lin() gamma 2.2 test
    assert math.isclose(lin(0.0), 0.0)
    assert math.isclose(lin(1.0), 1.0)
    val = lin(0.5)
    assert math.isclose(val, pow(0.5, 2.2), rel_tol=1e-5)
    v_rgb = lin((0.5, 1.0, 0.0))
    assert math.isclose(v_rgb[0], pow(0.5, 2.2), rel_tol=1e-5)
    assert math.isclose(v_rgb[1], 1.0)
    assert math.isclose(v_rgb[2], 0.0)


if __name__ == '__main__':
    test_frame_310()
    test_mix3()
    test_helpers()
    print("ALL TESTS PASSED")
