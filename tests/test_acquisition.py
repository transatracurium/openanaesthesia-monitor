# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
import json, sqlite3
import numpy as np
import pytest
from scipy import signal
from oam.resample import StreamResampler
from oam.gaps import fill_gaps, detect_step
from oam.sources import SyntheticSource, Chunk
from oam.pipeline import Monitor, Derivation
from oam.storage import SQLiteStore, NpyChunkRecorder, make_recorder


def _rs(fs_in, f, secs=20):
    t = np.arange(int(secs * fs_in)) / fs_in
    r = StreamResampler(fs_in, 128)
    y = r.push(np.sin(2 * np.pi * f * t))
    return y, np.arange(len(y)) / 128


@pytest.mark.parametrize("fs_in", [250, 500, 125])
@pytest.mark.parametrize("f", [2.0, 10.0, 30.0, 45.0])
def test_resampler_passband_gain_and_timing(fs_in, f):
    y, t = _rs(fs_in, f)
    sel = (t > 3) & (t < len(t) / 128 - 3)
    err = y[sel] - np.sin(2 * np.pi * f * t[sel])
    assert np.max(np.abs(err)) < 0.01             # < 1 % amplitude/phase error: aligned, flat to 45 Hz


def test_resampler_rejects_alias_band():
    y, t = _rs(250, 100.0)                         # 100 Hz would alias to 28 Hz at 128 Hz
    assert np.max(np.abs(y[(t > 3) & (t < 17)])) < 10 ** (-60 / 20)


def test_resampler_chunk_invariance():
    x = np.random.default_rng(0).normal(size=250 * 30)
    a = StreamResampler(250).push(x)
    r, out, i = StreamResampler(250), [], 0
    rng = np.random.default_rng(1)
    while i < len(x):
        k = int(rng.integers(1, 400)); out.append(r.push(x[i:i + k])); i += k
    b = np.concatenate(out)
    n = min(len(a), len(b))
    assert n > 3000 and np.allclose(a[:n], b[:n], atol=1e-12)


def test_gap_fill_preserves_timing():
    n = 40
    pkt = np.arange(n) % 256
    data = np.vstack((np.arange(n, dtype=float), np.arange(n, dtype=float) * 2))
    keep = np.ones(n, bool); keep[[10, 11, 12]] = False
    out, lost, last = fill_gaps(data[:, keep], pkt[keep], None)
    assert lost == 3 and out.shape[1] == n and last == 39
    np.testing.assert_allclose(out, data)          # linear data -> perfect interpolation


def test_gap_fill_across_counter_wrap_and_chunks():
    pkt = np.arange(250, 270) % 256
    data = np.arange(20, dtype=float)[None, :]
    k1, _, last = fill_gaps(data[:, :10], pkt[:10], None)[0], 0, 0
    out2, lost2, _ = fill_gaps(data[:, 12:], pkt[12:], int(pkt[9]))      # 2 lost spanning chunk boundary
    assert lost2 == 2 and out2.shape[1] == 10


def test_detect_step():
    assert detect_step(np.arange(100) % 256) == 1
    assert detect_step((np.arange(100) * 2) % 256) == 2


