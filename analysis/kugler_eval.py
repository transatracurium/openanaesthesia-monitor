# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Run the OAM Kugler-type stager (experimental) on cached VitalDB cases and tabulate stages
against the concurrently recorded BIS. BIS is NOT a reference standard for Kugler stages;
this is a plausibility check only. F uses the recorded BIS/SR (>= 5 %) so that the check
does not depend on OpenBSR.

    python analysis/kugler_eval.py --set dev  4685 580 ...
    python analysis/kugler_eval.py --set test 1142 169 ...
Writes results/kugler/<set>_stages.csv and prints the stage-by-BIS-band table.
VitalDB data (CC BY 4.0) - see THIRD_PARTY.md. results/ is not committed.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oam import kugler as kg                               # noqa: E402
from oam import vitaldb_compare as cmp                     # noqa: E402
from oam.vitaldb_client import VitalDBClient               # noqa: E402
from vitaldb_offset_explore import EXTRA, classify         # noqa: E402

ORDER = {s: i for i, s in enumerate(kg.STAGES)}


def run_case(cl, cid, min_s=60, thresholds=None):
    bc = cl.load_bis(cid, numeric_tracks=EXTRA)
    x = bc.eeg["BIS/EEG1_WAV"]
    tr = bc.numeric.get
    mac, ppf = tr("Primus/MAC"), tr("Orchestra/PPF20_CE")
    agent = classify(mac.v if mac else np.zeros(1), ppf.v if ppf else np.zeros(1))
    rows = []
    for a, b in cmp.contiguous_runs(x, int(min_s * kg.FS)):
        sr = tr("BIS/SR")
        st = kg.KuglerStager(thresholds=thresholds)
        chunk = 16 * kg.FS
        for i in range(a, b, chunk):
            t_now = (i + chunk) / kg.FS
            if sr is not None:
                v = cmp._sample_hold(sr.t, sr.v, np.array([t_now]), 5)[0]
                st.set_bsr(v if np.isfinite(v) else 0.0)
            for r in st.push(x[i:min(i + chunk, b)]):
                if int(r.t_data_end_s * 2) % 4 == 0 and r.t_data_end_s >= st.th["window_s"]:   # one per 2 s
                    rows.append((a / kg.FS + r.t_data_end_s, r.stage, r.valid))
    if not rows:
        return None
    d = pd.DataFrame(rows, columns=["t", "stage", "valid"])
    for name, col in (("BIS/BIS", "bis"), ("BIS/SQI", "sqi")):
        q = tr(name)
        d[col] = cmp._sample_hold(q.t, q.v, d.t.values, 5) if q is not None else np.nan
    d["case"], d["agent"] = cid, agent
    return d


def summarise(d):
    d = d[(d.sqi >= 50) & d.bis.notna() & d.valid].copy()
    d["bis_band"] = pd.cut(d.bis, [0, 40, 60, 80, 101], labels=["<40", "40-60", "60-80", "80-100"])
    tab = pd.crosstab([d.agent, d.bis_band], d.stage, normalize="index").round(2)
    d["ord"] = d.stage.map(ORDER)
    k = d.dropna(subset=["ord"])
    per = [spearmanr(g.ord, g.bis)[0] for _, g in k.groupby("case") if g.ord.nunique() > 1]
    return tab, dict(n_cases=d.case.nunique(), n=len(d), spearman_case_median=float(np.nanmedian(per)),
                     spearman_pooled=float(spearmanr(k.ord, k.bis)[0]),
                     unclassified=float((d.stage == "?").mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("cases", nargs="+", type=int)
    a = ap.parse_args()
    cl = VitalDBClient(offline=True)
    out = Path("results/kugler")
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for c in a.cases:
        try:
            d = run_case(cl, c)
        except Exception as e:                                      # missing tracks etc.
            print(c, "skipped:", e)
            continue
        if d is not None:
            parts.append(d)
            print(c, d.agent.iloc[0], len(d), flush=True)
    d = pd.concat(parts, ignore_index=True)
    d.to_csv(out / f"{a.set}_stages.csv", index=False)
    tab, s = summarise(d)
    pd.set_option("display.width", 250)
    print(tab.to_string())
    print(s)


if __name__ == "__main__":
    main()
