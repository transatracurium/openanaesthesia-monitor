# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Export the 12 Connor-comparison cases as BIS Vista-style .r2a files.

Format (Connor CW, J Clin Monit Comput 2022;36:483-92, text and Table 3; confirmed by him
by email, 15 Dec 2026): no header; two channels interleaved (EEG1, EEG2, EEG1, ...); signed
16-bit little-endian integers; 128 Hz; microvolts = counts * 1675.42688 / 32767.

VitalDB's BIS EEG is already 128 Hz, so nothing is resampled. The .r2a layout cannot hold
gaps, so each case is written as one file per contiguous run of finite EEG on both channels
of at least 60 s (case<id>_seg<k>.r2a), never zero-filled: zeros would look like isoelectric
EEG to the BIS engine. manifest.csv gives each file's start time on the case clock.
case<id>_bis.csv holds the recorded BIS, SQI, SR and EMG on the same clock.

Every file is read back with Connor's own reader logic and compared with the source: the
error must be at most half a step (0.0256 uV) except for clipped samples, which are counted.

    python analysis/connor_export_r2a.py        # writes results/connor/r2a/ (git-ignored)
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oam import vitaldb_client as vc  # noqa: E402

UV_PER_COUNT = 1675.42688 / 32767
FS = 128.0
MIN_RUN_S = 60
OUT = ROOT / "results" / "connor" / "r2a"


def to_counts(uv):
    c = np.rint(uv / UV_PER_COUNT)
    clipped = int(np.sum((c > 32767) | (c < -32768)))
    return np.clip(c, -32768, 32767).astype("<i2"), clipped


def runs(ok, min_len):
    d = np.diff(np.concatenate([[0], ok.astype(np.int8), [0]]))
    a, b = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return [(i, j) for i, j in zip(a, b) if j - i >= min_len]


def main():
    draw = json.loads((ROOT / "results" / "connor" / "draw.json").read_text())
    agent = {c: k for k, v in draw["accepted"].items() for c in v}
    OUT.mkdir(parents=True, exist_ok=True)
    cl = vc.VitalDBClient()
    man = []
    for cid in sorted(agent):
        bc = cl.load_bis(cid)
        assert abs(bc.fs - FS) < 1e-6, (cid, bc.fs)
        x1, x2 = bc.eeg["BIS/EEG1_WAV"], bc.eeg["BIS/EEG2_WAV"]
        n = min(x1.size, x2.size)
        x1, x2 = x1[:n], x2[:n]
        ok = np.isfinite(x1) & np.isfinite(x2)
        for k, (i, j) in enumerate(runs(ok, int(MIN_RUN_S * FS)), 1):
            c1, k1 = to_counts(x1[i:j])
            c2, k2 = to_counts(x2[i:j])
            inter = np.empty(2 * (j - i), dtype="<i2")
            inter[0::2], inter[1::2] = c1, c2
            name = f"case{cid}_seg{k}.r2a"
            (OUT / name).write_bytes(inter.tobytes())
            # read back exactly as Connor's Table 3: fread(fid,[2 inf],'int16') * 1675.42688/32767
            back = np.frombuffer((OUT / name).read_bytes(), dtype="<i2").reshape(-1, 2).T * UV_PER_COUNT
            unclipped = (np.abs(x1[i:j] / UV_PER_COUNT) < 32767) & (np.abs(x2[i:j] / UV_PER_COUNT) < 32767)
            err = max(np.max(np.abs(back[0] - x1[i:j])[unclipped], initial=0),
                      np.max(np.abs(back[1] - x2[i:j])[unclipped], initial=0))
            assert err <= UV_PER_COUNT / 2 + 1e-9, (name, err)
            man.append(dict(file=name, case=cid, agent=agent[cid], segment=k, start_s=round(i / FS, 4),
                            duration_s=round((j - i) / FS, 2), samples_per_channel=j - i,
                            clipped_samples=k1 + k2, max_roundtrip_error_uV=round(float(err), 5),
                            sha256=hashlib.sha256((OUT / name).read_bytes()).hexdigest()))
            print(man[-1], flush=True)
        with open(OUT / f"case{cid}_bis.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["track", "t_s", "value"])
            for trk in ("BIS/BIS", "BIS/SQI", "BIS/SR", "BIS/EMG"):
                tr = bc.numeric.get(trk)
                if tr is None:
                    continue
                for t, v in zip(tr.t, tr.v):
                    if np.isfinite(v):
                        w.writerow([trk.split("/")[1], f"{t:.3f}", f"{v:g}"])
    with open(OUT / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(man[0]))
        w.writeheader()
        w.writerows(man)
    (OUT / "README.txt").write_text(
        "OAM / Connor comparison: 12 VitalDB cases (6 propofol TIVA, 6 volatile; agent in manifest.csv).\n"
        "Data: VitalDB (Lee HC et al., Sci Data 2022;9:279), CC BY 4.0.\n\n"
        ".r2a: BIS Vista USB layout as in Connor, J Clin Monit Comput 2022, Table 3. No header; EEG1 and EEG2\n"
        "interleaved; int16 little-endian; 128 Hz; uV = counts * 1675.42688 / 32767. Read with\n"
        "fread(fid,[2 inf],'int16').\n"
        "VitalDB EEG has gaps, so each case is split into contiguous segments of at least 60 s (never zero-filled).\n"
        "manifest.csv: file, case, agent, segment start time (s) on the case clock, duration, SHA-256.\n"
        "caseNNN_bis.csv: recorded BIS, SQI, SR and EMG from the BIS monitor, times (s) on the same clock.\n\n"
        "Requested if convenient: per-second outputs of openibis, ibis, ezibis and/or the emulated A-2000\n"
        "engine for each file, and for ibis or the engine the mode-selection state (or time since the last\n"
        "detected transient). Analysis plan pre-registered before any file was sent.\n")
    print(f"{len(man)} files; clipped samples total {sum(m['clipped_samples'] for m in man)}")


if __name__ == "__main__":
    main()
