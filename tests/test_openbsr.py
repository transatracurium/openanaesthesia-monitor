# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""OpenBSR port: behaviour on known signals, MATLAB prctile, chunk invariance."""
import numpy as np
import pytest

from oam import openbsr as ob

FS = 128


def test_matlab_prctile():
    assert ob.matlab_prctile(np.arange(1, 11), 95) == 10           # MATLAB: prctile(1:10,95) = 10
    assert ob.matlab_prctile([19, 19, 23], 95) == 23
    assert ob.matlab_prctile([1, 2, 3, 4], 50) == 2.5
    assert ob.matlab_prctile([5.0], 95) == 5.0


def test_flat_is_suppressed_active_is_not():
    rng = np.random.default_rng(0)
    active = rng.normal(0, 20, FS * 90)
    flat = rng.normal(0, 0.5, FS * 90)
    ra = ob.OpenBSR().push(active)
    rf = ob.OpenBSR().push(flat)
    assert ra[-1].bsr == 0 and not any(r.suppressed for r in ra)
    assert rf[-1].bsr == 100 and all(r.suppressed for r in rf)


def test_timing_matches_openibis():
    r = ob.OpenBSR().push(np.random.default_rng(1).normal(0, 20, FS * 10))
    assert r[0].epoch == 1 and r[0].t_data_end_s == (64 + 544) / 128
    assert r[1].t_data_end_s - r[0].t_data_end_s == 0.5


def test_bsr_window_is_63_s():
    rng = np.random.default_rng(2)
    x = np.concatenate([rng.normal(0, 20, FS * 120), rng.normal(0, 0.5, FS * 30), rng.normal(0, 20, FS * 120)])
    r = ob.OpenBSR().push(x)
    peak = max(a.bsr for a in r)
    assert 40 < peak < 50                                         # about 30 of 63 s suppressed
    assert r[-1].bsr == 0                                         # cleared once the 63 s window has passed


def test_chunk_size_invariance():
    rng = np.random.default_rng(3)
    x = np.concatenate([rng.normal(0, 20, FS * 60), rng.normal(0, 1, FS * 20), rng.normal(0, 20, FS * 40)])
    whole = [(a.bsr, a.suppressed) for a in ob.OpenBSR().push(x)]
    e, parts, i = ob.OpenBSR(), [], 0
    while i < x.size:
        n = int(rng.integers(1, 500))
        parts += [(a.bsr, a.suppressed) for a in e.push(x[i:i + n])]
        i += n
    assert parts == whole
