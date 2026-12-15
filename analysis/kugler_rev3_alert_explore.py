# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""DESCRIPTIVE re-scoring of Kugler revision 3 under the 15 Dec 2026 EMG rule. NOT A TEST.

Rule (project lead, 15 Dec 2026): presence of EMG may be used as evidence of possible
consciousness; its absence is never evidence of unconsciousness. EMG acts through a SEPARATE
ALERT, never through the EEG stage. Eye movements stay remove/withhold/invalidate only.

Revision 3 (frozen at commit 7dd67e7) is loaded unchanged from git. Its epoch labels are reused:
  "beta" = the 30-47 Hz / 20-30 Hz arousal-EMG gate  -> drives the alert, set aside from the stage
  "eye"  = transient peaky delta with no alpha       -> set aside from the stage (never A0)
Variant stage: the 30 s window minus beta and eye epochs; if those are >= 50 % of the window
the stage is WITHHELD; otherwise rev 3's ladder is applied to the remaining epochs with no
"awake" term. F still comes first. Alert: beta epochs >= ALERT_FRAC of the window.

Run only on the 105 VitalDB cases already used (45 rev 3 development + 60 rev 3 test). Period
definitions are those of analysis/kugler_awake_eval.py, unchanged.
    python analysis/kugler_rev3_alert_explore.py <caseids...>
"""
import importlib.util
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
from oam import vitaldb_compare as cmp                    # noqa: E402
from oam.vitaldb_client import VitalDBClient              # noqa: E402
from kugler_awake_eval import induction_time              # noqa: E402

REV3_COMMIT = "7dd67e7"
OUT = ROOT / "results" / "kugler" / "rev3_alert"


def load_rev3():
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{REV3_COMMIT}:oam/kugler.py"],
                         check=True, capture_output=True, text=True).stdout
    p = OUT / "kugler_rev3.py"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(src)
    spec = importlib.util.spec_from_file_location("kugler_rev3", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["kugler_rev3"] = m
    spec.loader.exec_module(m)
    return m


def variant_stage(st, bsr):
    """EEG-only stage from rev 3's labels, beta (EMG) and eye epochs set aside."""
    th, labs = st.th, list(st._labels)
    n = len(labs)
    c = Counter(labs)
    aside = c["beta"] + c["eye"]
    if bsr >= th["f_bsr_pct"]:
        return "F"
    if aside / n >= 0.5:
        return "WITHHELD"
    keep = [(l, a, s) for l, a, s in zip(labs, st._apeak, st._spindle) if l not in ("beta", "eye")]
    m = len(keep)
    ck = Counter(l for l, _, _ in keep)
    fr = {k: ck[k] / m for k in ("flat", "delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed")}
    fr["spindle"] = sum(s for _, _, s in keep) / m
    alpha_ep = [a for l, a, _ in keep if l == "alpha"]
    apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
    theta = fr["theta_high"] + fr["theta_mid"] + fr["theta_low"]
    mid_high = fr["theta_high"] + fr["theta_mid"]
    if fr["delta"] >= 0.8:
        return "E"
    if fr["delta"] >= 0.5:
        return "D2"
    if fr["delta"] >= 0.3:
        return "D1"
    if fr["delta"] >= th["d0_min"]:
        return "D0"
    if fr["theta_high"] >= 0.8:
        return "C2"
    if fr["theta_high"] >= 0.5:
        return "C1"
    if fr["theta_high"] >= 0.3:
        return "C0"
    if fr["alpha"] >= 0.5:
        return "A2" if (np.isfinite(apk) and apk < th["alpha_slow_hz"]) else "A0"
    if fr["alpha"] >= 0.2 and theta > 0:
        return "A2"
    if mid_high >= 0.3:
        return "B2" if (fr["theta_high"] > 0 or fr["spindle"] >= 0.1) else "B1"
    if fr["theta_low"] >= 0.3:
        return "B0" if fr["alpha"] > 0 else "B1"
    return "?"


def run_case(kg, cl, cid):
    bc = cl.load_bis(cid, numeric_tracks=("BIS/BIS", "BIS/SQI", "BIS/SR"))
    b = bc.numeric.get("BIS/BIS")
    if b is None:
        return None, "no BIS/BIS"
    t_ind = induction_time(b.t, b.v)
    if t_ind is None:
        return None, "no awake baseline"
    x = bc.eeg["BIS/EEG1_WAV"]
    sr = bc.numeric.get("BIS/SR")
    rows = []
    for a, bb in cmp.contiguous_runs(x, int(60 * kg.FS)):
        st = kg.KuglerStager()
        chunk = 16 * kg.FS
        for i in range(a, bb, chunk):
            t_now = (i + chunk) / kg.FS
            bsr = 0.0
            if sr is not None:
                v = cmp._sample_hold(sr.t, sr.v, np.array([t_now]), 5)[0]
                bsr = v if np.isfinite(v) else 0.0
            st.set_bsr(bsr)
            for r in st.push(x[i:min(i + chunk, bb)]):
                if int(r.t_data_end_s * 2) % 4 == 0 and r.t_data_end_s >= st.th["window_s"]:
                    labs = list(st._labels)
                    n = len(labs)
                    rows.append((a / kg.FS + r.t_data_end_s, r.stage, variant_stage(st, bsr),
                                 labs.count("beta") / n, labs.count("eye") / n, r.valid))
    if not rows:
        return None, "no stage output"
    d = pd.DataFrame(rows, columns=["t", "rev3", "eeg_stage", "emg_frac", "eye_frac", "valid"])
    for name, col in (("BIS/BIS", "bis"), ("BIS/SQI", "sqi")):
        q = bc.numeric.get(name)
        d[col] = cmp._sample_hold(q.t, q.v, d.t.values, 5) if q is not None else np.nan
    d = d[(d.sqi >= 50) & d.bis.notna() & d.valid].copy()
    d["period"] = np.where((d.t < t_ind) & (d.bis >= 80), "awake",
                           np.where((d.t >= t_ind + 600) & d.bis.between(30, 60), "maintenance", ""))
    d = d[d.period != ""]
    d["case"] = cid
    return d, "ok"


if __name__ == "__main__":
    kg = load_rev3()
    cl = VitalDBClient()
    for cid in map(int, sys.argv[1:]):
        f = OUT / f"{cid}.csv"
        if f.exists():
            continue
        d, why = run_case(kg, cl, cid)
        if d is None:
            (OUT / f"{cid}.skip").write_text(why)
        else:
            d.to_csv(f, index=False)
        print(cid, why, flush=True)
