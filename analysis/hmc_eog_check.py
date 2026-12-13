# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Exploratory check of ocular-artefact removal (oam/eog.py) on the HMC sleep staging database.

Same question as analysis/sleepedf_eog_check.py, on data that HAS vertical EOG: HMC records
AASM EOG E1-M2 and E2-M2 (one electrode below one eye's outer canthus, one above the other),
frontal EEG F4-M1 and occipital O2-M1 at 256 Hz, staged by sleep technicians (AASM W, N1-N3, R).
Alvarez-Estevez & Rijsman, PLoS ONE 2021;16:e0256111; PhysioNet, CC BY 4.0.

Nothing is tuned on these data: EogRegressor (2 EOG regressors: E1, E2) and the Kugler-type
epoch labeller run with committed defaults. Sleep is not anaesthesia; this tests cleaning only.
Wake analysed: W epochs between "Lights off" and "Lights on".

    python analysis/hmc_eog_check.py   (expects files in ~/.cache/oam/hmc)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyedflib
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oam import kugler as kg                          # noqa: E402
from oam.eog import EogRegressor                      # noqa: E402
from sleepedf_eog_check import labels_30s, delta_power   # noqa: E402

DATA = Path.home() / ".cache/oam/hmc"
STAGE = {"Sleep stage W": "W", "Sleep stage N1": "N1", "Sleep stage N2": "N2", "Sleep stage N3": "N3",
         "Sleep stage R": "REM"}


def load(rec):
    f = pyedflib.EdfReader(str(DATA / f"{rec}.edf"))
    lab = f.getSignalLabels()
    sig = {k: f.readSignal(lab.index(k)) for k in ("EEG F4-M1", "EEG O2-M1", "EOG E1-M2", "EOG E2-M2")}
    fs = f.getSampleFrequency(lab.index("EEG F4-M1"))
    f.close()
    sc = pd.read_csv(DATA / f"{rec}_sleepscoring.txt", skipinitialspace=True)
    sc.columns = [c.strip() for c in sc.columns]
    on = sc[sc.Annotation.str.strip() == "Lights off"]["Recording onset"]
    off = sc[sc.Annotation.str.strip() == "Lights on"]["Recording onset"]
    t_off = float(on.iloc[0]) if len(on) else 0.0
    t_on = float(off.iloc[0]) if len(off) else np.inf
    ep = sc[sc.Annotation.str.strip().isin(STAGE)].copy()
    ep["stage"] = ep.Annotation.str.strip().map(STAGE)
    ep["t"] = ep["Recording onset"].astype(float)
    ep = ep[(ep.t >= t_off) & (ep.t + 30 <= t_on)]
    return sig, fs, ep[["t", "stage"]]


def run_one(rec):
    sig, fs, ep = load(rec)
    eeg, eog = sig["EEG F4-M1"], np.vstack((sig["EOG E1-M2"], sig["EOG E2-M2"]))
    reg = EogRegressor(fs, 1, 2)
    clean = reg.push(eeg[None, :], eog)[0]
    hp = signal.sosfilt(signal.butter(2, 0.3, "highpass", fs=fs, output="sos"), eeg)
    r128, c128 = signal.resample_poly(hp, 1, 2), signal.resample_poly(clean, 1, 2)
    st = kg.KuglerStager()
    bp = signal.butter(2, [0.3, 4], "bandpass", fs=fs, output="sos")
    e_b, o1_b, o2_b = (signal.sosfiltfilt(bp, x) for x in (hp, sig["EOG E1-M2"], sig["EOG E2-M2"]))
    rows = []
    for t, s in zip(ep.t, ep.stage):
        a, b = int(t * fs), int((t + 30) * fs)
        lr, lc = labels_30s(r128, t, st), labels_30s(c128, t, st)
        if lr is None or lc is None:
            continue
        rows.append(dict(t=t, stage=s, dp_raw=delta_power(hp[a:b], fs), dp_clean=delta_power(clean[a:b], fs),
                         delta_raw=lr.count("delta") / 15, delta_clean=lc.count("delta") / 15,
                         art_raw=lr.count("artefact") / 15, art_clean=lc.count("artefact") / 15,
                         r_e1=np.corrcoef(e_b[a:b], o1_b[a:b])[0, 1], r_e2=np.corrcoef(e_b[a:b], o2_b[a:b])[0, 1]))
    d = pd.DataFrame(rows)
    d["b_e1"], d["b_e2"] = float(reg.b[0, 0]), float(reg.b[1, 0])
    return d


def main():
    recs = sorted(p.stem for p in DATA.glob("SN0*.edf") if "_" not in p.stem)
    parts = []
    for rec in recs:
        d = run_one(rec)
        d["rec"] = rec
        parts.append(d)
        print(rec, len(d), "epochs; coefficients E1 %.3f E2 %.3f" % (d.b_e1.iloc[0], d.b_e2.iloc[0]), flush=True)
    d = pd.concat(parts, ignore_index=True)
    out = Path("results/hmc")
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "eog_check.csv", index=False)
    for k in ("raw", "clean"):
        d[f"slowwave_{k}"] = (d[f"delta_{k}"] / (1 - d[f"art_{k}"]).clip(lower=1 / 15)) >= 0.3
    g = d.groupby("stage")
    summ = pd.DataFrame({
        "epochs": g.size(), "corr_F4_E1": g.r_e1.median(), "corr_F4_E2": g.r_e2.median(),
        "delta_power_kept_median": g.apply(lambda x: float(np.median(x.dp_clean / x.dp_raw))),
        "delta_labels_raw": g.delta_raw.mean(), "delta_labels_clean": g.delta_clean.mean(),
        "artefact_raw": g.art_raw.mean(), "artefact_clean": g.art_clean.mean(),
        "slowwave_epochs_raw": g.slowwave_raw.mean(), "slowwave_epochs_clean": g.slowwave_clean.mean(),
    }).loc[["W", "N1", "N2", "N3", "REM"]]
    pd.set_option("display.width", 250)
    print(summ.round(3).to_string())
    summ.round(4).to_csv(out / "eog_check_summary.csv")


if __name__ == "__main__":
    main()
