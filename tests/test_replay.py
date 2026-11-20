# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
import struct, threading
import numpy as np
import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

from oam.pipeline import Monitor, Derivation
from oam.sources import SyntheticSource
from oam.storage import SQLiteStore, NpyChunkRecorder
from oam import replay


def _record(tmp_path, seconds=400):
    src = SyntheticSource([("awake", 150), ("sedated", 100), ("ga", 150)], n_ch=2)
    store = SQLiteStore(tmp_path / "oam.db")
    rec = NpyChunkRecorder(tmp_path / "raw_chunks", ["ch1", "ch2"], src.fs)
    mon = Monitor(src, [Derivation("L", 0), Derivation("R", 1)], store, rec, ["ch1", "ch2"])
    mon.request_event("IND", "test")
    mon.run(seconds, threading.Event())
    return mon


def test_session_loads_and_renders(tmp_path):
    _record(tmp_path)
    s = replay.Session(tmp_path)
    assert [d["name"] for d in s.derivations] == ["L", "R"]
    assert abs(s.duration - 400) < 1
    assert len(s.events) == 1 and s.events[0][1] == "IND"
    e_early, e_late = s.epoch_at("L", 140), s.epoch_at("L", 390)
    assert e_early["valid"] > 0 and e_late["depth"] < e_early["depth"]        # awake -> GA
    assert s.epoch_at("L", 1.0) is None or s.epoch_at("L", 1.0)["valid"] == 0  # warm-up
    r = replay.Replay(s)
    r.set_time(300)
    out = tmp_path / "r.png"
    r.save(out)
    assert out.stat().st_size > 20000
    r.set_derivation("R"); r.set_time(10); r.save(tmp_path / "r2.png")


def test_stored_values_not_recalculated(tmp_path):
    mon = _record(tmp_path)
    s = replay.Session(tmp_path)
    last = mon.latest["L"]
    e = s.epoch_at("L", last.t_data_end_s + 1e-6)
    assert abs(e["depth"] - last.depth) < 1e-9 or (np.isnan(e["depth"]) and np.isnan(last.depth))


def test_cli_png(tmp_path):
    _record(tmp_path, 250)
    out = tmp_path / "cli.png"
    replay.main([str(tmp_path), "--png", str(out), "--t", "200"])
    assert out.exists()


def _write_edf(path, sig, fs, with_annotations=True):
    """Hand-built EDF+ file (16-bit) to test the reader without pyEDFlib."""
    n_sig = sig.shape[0] + (1 if with_annotations else 0)
    rec_len = int(fs)
    nrec = sig.shape[1] // rec_len
    pmin, pmax, dmin, dmax = -3276.8, 3276.7, -32768, 32767
    labels = [f"ch{i+1}" for i in range(sig.shape[0])] + (["EDF Annotations"] if with_annotations else [])
    nsamp = [rec_len] * sig.shape[0] + ([30] if with_annotations else [])
    pad = lambda s, w: s.ljust(w)[:w].encode("ascii")
    hdr = pad("0", 8) + pad("X", 80) + pad("X", 80) + pad("01.01.26", 8) + pad("00.00.00", 8)
    hdr += pad(str(256 + 256 * n_sig), 8) + pad("EDF+C", 44) + pad(str(nrec), 8) + pad("1", 8) + pad(str(n_sig), 4)
    hdr += b"".join(pad(l, 16) for l in labels) + b"".join(pad("", 80) for _ in labels)
    hdr += b"".join(pad("uV", 8) for _ in labels)
    hdr += b"".join(pad(str(pmin), 8) for _ in labels) + b"".join(pad(str(pmax), 8) for _ in labels)
    hdr += b"".join(pad(str(dmin), 8) for _ in labels) + b"".join(pad(str(dmax), 8) for _ in labels)
    hdr += b"".join(pad("", 80) for _ in labels) + b"".join(pad(str(n), 8) for n in nsamp)
    hdr += b"".join(pad("", 32) for _ in labels)
    body = b""
    gain = (pmax - pmin) / (dmax - dmin)
    for r in range(nrec):
        for c in range(sig.shape[0]):
            seg = sig[c, r * rec_len:(r + 1) * rec_len]
            body += np.round((seg - pmin) / gain + dmin).astype("<i2").tobytes()
        if with_annotations:
            body += b"\x00" * 60
    path.write_bytes(hdr + body)


def test_edf_reader_roundtrip(tmp_path):
    rng = np.random.default_rng(1)
    sig = np.round(rng.normal(0, 20, (2, 250 * 10)), 1)
    _write_edf(tmp_path / "raw.edf", sig, 250)
    data, fs, labels = replay.read_edf(tmp_path / "raw.edf")
    assert fs == 250 and labels == ["ch1", "ch2"] and data.shape == sig.shape
    np.testing.assert_allclose(data, sig, atol=0.11)
