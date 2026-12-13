# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
OpenBSR cross-check on VitalDB: Connor's published openBSR.m (GNU Octave) vs the OAM port
(oam.openbsr), and both, plus openibis's simplified BSR, vs the BIS monitor's recorded
suppression ratio (BIS/SR).

Each contiguous EEG segment (>= 180 s, as oam.vitaldb_compare) is processed from a fresh
start by both implementations. The recorded SR is paired with the latest epoch whose data
end at or before its time (within 1 s), excluding SQI < 50. Exploratory.

Usage:  python analysis/openbsr_crosscheck.py --cases 4080 2450 --out results/openbsr_xc
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oam import openbsr as ob, openibis as oi, vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402

REF = ROOT / "reference" / "connor2022"


def octave_openbsr(segments):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for i, s in enumerate(segments):
            s.astype("<f8").tofile(td / f"s{i}.bin")
        (td / "d.m").write_text(f"""
addpath('{REF}'); pkg load signal; warning('off','all');
for i = 0:{len(segments) - 1}
  fid = fopen(sprintf('{td}/s%d.bin', i)); x = fread(fid, Inf, 'double'); fclose(fid);
  [b, m] = openBSR(x);
  fid = fopen(sprintf('{td}/o%d.bin', i), 'w'); fwrite(fid, [b double(m)], 'double'); fclose(fid);
end
""")
        r = subprocess.run(["octave", "--no-gui", "-q", str(td / "d.m")], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
        return [np.fromfile(td / f"o{i}.bin", "<f8").reshape(2, -1).T for i in range(len(segments))]


def lin_ccc(x, y):
    mx, my = x.mean(), y.mean()
    return float(2 * np.mean((x - mx) * (y - my)) / (x.var() + y.var() + (mx - my) ** 2))


def analyse(cl, caseid):
    bc = cl.load_bis(caseid, numeric_tracks=("BIS/SR", "BIS/SQI", "BIS/BIS"))
    eeg = bc.eeg[cmp.EEG_TRACK]
    runs = cmp.contiguous_runs(eeg, int(cmp.MIN_SEGMENT_S * bc.fs))
    octs = octave_openbsr([eeg[a:b] for a, b in runs])
    t, b_oct, b_py, b_oi, okw = [], [], [], [], []
    for (a, b), o in zip(runs, octs):
        seg = eeg[a:b]
        py = ob.OpenBSR().push(seg)[:o.shape[0]]
        rows = {round(r.t_data_end_s, 3): r for r in oi.OpenIBIS().push(seg)}
        tt = np.array([r.t_data_end_s for r in py])
        t.append(a / bc.fs + tt)
        b_oct.append(o[:, 0])
        b_py.append([r.bsr for r in py])
        b_oi.append([rows[round(x, 3)].bsr if round(x, 3) in rows else np.nan for x in tt])
        okw.append(tt >= 120.0)                     # skip each segment's first 120 s (windows filling)
    t, b_oct, b_py, b_oi, okw = (np.concatenate(v) for v in (t, b_oct, b_py, b_oi, okw))
    sr, sq = bc.numeric["BIS/SR"], bc.numeric["BIS/SQI"]
    keep = (cmp._sample_hold(sq.t, sq.v, sr.t, 5.0) >= cmp.SQI_MIN) & np.isfinite(sr.v)
    ts, vs = sr.t[keep], sr.v[keep]
    at = lambda v: cmp._sample_hold(t[okw], v[okw], ts, cmp.PAIR_TOLERANCE_S)
    p_py, p_oi = at(b_py), at(b_oi)
    k = np.isfinite(p_py) & np.isfinite(p_oi)
    d = np.abs(b_py - b_oct)
    return dict(caseid=caseid, n_epochs=int(d.size), port_vs_octave_max_abs=float(d.max()),
                n_sr_pairs=int(k.sum()), recorded_sr_mean=float(vs[k].mean()),
                recorded_sr_pct_time_gt0=float(100 * np.mean(vs[k] > 0)),
                openbsr_mean=float(p_py[k].mean()), openibis_bsr_mean=float(p_oi[k].mean()),
                ccc_openbsr_vs_sr=lin_ccc(p_py[k], vs[k]), ccc_openibis_vs_sr=lin_ccc(p_oi[k], vs[k]),
                within1_openbsr=float(100 * np.mean(np.abs(p_py[k] - vs[k]) <= 1)),
                within1_openibis=float(100 * np.mean(np.abs(p_oi[k] - vs[k]) <= 1)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cl = vc.VitalDBClient()
    res = []
    for c in a.cases:
        try:
            r = analyse(cl, c)
        except Exception as e:
            print(f"[skip] {c}: {e}", file=sys.stderr, flush=True)
            continue
        print(json.dumps(r), flush=True)
        res.append(r)
        (out / "per_case.json").write_text(json.dumps(res, indent=1))
    print(vc.ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()
