# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Does oam.beta's cortical beta track muscle activity? VitalDB check (exploratory).

For each cached VitalDB case, every 30 s window with BIS SQI >= 50: raw 12.5-20 Hz relative
power, and oam.beta excess (dB), against the BIS monitor's own EMG (70-110 Hz, dB) - a band the
128 Hz EEG cannot see, so it is an independent muscle measure. Within-case Spearman correlations.
A cortical measure should correlate weakly with EMG; a contaminated one strongly.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from oam import vitaldb_compare as cmp                  # noqa: E402
from oam.beta import cortical_beta                      # noqa: E402
from oam.vitaldb_client import VitalDBClient            # noqa: E402

FS = 128
STRIDE_S = 60


def main(ids):
    cl = VitalDBClient(offline=True)
    rows = []
    for c in ids:
        try:
            bc = cl.load_bis(c, numeric_tracks=("BIS/BIS", "BIS/SQI", "BIS/EMG"))
        except Exception:
            continue
        x = bc.eeg.get("BIS/EEG1_WAV")
        if x is None:
            continue
        tr = bc.numeric
        if tr.get("BIS/EMG") is None:
            continue
        for a in range(0, len(x) - 30 * FS, STRIDE_S * FS):
            seg = x[a:a + 30 * FS]
            if not np.all(np.isfinite(seg)) or np.ptp(seg) > 1000:
                continue
            t = np.array([(a + 30 * FS) / FS])
            sqi = cmp._sample_hold(tr["BIS/SQI"].t, tr["BIS/SQI"].v, t, 5)[0]
            emg = cmp._sample_hold(tr["BIS/EMG"].t, tr["BIS/EMG"].v, t, 5)[0]
            bis = cmp._sample_hold(tr["BIS/BIS"].t, tr["BIS/BIS"].v, t, 5)[0]
            if not (sqi >= 50 and np.isfinite(emg) and np.isfinite(bis)):
                continue
            f, p = signal.welch(seg, FS, nperseg=4 * FS)
            tot = p[(f >= 0.5) & (f < 30)].sum()
            r = cortical_beta(f, p, FS)
            rows.append(dict(case=c, bis=bis, emg=emg, raw_beta_rel=p[(f >= 12.5) & (f < 20)].sum() / tot,
                             raw_beta_db=10 * np.log10(p[(f >= 12.5) & (f < 20)].sum()),
                             excess_db=r.excess_db, assessable=r.assessable))
        print(c, flush=True)
    d = pd.DataFrame(rows)
    out = Path("results/beta")
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "beta_vs_emg.csv", index=False)
    res = {}
    for col in ("raw_beta_db", "raw_beta_rel", "excess_db"):
        rs = [stats.spearmanr(g[col], g.emg)[0] for _, g in d.groupby("case") if len(g) > 20 and g.emg.std() > 1]
        res[col] = (round(float(np.nanmedian(rs)), 2), round(float(np.nanpercentile(rs, 25)), 2), round(float(np.nanpercentile(rs, 75)), 2), len(rs))
    print("within-case Spearman with BIS EMG (median, IQR, n cases):", res)
    print("assessable fraction:", round(d.assessable.mean(), 3))
    d["state"] = pd.cut(d.bis, [0, 40, 60, 80, 101], labels=["<40", "40-60", "60-80", "80-100"])
    print(d.groupby("state", observed=True)[["emg", "raw_beta_db", "excess_db"]].median().round(2).to_string())


if __name__ == "__main__":
    ids = [int(p.stem) for p in (Path.home() / ".cache/oam/vitaldb/1.0.1").glob("*.vital")]
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    main(sorted(ids)[:n])
