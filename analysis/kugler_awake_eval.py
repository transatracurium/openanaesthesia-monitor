# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Awake-before-induction vs maintenance check of the OAM Kugler-type stage.
Revision 3 was pre-registered in docs/validation/kugler_rev3_prereg.md; revision 4 in
docs/validation/kugler_rev4_prereg.md (adds the INVALID fractions). Do not change the
definitions below after a test set has been run.

Definitions (per case, from the recorded BIS/BIS, values <= 0 ignored):
  induction  first time t after the first BIS > 85 at which BIS < 60 and the median BIS over
             [t, t + 180 s) is < 60. Cases without such a baseline are not analysed.
  awake      stage results before induction with recorded BIS >= 80 and SQI >= 50
  maintenance stage results >= 600 s after induction with recorded BIS 30-60 and SQI >= 50
Stage results come from the streaming stager (analysis/kugler_eval.run_case), one per 2 s
once the 30 s window has filled; F uses the recorded BIS/SR (>= 5 %). Stage endpoints use
valid results; the INVALID fractions are reported over all results in each period.

    python analysis/kugler_awake_eval.py --set test --rev 3 <caseids...>
VitalDB data (CC BY 4.0). Results go to results/kugler/ (not committed).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oam import vitaldb_compare as cmp                    # noqa: E402
from oam.vitaldb_client import VitalDBClient              # noqa: E402
from kugler_eval import run_case                          # noqa: E402

DEEP = ("D1", "D2", "E")


def induction_time(t, v):
    t, v = np.asarray(t, float), np.asarray(v, float)
    ok = np.isfinite(v) & (v > 0)
    t, v = t[ok], v[ok]
    aw = t[v > 85]
    if not len(aw):
        return None
    for i in np.where(t > aw[0])[0]:
        if v[i] < 60 and np.median(v[(t >= t[i]) & (t < t[i] + 180)]) < 60:
            return float(t[i])
    return None


def analyse_case(cl, cid, thresholds):
    bc = cl.load_bis(cid, numeric_tracks=("BIS/BIS",))
    b = bc.numeric.get("BIS/BIS")
    if b is None:
        return None, "no BIS/BIS"
    t_ind = induction_time(b.t, b.v)
    if t_ind is None:
        return None, "no awake baseline"
    d = run_case(cl, cid, thresholds=thresholds)
    if d is None:
        return None, "no stage output"
    d = d[(d.sqi >= 50) & d.bis.notna()].copy()
    d["period"] = np.where((d.t < t_ind) & (d.bis >= 80), "awake",
                           np.where((d.t >= t_ind + 600) & d.bis.between(30, 60), "maintenance", ""))
    d = d[d.period != ""]
    d["t_induction"] = t_ind
    return d, "ok"


def endpoints(d):
    inv_a = float((~d[d.period == "awake"].valid.astype(bool)).mean())
    inv_m = float((~d[d.period == "maintenance"].valid.astype(bool)).mean())
    d = d[d.valid.astype(bool)]
    a, m = d[d.period == "awake"], d[d.period == "maintenance"]
    pa = a.groupby("case").stage.apply(lambda s: s.isin(DEEP).mean())
    pa0 = a.groupby("case").stage.apply(lambda s: (s == "A0").mean())
    pm = m.groupby("case").stage.apply(lambda s: (s == "A0").mean())
    md = m.groupby("case").stage.apply(lambda s: s.isin(DEEP).mean())
    return dict(
        n_cases_awake=int(pa.size), n_cases_maint=int(pm.size),
        awake_invalid=inv_a, maint_invalid=inv_m,
        maint_D1_E_pooled=float(m.stage.isin(DEEP).mean()), maint_D1_E_case_median=float(md.median()),
        P1a_awake_deep_pooled=float(a.stage.isin(DEEP).mean()),
        P1b_cases_awake_deep_gt25pct=int((pa > 0.25).sum()),
        P1b_fraction_of_cases=float((pa > 0.25).mean()),
        P2_awake_A0_case_median=float(pa0.median()),
        P3_maint_A0_pooled=float((m.stage == "A0").mean()),
        maint_A0_case_p90=float(pm.quantile(0.9)), maint_A0_case_max=float(pm.max()),
        per_case_awake_deep={int(k): round(float(v), 3) for k, v in pa.items()},
        per_case_awake_A0={int(k): round(float(v), 3) for k, v in pa0.items()},
        per_case_maint_A0={int(k): round(float(v), 3) for k, v in pm.items()},
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--rev", type=int, default=4, help="label for output files only (code version is the checkout)")
    ap.add_argument("--online", action="store_true", help="allow downloading cases")
    ap.add_argument("cases", nargs="+", type=int)
    a = ap.parse_args()
    cl = VitalDBClient(offline=not a.online)
    th = None
    parts, log = [], {}
    for c in a.cases:
        try:
            d, why = analyse_case(cl, c, th)
        except Exception as e:                                   # missing tracks, download errors
            d, why = None, f"error: {e}"
        log[c] = why
        print(c, why, flush=True)
        if d is not None and len(d):
            parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    out = Path("results/kugler")
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / f"awake_{a.set}_rev{a.rev}.csv", index=False)
    ep = endpoints(d)
    ep["case_log"] = {int(k): v for k, v in log.items()}
    (out / f"awake_{a.set}_rev{a.rev}.json").write_text(json.dumps(ep, indent=1))
    print(json.dumps({k: v for k, v in ep.items() if not k.startswith(("per_case", "case_log"))}, indent=1))


if __name__ == "__main__":
    main()
