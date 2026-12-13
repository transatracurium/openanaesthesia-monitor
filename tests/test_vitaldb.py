# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""VitalDB client and exploratory comparison, tested offline.

No network: the catalogue files are small synthetic CSVs in the documented API format
(gzip CSV; /trks has caseid,tname,tid) and the case files are synthetic .vital files
written with the official `vitaldb` package. They are NOT real VitalDB data; the
format of real files was not available when these tests were written (the build
sandbox cannot reach api.vitaldb.net), so the first live run should be checked by eye.
"""
import gzip
import json

import numpy as np
import pytest

vitaldb = pytest.importorskip("vitaldb")

from oam import openibis as oi, synthetic as syn, vitaldb_client as vc, vitaldb_compare as cmp

FS = 128
T0 = 1_700_000_000.0
PLAN = [("awake", 240), ("sedated", 200), ("ga", 300), ("sedated", 160), ("awake", 160)]
GAP = (600, 620)               # seconds of missing EEG
BIS_OFFSET = 3.0               # synthetic "monitor" reads OpenIBIS + 3
BIS_LAG = 10                   # and responds 10 s later
LOW_SQI = (900, 960)           # SQI 20 here


def _vital(path, eeg, bis_t, bis_v, sqi_t, sqi_v):
    vf = vitaldb.VitalFile()
    vf.dtstart, vf.dtend = T0, T0 + eeg.size / FS
    recs = [{"dt": T0 + i, "val": eeg[i * FS:(i + 1) * FS].astype(np.float32)}
            for i in range(eeg.size // FS)]
    vf.add_track("BIS/EEG1_WAV", recs, srate=FS, unit="uV")
    vf.add_track("BIS/BIS", [{"dt": T0 + t, "val": float(v)} for t, v in zip(bis_t, bis_v)])
    vf.add_track("BIS/SQI", [{"dt": T0 + t, "val": float(v)} for t, v in zip(sqi_t, sqi_v)])
    vf.to_vital(str(path))


@pytest.fixture(scope="module")
def synthetic_case(tmp_path_factory):
    """A .vital file whose 'BIS' is OpenIBIS-R itself, shifted by +3 and delayed 10 s."""
    eeg = syn.schedule(PLAN, seed=4)
    # monitor values computed from the complete signal, sampled once per second
    d = oi.compute(eeg)
    t_o, v_o = d["t_data_end_s"], d["depth"]
    bis_t = np.arange(130, eeg.size / FS, 1.0)
    idx = np.searchsorted(t_o, bis_t - BIS_LAG, side="right") - 1
    bis_v = v_o[idx] + BIS_OFFSET
    sqi_t = bis_t
    sqi_v = np.where((bis_t >= LOW_SQI[0]) & (bis_t < LOW_SQI[1]), 20.0, 90.0)
    eeg_gap = eeg.copy()
    eeg_gap[GAP[0] * FS:GAP[1] * FS] = np.nan
    p = tmp_path_factory.mktemp("vdb") / "1.vital"
    _vital(p, eeg_gap, bis_t, bis_v, sqi_t, sqi_v)
    return p


def test_load_bis_file_reads_native_rate_and_gap(synthetic_case):
    bc = vc.load_bis_file(synthetic_case, caseid=1)
    assert bc.fs == 128.0 and bc.eeg_unit["BIS/EEG1_WAV"] == "uV"
    x = bc.eeg["BIS/EEG1_WAV"]
    assert x.size == sum(s for _, s in PLAN) * FS
    assert np.isnan(x[GAP[0] * FS:GAP[1] * FS]).all() and np.isfinite(x[:GAP[0] * FS]).all()
    assert set(bc.numeric) == {"BIS/BIS", "BIS/SQI"}
    assert bc.numeric["BIS/BIS"].t[0] == pytest.approx(130.0)
    assert len(bc.sha256) == 64


def test_contiguous_runs():
    x = np.array([1, 1, np.nan, 1, 1, 1, np.nan, 1.0])
    assert cmp.contiguous_runs(x, 2) == [(0, 2), (3, 6)]
    assert cmp.contiguous_runs(x, 3) == [(3, 6)]
    assert cmp.contiguous_runs(np.full(4, np.nan), 1) == []


def test_compare_recovers_known_offset_and_lag(synthetic_case):
    bc = vc.load_bis_file(synthetic_case, caseid=1)
    r, p = cmp.compare_case(bc, "case1")
    assert r.n_segments == 2
    assert r.excl_sqi == 60                       # the 60 s low-SQI stretch
    assert r.lag_s == pytest.approx(BIS_LAG, abs=1)
    # At zero lag the difference is OpenIBIS(t) - OpenIBIS(t-10) - 3: bias near -3.
    assert r.bias == pytest.approx(-BIS_OFFSET, abs=1.5)
    assert r.pearson_r > 0.9 and r.r_at_lag > 0.99
    # Pairs never come from the gap or the first 120 s after it (warm-up). A BIS value at
    # exactly t = GAP[0] may pair with the last epoch whose data end there.
    assert not np.any((p["t"] > GAP[0]) & (p["t"] < GAP[1] + 120))


def test_run_writes_report_and_provenance(synthetic_case, tmp_path):
    jobs = [("case1", lambda: vc.load_bis_file(synthetic_case, caseid=1)),
            ("broken", lambda: vc.load_bis_file(tmp_path / "missing.vital"))]
    results, summary = cmp.run(jobs, tmp_path / "out", n_boot=50)
    assert [r.case for r in results] == ["case1"]
    s = json.loads((tmp_path / "out" / "summary.json").read_text())
    assert s["meta"]["status"].startswith("EXPLORATORY")
    assert "VitalDB" in s["meta"]["attribution"] and len(s["meta"]["failed"]) == 1
    rep = (tmp_path / "out" / "report.md").read_text()
    assert "not validation" in rep and "CC BY 4.0" in rep
    assert (tmp_path / "out" / "per_case.csv").exists()


def test_client_catalogue_and_cache_offline(tmp_path, synthetic_case, monkeypatch):
    """find_cases and fetch_case use the cache; downloads go through _http_get."""
    rows = "caseid,tname,tid\n1,BIS/EEG1_WAV,a\n1,BIS/BIS,b\n1,BIS/SQI,c\n2,BIS/BIS,d\n3,BIS/EEG1_WAV,e\n"
    (tmp_path / "trks.csv.gz").write_bytes(gzip.compress(rows.encode()))
    (tmp_path / "cases.csv.gz").write_bytes(gzip.compress(b"caseid,age,sex\n1,60,F\n2,45,M\n"))
    calls = []

    def fake_get(url, dest, **_):
        calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(synthetic_case.read_bytes())

    monkeypatch.setattr(vc, "_http_get", fake_get)
    cl = vc.VitalDBClient(tmp_path)
    assert cl.find_cases() == [1]
    assert cl.find_cases(["BIS/BIS"]) == [1, 2]
    assert cl.case_info(2)["sex"] == "M"
    p = cl.fetch_case(1)
    assert calls == [f"{vc.API_URL}/{vc.DATASET_VERSION}/1.vital"]
    cl.fetch_case(1)                                    # cached: no second download
    assert len(calls) == 1
    sums = json.loads((p.parent / "checksums.json").read_text())
    assert sums["1.vital"] == vc._sha256(p)
    assert cl.load_bis(1).caseid == 1
    with pytest.raises(FileNotFoundError):
        vc.VitalDBClient(tmp_path, offline=True).fetch_case(99)


def test_vitaldb_source_plays_case_through_monitor(synthetic_case):
    from oam.sources import VitalDBSource
    from oam.pipeline import Monitor, Derivation
    from oam.display import DisplayBuffer

    class Stub:
        def load_bis(self, caseid, numeric_tracks=()):
            return vc.load_bis_file(synthetic_case, caseid=caseid)

    src = VitalDBSource(1, start_s=500, duration_s=200, client=Stub())
    assert src.fs == 128 and src.n_ch == 1 and src._x.shape[1] == 200 * FS
    t, v = src.reference["BIS/BIS"]
    assert t[0] == pytest.approx(0.0) and t[-1] <= 200          # re-based to the playback start
    buf = DisplayBuffer(["EEG1"])
    for name, (tt, vv) in src.reference.items():
        buf.set_reference(name, tt, vv)
    mon = Monitor(src, [Derivation("EEG1", 0)], on_result=buf.on_result,
                  on_samples=buf.on_samples, on_metrics=buf.on_metrics)
    mon.run(None)
    kt = buf.snapshot()["kugler_trend"]["EEG1"]
    in_gap = (kt[:, 0] > GAP[0] - 500) & (kt[:, 0] <= GAP[1] - 500 + 7)
    assert in_gap.any() and not kt[in_gap, 2].any()               # missing EEG -> stage invalid
    assert kt[kt[:, 0] > GAP[1] - 500 + 31, 2].all()             # valid again once the window refills
    assert "BIS/BIS" in buf.snapshot()["reference"]
