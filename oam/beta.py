# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
beta.py - cortical beta, separated from muscle (EMG), for the Kugler-type stage. RESEARCH USE ONLY.

PRINCIPLE: EMG never changes the depth stage. (Clarified 15 Dec 2026: EMG PRESENCE may raise a
separate 'possible responsiveness' alert; its absence is never evidence of unconsciousness.) Kugler's scheme uses beta (B2 "increasing
beta", C2 "abundant frontal beta", D0 "moderate beta"), but scalp beta overlaps EMG.

APPROACH
1. Band: 12.5-20 Hz only ("low beta"). Recordings during neuromuscular block show that EMG
   dominates scalp power above about 20 Hz and spares frequencies below it most (Whitham et
   al., Clin Neurophysiol 2007;118:1877-88; Pope et al. 2009).
2. Cortical beta is a RHYTHM: a peak above the spectrum's background. EMG is broadband and
   adds no peak. The background is modelled as
        P(f) = A * f^-chi  +  B * g(f),     g(f) = f^2 / (f^2 + fc^2)   (fc = 30 Hz)
   - a 1/f cortical component plus a smooth high-pass EMG floor - fitted in log power over
   3-45 Hz (to 0.45 fs if lower) with points well above the fit (peaks) excluded iteratively.
   Cortical beta = power above that background in 12.5-20 Hz; also reported as the band's excess
   over the background in dB (band-averaged, which is steadier than a single-bin peak).
3. Assessability: when the fitted EMG floor at 16 Hz is more than `max_emg_ratio` times the
   cortical background there, a beta peak cannot be judged reliably; `assessable` is False and
   the stage must not use beta (it falls back to rules that do not need it).
Synthetic tests (tests/test_beta.py): adding EMG (up to 16 uV rms) never raised the excess by more
than ~0.15 dB over the same EEG without EMG; on 30 s of pure 1/f background the excess itself
scatters by about +-1 dB, so a "beta present" threshold must be >= ~1.5 dB; genuine 15-19 Hz beta reads 0.9 / 2.8 / 5.0 dB at 1 / 2 / 3 uV rms; moderate EMG
makes genuine beta read up to ~1 dB LOWER (never higher); EMG ~16 uV rms -> not assessable.
VitalDB check (analysis/beta_vs_emg_vitaldb.py; 20 cases, 1,231 60 s windows, SQI >= 50): within-
case Spearman with the BIS monitor's own EMG (70-110 Hz) - raw 12.5-20 Hz power +0.13, excess
-0.14 (IQR -0.24 to -0.08). Median excess by recorded BIS: 80-100 (awake, EMG 47.6 dB) 0.4 dB;
60-80 5.3 dB; 40-60 3.9 dB; < 40 3.1 dB. Awake patients have muscle activity but no cortical beta
rhythm; beta rises with sedation and fades with depth, as in Kugler's B-C stages.
If a 70-110 Hz EMG estimate is available (fs >= 250 Hz) it can be passed to pin the EMG floor;
otherwise the floor is fitted from 20-45 Hz.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import optimize

BETA_BAND = (12.5, 20.0)
FIT_BAND = (3.0, 45.0)
FC = 30.0


@dataclass
class BetaResult:
    cortical_uv2: float          # power above background, 12.5-20 Hz (uV^2)
    excess_db: float             # 12.5-20 Hz power relative to the fitted background (dB); ~0 = no rhythm
    emg_ratio_16hz: float        # fitted EMG floor / cortical 1/f background at 16 Hz
    assessable: bool


def _g(f):
    return f ** 2 / (f ** 2 + FC ** 2)


def cortical_beta(f, p, fs, max_emg_ratio=3.0, emg_floor=None):
    """f, p: one-sided PSD (uV^2/Hz). emg_floor: optional EMG level (uV^2/Hz) at high frequency."""
    f = np.asarray(f, float)
    p = np.asarray(p, float)
    hi = min(FIT_BAND[1], 0.45 * fs)
    m = (f >= FIT_BAND[0]) & (f <= hi)
    ff, lp = f[m], np.log(p[m] + 1e-12)
    keep = np.ones(ff.size, bool)
    a0 = np.exp(np.polyfit(np.log(ff), lp, 1))
    x0 = [np.log(p[m][0] * ff[0]), 1.0, np.log(max(np.median(p[m][ff > 20]) if np.any(ff > 20) else 1e-3, 1e-6))]

    def model(x, fv):
        b = x[2] if emg_floor is None else np.log(max(emg_floor, 1e-12))
        return np.log(np.exp(x[0]) * fv ** -x[1] + np.exp(b) * _g(fv))

    x = np.array(x0, float)
    for _ in range(3):                                    # exclude peaks, refit
        res = optimize.least_squares(lambda v: model(v, ff[keep]) - lp[keep], x,
                                     bounds=([-50, 0.0, -50], [50, 4.0, 50]))
        x = res.x
        r = lp - model(x, ff)
        s = np.std(r[keep]) if keep.sum() > 3 else 0.0
        keep = r < 1.5 * s
    bm = (f >= BETA_BAND[0]) & (f < BETA_BAND[1])
    fb = f[bm]
    bg = np.exp(model(x, fb))
    above = np.clip(p[bm] - bg, 0, None)
    df = f[1] - f[0]
    b = x[2] if emg_floor is None else np.log(max(emg_floor, 1e-12))
    ratio = float(np.exp(b) * _g(16.0) / (np.exp(x[0]) * 16.0 ** -x[1]))
    excess = 10 * np.log10(np.sum(p[bm]) / np.sum(bg))
    return BetaResult(float(above.sum() * df), float(excess), ratio, bool(ratio <= max_emg_ratio))
