# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
import numpy as np
import pytest
from oam.dsa import DsaEngine
from oam.display import DisplayBuffer, colour_lut
from oam.pipeline import Monitor, Derivation
from oam.sources import SyntheticSource
from oam.storage import SQLiteStore


def test_dsa_peak_at_known_frequency_and_amplitude():
    fs = 128
    t = np.arange(0, 20, 1 / fs)
    x = 50 * np.sin(2 * np.pi * 10 * t)                 # 50 uV, 10 Hz
    rows = DsaEngine(fs).push(x)
    assert len(rows) == 17                               # first row after 4 s, then one per second
    f = DsaEngine(fs).freqs
    row = rows[-1][1]
    assert abs(f[np.argmax(row)] - 10) <= 0.25
    # power of a sinusoid of amplitude A is A^2/2 = 1250 uV^2; the integral of the PSD around the peak should match
    psd = 10 ** (row / 10)
    assert np.sum(psd) * (f[1] - f[0]) == pytest.approx(1250, rel=0.1)


def test_dsa_chunk_size_invariance_and_range():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 20, 128 * 30)
    a = DsaEngine(128).push(x)
    e = DsaEngine(128)
    b = []
    for i in range(0, x.size, 37):
        b += e.push(x[i:i + 37])
    assert len(a) == len(b)
    assert all(abs(p[0] - q[0]) < 1e-9 and np.allclose(p[1], q[1]) for p, q in zip(a, b))
    f = e.freqs
    assert f[0] == 0.5 and f[-1] == 50.0


def test_flat_signal_is_finite():
    rows = DsaEngine(128).push(np.zeros(128 * 6))
    assert np.all(np.isfinite(rows[0][1]))


def test_colour_scale_blue_to_red():
    lut = colour_lut()
    assert lut[0, 2] > lut[0, 0]          # starts blue
    assert lut[-1, 0] > lut[-1, 2]        # ends red
    assert lut[int(0.66 * 255), 0] > 200 and lut[int(0.66 * 255), 1] > 200   # yellow near 2/3


def test_display_buffer_and_events(tmp_path):
    src = SyntheticSource([("awake", 150)])
    buf = DisplayBuffer(["L", "R"])
    store = SQLiteStore(tmp_path / "oam.db")
    mon = Monitor(src, [Derivation("L", 0), Derivation("R", 1)], store, None, None,
                  on_result=buf.on_result, on_samples=buf.on_samples, on_metrics=buf.on_metrics)
    mon.request_event("IND", "from another thread")      # queued before the run starts
    mon.run(150)
    s = buf.snapshot()
    assert s["raw"]["L"].size == 10 * 128
    assert s["dsa"]["L"].shape == (s["freqs"].size, 1200)
    assert np.isfinite(s["dsa"]["L"][:, -1]).all() and np.isnan(s["dsa"]["L"][:, 0]).all()
    assert s["trend"]["L"].shape[1] == 4 and s["trend"]["L"].shape[0] > 200
    assert s["latest"]["R"].epoch > 200
    kt = s["kugler_trend"]["L"]                               # primary output: Kugler-type stage
    assert kt.shape[1] == 3 and kt.shape[0] > 200 and kt[:, 2].mean() > 0.8
    import sqlite3
    ev = sqlite3.connect(tmp_path / "oam.db").execute("select code, text from events").fetchall()
    assert ev == [("IND", "from another thread")]


def test_snapshot_renders(tmp_path):
    from oam.snapshot import main
    main(["--out", str(tmp_path / "s.png")])
    assert (tmp_path / "s.png").stat().st_size > 20000


def test_dashboard_smoke():
    pytest.importorskip("pyqtgraph")
    pytest.importorskip("PyQt6")
    import os, subprocess, sys
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    r = subprocess.run([sys.executable, "-m", "oam.dashboard", "--board", "synthetic", "--realtime",
                        "--auto-quit", "4", "--out", "/tmp/oam_smoke"], env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr


def test_200hz_source_and_no_gapfill_flag():
    """A 200 Hz board (Ganglion rate) resamples to 128 Hz, and a source without a usable packet
    counter switches gap filling off rather than guessing."""
    import numpy as np
    from oam.pipeline import Monitor, Derivation
    from oam.sources import SyntheticSource
    src = SyntheticSource([("awake", 200)], fs=200, n_ch=4)
    src.supports_gapfill = False
    mon = Monitor(src, [Derivation("L", 0), Derivation("R", 1)])
    assert mon._gapfill is False
    mon.run(None, __import__("threading").Event())
    assert mon.stats["epochs"] > 100
