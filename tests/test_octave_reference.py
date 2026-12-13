# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""The streaming engine against Connor's original MATLAB code, run in GNU Octave.

Skipped unless `octave` (with the signal package) is installed. See
reference/connor2022/ and docs/engine/ENGINE_STATUS.md.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent


def _octave_ok():
    if not shutil.which("octave"):
        return False
    r = subprocess.run(["octave", "--no-gui", "-q", "--eval", "pkg load signal"], capture_output=True)
    return r.returncode == 0


pytestmark = pytest.mark.skipif(not _octave_ok(), reason="GNU Octave with signal package not installed")


def test_engine_equals_original_openibis_m():
    sys.path.insert(0, str(ROOT / "analysis"))
    import octave_crosscheck as oc
    from oam import openibis as oi, synthetic as syn
    eeg = syn.schedule([("awake", 150), ("sedated", 150), ("ga", 250)], seed=7)
    yo = oc.run_octave([eeg])[0]
    rows = oi.OpenIBIS().push(eeg)
    m = {round(r.t_data_end_s, 3): (r.depth if r.valid else np.nan) for r in rows}
    to = (np.arange(1, yo.size + 1) + 8.5) * 0.5
    yp = np.array([m.get(round(t, 3), np.nan) for t in to])
    ok = np.isfinite(yp) & np.isfinite(yo)
    assert ok.sum() > 600
    assert np.max(np.abs(yp[ok] - yo[ok])) < 1e-9


def test_openbsr_equals_original_openBSR_m():
    sys.path.insert(0, str(ROOT / "analysis"))
    import openbsr_crosscheck as xc
    from oam import openbsr as ob
    rng = np.random.default_rng(1)
    parts = [rng.normal(0, 20, 128 * 120)]
    for _ in range(20):
        parts += [rng.normal(0, 30, 384), rng.normal(0, 1.5, 512)]
    parts.append(rng.normal(0, 20, 128 * 60))
    x = np.concatenate(parts)
    o = xc.octave_openbsr([x])[0]
    py = ob.OpenBSR().push(x)[:o.shape[0]]
    assert len(py) == o.shape[0] > 500
    assert np.max(np.abs(np.array([a.bsr for a in py]) - o[:, 0])) < 1e-9
    assert all(a.suppressed == bool(m) for a, m in zip(py, o[:, 1]))
    assert o[:, 0].max() > 5                                   # the test actually exercises suppression
