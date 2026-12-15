# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Draw 12 fresh VitalDB cases (6 TIVA, 6 volatile) for the Connor comparison.

Implements the sample section of docs/validation/openibis_connor_comparison_prereg.md
exactly. Looks only at drug tracks, SQI and the presence of EEG and BIS: never at BIS
values or any index. Writes results/connor/draw.json (git-ignored) and prints a
markdown table for the pre-registration's "Draw" section.

    python analysis/connor_draw.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
from oam import vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402
from vitaldb_offset_explore import classify, DRUG_TOL_S  # noqa: E402

SEED = 2029
N_PER = 6
MIN_USABLE_S = 3600
OUT = ROOT / "results" / "connor"
PREV_2027 = [53, 59, 188, 535, 580, 710, 798, 941, 1812, 1894, 2434, 2450, 2850, 3030, 3158,
             3209, 3467, 3573, 3958, 4016, 4150, 4355, 4496, 4514, 4622, 4685, 5437, 5729,
             5848, 6144]


def used_cases(cl, eligible):
    used = set(PREV_2027)
    rng = np.random.default_rng(2026)                     # first exploratory run, as drawn
    used |= {int(i) for i in rng.choice(eligible, size=15, replace=False)}
    dev = json.loads((ROOT / "analysis" / "vitaldb_dev_cases.json").read_text())
    used |= set(dev["brief_46"]) | set(dev["rng2028_60"])
    import os
    caches = {Path.home() / ".cache" / "oam" / "vitaldb"}
    if os.environ.get("OAM_VITALDB_CACHE"):
        caches.add(Path(os.environ["OAM_VITALDB_CACHE"]))
    for c in caches:
        used |= {int(p.stem) for p in c.rglob("*.vital") if p.stem.isdigit()}
    for f in (ROOT / "docs" / "validation").glob("*.md"):
        if f.name == "openibis_connor_comparison_prereg.md":
            continue
        used |= {int(m) for m in re.findall(r"[Cc]ases? (\d{1,4})\b", f.read_text())}
    return used


def screen(cl, cid):
    try:
        bc = cl.load_bis(cid, numeric_tracks=("BIS/BIS", "BIS/SQI") + ("Primus/MAC", "Orchestra/PPF20_CE"))
    except Exception as e:                                  # noqa: BLE001
        return None, f"load failed: {type(e).__name__}"
    x = bc.eeg.get("BIS/EEG1_WAV")
    if x is None or x.size == 0:
        return None, "no BIS/EEG1_WAV in file"
    fs = bc.fs
    t = np.arange(0, x.size / fs, 1.0)                      # 1 s grid
    i = (t * fs).astype(int)
    eeg_ok = np.isfinite(x[np.minimum(i, x.size - 1)])
    bis, sqi = bc.numeric.get("BIS/BIS"), bc.numeric.get("BIS/SQI")
    if bis is None or sqi is None:
        return None, "no BIS or SQI track"
    bis_present = np.isfinite(cmp._sample_hold(bis.t, bis.v, t, 5))   # presence only
    sqi_v = cmp._sample_hold(sqi.t, sqi.v, t, 5)
    usable = eeg_ok & bis_present & (np.nan_to_num(sqi_v) >= 50)
    if usable.sum() < MIN_USABLE_S:
        return None, f"usable time {usable.sum() / 60:.0f} min < 60"

    def drug(name):
        tr = bc.numeric.get(name)
        return cmp._sample_hold(tr.t, tr.v, t[usable], DRUG_TOL_S) if tr is not None else np.full(usable.sum(), np.nan)
    agent = classify(drug("Primus/MAC"), drug("Orchestra/PPF20_CE"))
    return dict(agent=agent, usable_min=round(usable.sum() / 60), eeg2="BIS/EEG2_WAV" in bc.eeg), None


def main():
    cl = vc.VitalDBClient()
    eligible = sorted(cl.find_cases(vc.BIS_REQUIRED))
    used = used_cases(cl, eligible)
    pool = [c for c in eligible if c not in used]
    order = [int(c) for c in np.random.default_rng(SEED).permutation(pool)]
    got, walked = {"TIVA": [], "volatile": []}, []
    for cid in order:
        if all(len(v) == N_PER for v in got.values()):
            break
        info, why = screen(cl, cid)
        if info is None:
            walked.append(dict(case=cid, result="skipped", reason=why))
        elif info["agent"] not in got:
            walked.append(dict(case=cid, result="skipped", reason=info["agent"], **info))
        elif len(got[info["agent"]]) == N_PER:
            walked.append(dict(case=cid, result="skipped", reason=f"{info['agent']} already full", **info))
        else:
            got[info["agent"]].append(cid)
            walked.append(dict(case=cid, result="accepted", **info))
        print(walked[-1], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rec = dict(seed=SEED, n_eligible=len(eligible), n_excluded_used=len(used & set(eligible)),
               n_pool=len(pool), accepted=got, walked=walked)
    (OUT / "draw.json").write_text(json.dumps(rec, indent=1))
    print(f"\nEligible {len(eligible)}; excluded as used {rec['n_excluded_used']}; pool {len(pool)}; "
          f"walked {len(walked)}.\n")
    print("| Order | Case | Result | Agent / reason | Usable min | EEG2 |\n|---|---|---|---|---|---|")
    for k, w in enumerate(walked, 1):
        print(f"| {k} | {w['case']} | {w['result']} | {w.get('agent', w['reason']) if w['result'] == 'accepted' else w['reason']} "
              f"| {w.get('usable_min', '')} | {'yes' if w.get('eeg2') else ('no' if 'eeg2' in w else '')} |")
    print(f"\nAccepted TIVA: {sorted(got['TIVA'])}\nAccepted volatile: {sorted(got['volatile'])}")


if __name__ == "__main__":
    main()