def test_pipeline_end_to_end_with_packet_loss(tmp_path):
    src = SyntheticSource([("awake", 100), ("sedated", 100), ("ga", 100)], fs=250, n_ch=2,
                          drop_at=[250 * 150], drop_n=5)
    store = SQLiteStore(tmp_path / "oam.db")
    rec = NpyChunkRecorder(tmp_path / "raw", ["a", "b"], 250, chunk_s=30)
    mon = Monitor(src, [Derivation("L", 0), Derivation("R", 1, 0)], store, rec, ["a", "b"])
    stats = mon.run()
    assert stats["lost"] == 5
    assert mon.t_samples == 300 * 250             # timing preserved despite dropped samples
    db = sqlite3.connect(tmp_path / "oam.db")
    assert db.execute("select count(*) from quality where kind='packet_loss'").fetchone()[0] == 1
    # output around the gap is flagged invalid, later output recovers
    t_gap = 150
    inv = db.execute("select count(*) from openibis where derivation='L' and t_data_end_s between ? and ? and valid=0",
                     (t_gap + 1, t_gap + 4)).fetchone()[0]
    assert inv > 0
    late = db.execute("select valid from openibis where derivation='L' and t_data_end_s > ? ", (t_gap + 12,)).fetchall()
    assert late and all(v[0] == 1 for v in late)
    # raw recording is complete and in order
    chunks = sorted((tmp_path / "raw").glob("raw_*.npy"))
    assert sum(np.load(c).shape[1] for c in chunks) == 300 * 250
    # sedated > GA on the stored output
    a = db.execute("select avg(depth) from openibis where derivation='L' and valid=1 and t_data_end_s between 125 and 148").fetchone()[0]
    g = db.execute("select avg(depth) from openibis where derivation='L' and valid=1 and t_data_end_s between 250 and 298").fetchone()[0]
    assert a > g + 20
    # EEG metrics are stored every 0.5 s per derivation; the gap is flagged; Kugler (primary) is valid
    n, gaps, kv, emg = db.execute("select count(*), sum(flag_gap), sum(kugler_valid), avg(emg_db) "
                                  "from metrics where derivation='L'").fetchone()
    assert abs(n - ((300 - 8) * 2 + 1)) <= 2 and gaps >= 2 and kv > 0.8 * n and emg is not None   # resampler delay
    sef_aw, sef_ga = (db.execute("select avg(sef95) from metrics where derivation='L' and valid=1 "
                                 "and t_data_end_s between ? and ?", w).fetchone()[0] for w in ((20, 95), (220, 295)))
    assert sef_aw > sef_ga


def test_artefact_flagging(tmp_path):
    src = SyntheticSource([("ga", 200)], fs=250, n_ch=1)
    src._x[0, 250 * 150] = 2000.0                  # one huge spike
    store = SQLiteStore(tmp_path / "a.db")
    mon = Monitor(src, [Derivation("L", 0)], store, None, ["a"])
    mon.run()
    db = sqlite3.connect(tmp_path / "a.db")
    assert db.execute("select count(*) from quality where kind='amplitude'").fetchone()[0] >= 1
    assert db.execute("select count(*) from openibis where valid=0 and t_data_end_s between 151 and 154").fetchone()[0] > 0


def test_events_and_meta(tmp_path):
    src = SyntheticSource([("awake", 10)], fs=250, n_ch=1)
    store = SQLiteStore(tmp_path / "e.db")
    rec = NpyChunkRecorder(tmp_path / "r", ["a"], 250)
    mon = Monitor(src, [Derivation("L", 0)], store, rec, ["a"])
    src.start(); mon.process_chunk(src.read()); mon.mark_event("INC", "skin")
    mon.run()
    db = sqlite3.connect(tmp_path / "e.db")
    assert db.execute("select code,text from events").fetchall() == [("INC", "skin")]
    assert "RESEARCH USE ONLY" in db.execute("select value from meta where key='intended_use'").fetchone()[0]
    assert json.loads((tmp_path / "r" / "annotations.json").read_text())[0][2] == "INC skin"


def test_make_recorder_fallback(tmp_path):
    rec, kind = make_recorder(tmp_path / "x", ["a"], 250)
    rec.write(np.zeros((1, 500))); rec.close()
    assert kind in ("edf+", "npy")


def test_edf_roundtrip(tmp_path):
    pyedflib = pytest.importorskip("pyedflib")
    from oam.storage import EdfRecorder
    x = np.vstack((np.sin(np.arange(2500) / 10) * 50, np.cos(np.arange(2500) / 10) * 30))
    r = EdfRecorder(tmp_path / "t.edf", ["a", "b"], 250)
    r.write(x); r.annotate(1.0, "INC"); r.close()
    f = pyedflib.EdfReader(str(tmp_path / "t.edf"))
    np.testing.assert_allclose(f.readSignal(0), x[0], atol=0.2)
    f.close()
