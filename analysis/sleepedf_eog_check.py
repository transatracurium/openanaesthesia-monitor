# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Exploratory check of ocular-artefact removal (oam/eog.py) on Sleep-EDF Expanded.

Question: does EOG regression stop eye movements in WAKE being read as slow waves (delta),
while keeping the genuine slow waves of deep sleep (R&K stages 3 and 4)?

Data: Sleep-EDF Expanded, sleep-cassette, night 1 of subjects 0-19 (Kemp et al., IEEE TBME
2000; Goldberger et al., PhysioNet 2000; ODC-By 1.0). Channels used: EEG Fpz-Cz and the single
horizontal EOG, both 100 Hz. Only horizontal EOG exists here, so blinks (vertical) are only
partly removable - a limit of this check, not of the OAM montage (which has VEOG).

Nothing is tuned on these data: EogRegressor and the Kugler-type epoch labeller run with
their committed defaults. Sleep is not anaesthesia; this tests the cleaning step only.

Wake analysed: W epochs from 30 min before sleep onset to 30 min after final awakening
(excludes long lights-on periods). Per 30 s scored epoch: 0.5-3.5 Hz power, and the 15
non-overlapping 2 s labels from oam.kugler (delta / artefact / other), raw vs cleaned.

    python analysis/sleepedf_eog_check.py   (expects files in ~/.cache/oam/sleepedf)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyedflib
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from oam import kugler as kg                 # noqa: E402
from oam.eog import EogRegressor             # noqa: E402

DATA = Path.home() / ".cache/oam/sleepedf"
STAGE = {"Sleep stage W": "W", "Sleep stage 1": "S1", "Sleep stage 2": "S2", "Sleep stage 3": "S3",
         "Sleep stage 4": "S4", "Sleep stage R": "REM"}


def load(psg, hyp):
    f = pyedflib.EdfReader(str(psg))
    lab = f.getSignalLabels()
    eeg = f.readSignal(lab.index("EEG Fpz-Cz"))
    eog = f.readSignal(lab.index("EOG horizontal"))
    fs = f.getSampleFrequency(lab.index("EEG Fpz-Cz"))
    f.close()
    h = pyedflib.EdfReader(str(hyp))
    on, du, de = h.readAnnotations()
    h.close()
    ep = []
    for o, d, s in zip(on, du, de):
        for k in range(int(d // 30)):
            ep.append((o + 30 * k, STAGE.get(str(s), "?")))
    return eeg, eog, fs, pd.DataFrame(ep, columns=["t", "stage"])


def labels_30s(x128, start_s, st):
    """15 Kugler-type 2 s labels for the 30 s epoch starting at start_s (128 Hz signal)."""
    out = []
    for k in range(15):
        a = int((start_s + 2 * k) * 128)
        seg = x128[a:a + 256]
        ctx = x128[max(0, a + 256 - int(kg.CONTEXT_S * 128)):a + 256]
        if seg.size < 256:
            return None
        out.append(st.label_epoch(seg, ctx)[0])
    return out


def delta_power(x, fs):
    f, p = signal.welch(x, fs, nperseg=int(4 * fs))
    m = (f >= 0.5) & (f < 3.5)
    return float(np.sum(p[m]) * (f[1] - f[0]))


def run_one(psg, hyp):
    eeg, eog, fs, ep = load(psg, hyp)
    reg = EogRegressor(fs, 1, 1)
    clean = reg.push(eeg[None, :], eog[None, :])[0]
    hp = signal.sosfilt(signal.butter(2, 0.3, "highpass", fs=fs, output="sos"), eeg)  # same high-pass
    up, down = 32, 25                                    # 100 -> 128 Hz
    r128 = signal.resample_poly(hp, up, down)
    c128 = signal.resample_poly(clean, up, down)
    sleep = ep[ep.stage.isin(["S1", "S2", "S3", "S4", "REM"])]
    t0, t1 = sleep.t.min() - 1800, sleep.t.max() + 1800
    ep = ep[(ep.t >= t0) & (ep.t <= t1) & (ep.stage != "?")]
    st = kg.KuglerStager()
    rows = []
    for t, s in zip(ep.t, ep.stage):
        a, b = int(t * fs), int((t + 30) * fs)
        if b > hp.size:
            break
        lr, lc = labels_30s(r128, t, st), labels_30s(c128, t, st)
        if lr is None or lc is None:
            continue
        rows.append(dict(t=t, stage=s, dp_raw=delta_power(hp[a:b], fs), dp_clean=delta_power(clean[a:b], fs),
                         delta_raw=lr.count("delta") / 15, delta_clean=lc.count("delta") / 15,
                         art_raw=lr.count("artefact") / 15, art_clean=lc.count("artefact") / 15))
    d = pd.DataFrame(rows)
    d["b_final"] = float(reg.b[0, 0])
    return d


def main():
    picks = sorted(DATA.glob("SC4??1E0-PSG.edf"))
    parts = []
    for psg in picks:
        hyp = next(DATA.glob(psg.name[:6] + "*-Hypnogram.edf"))
        d = run_one(psg, hyp)
        d["rec"] = psg.name[:7]
        parts.append(d)
        print(psg.name[:7], len(d), "epochs; final HEOG coefficient %.3f" % d.b_final.iloc[0], flush=True)
    d = pd.concat(parts, ignore_index=True)
    out = Path("results/sleepedf")
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "eog_check.csv", index=False)
    d["slowwave_raw"] = (d.delta_raw / (1 - d.art_raw).clip(lower=1 / 15)) >= 0.3
    d["slowwave_clean"] = (d.delta_clean / (1 - d.art_clean).clip(lower=1 / 15)) >= 0.3
    g = d.groupby("stage")
    summ = pd.DataFrame({
        "epochs": g.size(),
        "delta_power_kept_median": g.apply(lambda x: float(np.median(x.dp_clean / x.dp_raw))),
        "delta_labels_raw": g.delta_raw.mean(), "delta_labels_clean": g.delta_clean.mean(),
        "artefact_raw": g.art_raw.mean(), "artefact_clean": g.art_clean.mean(),
        "slowwave_epochs_raw": g.slowwave_raw.mean(), "slowwave_epochs_clean": g.slowwave_clean.mean(),
    }).loc[["W", "S1", "S2", "S3", "S4", "REM"]]
    pd.set_option("display.width", 200)
    print(summ.round(3).to_string())
    summ.round(4).to_csv(out / "eog_check_summary.csv")


if __name__ == "__main__":
    main()
