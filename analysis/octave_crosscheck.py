# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
Cross-check: Connor's ORIGINAL openibis MATLAB code (run in GNU Octave) vs the OAM
Python port, on VitalDB cases, and both vs the recorded BIS.

Prompted by Connor's reply (12 Dec 2026): reproduce the TIVA offset with the original
code before attributing it to the algorithm.

For each case, the EEG (BIS/EEG1_WAV, 128 Hz, uV) is split into the same contiguous
segments as oam.vitaldb_compare (>= 180 s, no gap filling). Each segment is written to
a binary file and passed, as one call, to reference/connor2022/openibis.m in Octave
(Octave 8.4 + signal; MATLAB-compatible shims for nanmean and trimmean in
reference/connor2022/octave_compat/). The OAM streaming port is run on the same segment.

The latest sample used by openibis.m epoch n is in its burst-suppression segment
segment(eeg,n+6.5,2), ending at sample (n+8.5)*64, i.e. (n+8.5)*0.5 s from the segment
start; this is matched to the port's t_data_end_s, defined the same way.

Usage:
  python analysis/octave_crosscheck.py --cases 710 941 580 --out results/octave_crosscheck
Needs: octave (with the signal package) on PATH.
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oam import openibis as oi, vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402
from vitaldb_offset_explore import EXTRA, DRUG_TOL_S, classify  # noqa: E402

REF = ROOT / "reference" / "connor2022"


def run_octave(segments: list[np.ndarray]) -> list[np.ndarray]:
    """Run openibis.m once per segment in a single Octave session."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for i, s in enumerate(segments):
            s.astype("<f8").tofile(td / f"seg{i}.bin")
        script = f"""
addpath('{REF}'); addpath('{REF / 'octave_compat'}');
pkg load signal;
warning('off','all');
for i = 0:{len(segments) - 1}
  fid = fopen(sprintf('{td}/seg%d.bin', i), 'r'); x = fread(fid, Inf, 'double'); fclose(fid);
  y = openibis(x);
  fid = fopen(sprintf('{td}/out%d.bin', i), 'w'); fwrite(fid, y, 'double'); fclose(fid);
end
"""
        (td / "drive.m").write_text(script)
        r = subprocess.run(["octave", "--no-gui", "-q", str(td / "drive.m")],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
        return [np.fromfile(td / f"out{i}.bin", "<f8") for i in range(len(segments))]


def analyse_case(cl, caseid):
    bc = cl.load_bis(caseid, numeric_tracks=EXTRA)
    eeg = bc.eeg[cmp.EEG_TRACK]
    runs = cmp.contiguous_runs(eeg, int(cmp.MIN_SEGMENT_S * bc.fs))
    segs = [eeg[a:b] for a, b in runs]
    octs = run_octave(segs)
    t_all, oct_all, py_all = [], [], []
    for (a, b), seg, yo in zip(runs, segs, octs):
        rows = oi.OpenIBIS().push(seg)
        tp = np.array([r.t_data_end_s for r in rows])
        dp = np.array([r.depth if r.valid else np.nan for r in rows])
        to = (np.arange(1, yo.size + 1) + 8.5) * 0.5         # latest sample used by openibis.m epoch n (BSR segment n+6.5..n+8.5 strides)
        # match on data-end time; keep only epochs past the port's 120 s warm-up
        m = {round(t, 3): v for t, v in zip(tp, dp)}
        yp = np.array([m.get(round(t, 3), np.nan) for t in to])
        t_all.append(a / bc.fs + to)
        oct_all.append(yo)
        py_all.append(yp)
    t = np.concatenate(t_all)
    yo = np.concatenate(oct_all)
    yp = np.concatenate(py_all)

    # pair with recorded BIS exactly as oam.vitaldb_compare does (SQI >= 50)
    bis, sqi = bc.numeric["BIS/BIS"], bc.numeric["BIS/SQI"]
    okb = (bis.v >= 0) & (bis.v <= 100) & (cmp._sample_hold(sqi.t, sqi.v, bis.t, 5.0) >= cmp.SQI_MIN)
    tb, vb = bis.t[okb], bis.v[okb]
    both = np.isfinite(yo) & np.isfinite(yp)
    o_at = cmp._sample_hold(t[both], yo[both], tb, cmp.PAIR_TOLERANCE_S)
    p_at = cmp._sample_hold(t[both], yp[both], tb, cmp.PAIR_TOLERANCE_S)
    k = np.isfinite(o_at) & np.isfinite(p_at)

    mac = cmp._sample_hold(bc.numeric["Primus/MAC"].t, bc.numeric["Primus/MAC"].v, tb[k], DRUG_TOL_S) \
        if "Primus/MAC" in bc.numeric else np.full(k.sum(), np.nan)
    ppf = cmp._sample_hold(bc.numeric["Orchestra/PPF20_CE"].t, bc.numeric["Orchestra/PPF20_CE"].v, tb[k], DRUG_TOL_S) \
        if "Orchestra/PPF20_CE" in bc.numeric else np.full(k.sum(), np.nan)
    d = yp[both] - yo[both]
    lt40 = vb[k] < 40
    return dict(
        caseid=caseid, agent=classify(mac, ppf), n_segments=len(runs),
        n_epochs_compared=int(both.sum()),
        port_minus_octave_max_abs=float(np.max(np.abs(d))) if d.size else np.nan,
        port_minus_octave_mean=float(np.mean(d)) if d.size else np.nan,
        port_minus_octave_p99_abs=float(np.percentile(np.abs(d), 99)) if d.size else np.nan,
        n_bis_pairs=int(k.sum()),
        octave_minus_bis=float(np.mean(o_at[k] - vb[k])),
        port_minus_bis=float(np.mean(p_at[k] - vb[k])),
        octave_minus_bis_lt40=float(np.mean((o_at[k] - vb[k])[lt40])) if lt40.any() else np.nan,
        port_minus_bis_lt40=float(np.mean((p_at[k] - vb[k])[lt40])) if lt40.any() else np.nan,
    )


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
            r = analyse_case(cl, c)
        except Exception as e:
            print(f"[skip] {c}: {e}", file=sys.stderr, flush=True)
            continue
        print(json.dumps(r), flush=True)
        res.append(r)
        (out / "per_case.json").write_text(json.dumps(res, indent=1))
    print(vc.ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()
