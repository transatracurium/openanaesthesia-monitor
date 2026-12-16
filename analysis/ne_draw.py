# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Draw fresh VitalDB cases for the Narcotrend-equivalent test (40 TIVA, 20 volatile).

Implements the sample and period sections of
docs/validation/kugler_narcotrend_equivalent_prereg.md exactly. Looks only at drug and pump
tracks, SQI, the presence of EEG and BIS, and the clinical aneend time: never at BIS values,
the stage, OpenIBIS-R or any index. Writes results/narcotrend_eq/draw.json (git-ignored) and
prints the walk table for the pre-registration's "Draw" section.

    python analysis/ne_draw.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
from oam import vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402
from vitaldb_offset_explore import classify, DRUG_TOL_S  # noqa: E402
from connor_draw import used_cases  # noqa: E402

SEED = 2030
N_WANT = {"TIVA": 40, "volatile": 20}
MAX_WALK = 800
CONNOR_12 = [13, 739, 851, 1907, 2103, 2551, 2591, 2621, 3089, 3465, 4425, 5157]
OUT = ROOT / "results" / "narcotrend_eq"
DRUGS = ("Orchestra/PPF20_RATE", "Orchestra/PPF20_CE", "Orchestra/RFTN20_RATE",
         "Orchestra/RFTN50_RATE", "Primus/MAC")
NEED_S = dict(awake=30, induction=60, maintenance=300, emergence=30)


def _first(t, mask):
    i = np.flatnonzero(mask)
    return float(t[i[0]]) if i.size else None


def _last(t, mask):
    i = np.flatnonzero(mask)
    return float(t[i[-1]]) if i.size else None


def periods(t, drug, aneend, agent):
    """Boolean masks on the 1 s grid t for each pre-registered period (before the usable filter).
    `drug` maps track name to raw (t, v) or None. Returns (masks, reason-if-ineligible)."""
    def at(name):
        tr = drug.get(name)
        return cmp._sample_hold(tr.t, tr.v, t, DRUG_TOL_S) if tr is not None else np.full(t.size, np.nan)
    end = (aneend + 600) if aneend is not None else t[-1] + 1
    if agent == "TIVA":
        rate, ce = drug.get("Orchestra/PPF20_RATE"), drug.get("Orchestra/PPF20_CE")
        if rate is None or ce is None:
            return None, "no PPF20_RATE or PPF20_CE"
        ce_ok = np.isfinite(ce.v)
        if not ce_ok.any() or ce.v[ce_ok][0] > 0.1:
            return None, "infusion start not in record"
        t_p = _first(rate.t, np.nan_to_num(rate.v) > 0)
        t_last = _last(rate.t, np.nan_to_num(rate.v) > 0)
        if t_p is None:
            return None, "propofol pump never ran"
        starts = [t_p] + [s for s in (_first(drug[n].t, np.nan_to_num(drug[n].v) > 0)
                                      for n in ("Orchestra/RFTN20_RATE", "Orchestra/RFTN50_RATE")
                                      if drug.get(n) is not None) if s is not None]
        t_aw = min(starts)
        c = at("Orchestra/PPF20_CE")
        return dict(awake=t < t_aw,
                    induction=(t >= t_p) & (t <= t_p + 420),
                    maintenance=(t >= t_p + 900) & (t <= t_last) & (np.nan_to_num(c) >= 2.0),
                    emergence=(t > t_last) & np.isfinite(c) & (c <= 1.5) & (t <= end)), None
    mac = at("Primus/MAC")
    m = np.nan_to_num(mac)
    t03, t05 = _first(t, m >= 0.3), _last(t, m >= 0.5)
    if t03 is None or t05 is None:
        return None, "MAC never reached 0.5"
    return dict(maintenance=(t >= t03 + 900) & (t <= t05) & (m >= 0.6),
                emergence=(t > t05) & np.isfinite(mac) & (mac <= 0.3) & (t <= end)), None


def screen(cl, cid):
    try:
        bc = cl.load_bis(cid, numeric_tracks=("BIS/BIS", "BIS/SQI") + DRUGS)
    except Exception as e:                                  # noqa: BLE001
        return None, f"load failed: {type(e).__name__}"
    x = bc.eeg.get("BIS/EEG1_WAV")
    if x is None or x.size == 0:
        return None, "no BIS/EEG1_WAV in file"
    fs = bc.fs
    t = np.arange(0, x.size / fs, 1.0)
    i = (t * fs).astype(int)
    eeg_ok = np.isfinite(x[np.minimum(i, x.size - 1)])
    bis, sqi = bc.numeric.get("BIS/BIS"), bc.numeric.get("BIS/SQI")
    if bis is None or sqi is None:
        return None, "no BIS or SQI track"
    usable = (eeg_ok & np.isfinite(cmp._sample_hold(bis.t, bis.v, t, 5))     # presence only
              & (np.nan_to_num(cmp._sample_hold(sqi.t, sqi.v, t, 5)) >= 50))

    def at(name):
        tr = bc.numeric.get(name)
        return cmp._sample_hold(tr.t, tr.v, t[usable], DRUG_TOL_S) if tr is not None else np.full(usable.sum(), np.nan)
    agent = classify(at("Primus/MAC"), at("Orchestra/PPF20_CE"))
    if agent not in N_WANT:
        return dict(agent=agent), agent
    info = cl.case_info(cid) or {}
    try:
        aneend = float(info.get("aneend"))
    except (TypeError, ValueError):
        aneend = None
    masks, why = periods(t, {n: bc.numeric.get(n) for n in DRUGS}, aneend, agent)
    if masks is None:
        return dict(agent=agent), why
    secs = {k: int((m & usable).sum()) for k, m in masks.items()}
    short = [k for k, s in secs.items() if s < NEED_S[k]]
    out = dict(agent=agent, **{f"{k}_s": s for k, s in secs.items()})
    return out, (f"too little usable {', '.join(short)}" if short else None)


def main():
    cl = vc.VitalDBClient()
    eligible = sorted(cl.find_cases(vc.BIS_REQUIRED))
    used = used_cases(cl, eligible) | set(CONNOR_12)
    pool = [c for c in eligible if c not in used]
    order = [int(c) for c in np.random.default_rng(SEED).permutation(pool)]
    got, walked = {k: [] for k in N_WANT}, []
    for cid in order:
        if all(len(got[k]) == n for k, n in N_WANT.items()) or len(walked) >= MAX_WALK:
            break
        info, why = screen(cl, cid)
        info = info or {}
        a = info.get("agent")
        if why is None and len(got[a]) == N_WANT[a]:
            why = f"{a} already full"
        if why is None:
            got[a].append(cid)
            walked.append(dict(case=cid, result="accepted", **info))
        else:
            walked.append(dict(case=cid, result="skipped", reason=why, **info))
        print(walked[-1], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rec = dict(seed=SEED, n_eligible=len(eligible), n_excluded_used=len(used & set(eligible)),
               n_pool=len(pool), accepted=got, walked=walked)
    (OUT / "draw.json").write_text(json.dumps(rec, indent=1))
    print(f"\nEligible {len(eligible)}; excluded as used {rec['n_excluded_used']}; pool {len(pool)}; "
          f"walked {len(walked)}.\n")
    print("| Order | Case | Result | Agent or reason |\n|---|---|---|---|")
    for k, w in enumerate(walked, 1):
        print(f"| {k} | {w['case']} | {w['result']} | "
              f"{w['agent'] if w['result'] == 'accepted' else w.get('reason', '')} |")
    for k in N_WANT:
        print(f"\nAccepted {k} ({len(got[k])}): {sorted(got[k])}")


if __name__ == "__main__":
    main()
