# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
openbsr.py - OpenBSR burst suppression rate (Connor CW. Anesth Analg 2025;140:220-3,
doi:10.1213/ANE.0000000000007141), streaming port.

Connor reports concordance with the A-2000 BIS Engine's suppression ratio of Lin's
r_c = 0.9984 over 22 h 26 min of EEG (63.45% of points identical, 97.5% within 1% BSR),
and recommends it over openibis's simplified +/-5 uV rule (email, 12 Dec 2026). Used here
with his permission for academic use with citation.

The published MATLAB (Table 1) is in reference/connor2022/openBSR.m; this module is checked
against it run in GNU Octave (tests/test_octave_reference.py). Per 0.5 s epoch n (1-based):
  * the 1 s segment eeg((n+6.5)*64 + 1 : (n+8.5)*64) (the same segment as openibis's
    suppression test), compressed three times (soft limit at 7 SD about a linear baseline),
    Blackman-windowed after linear detrend, gives a 1 Hz-resolution power spectrum;
  * hi = 10log10 of 31-47 Hz power, lo = 10log10 of 1-30 Hz power;
  * ref = 19 dB, or, when lo - hi > 15 dB, the 1-20 Hz power bounded to 19-23 dB;
  * trend = 95th percentile (MATLAB prctile) of ref over the last 20 min (2400 epochs);
  * hi is floored at 16->14 dB (piecewise in trend 19->23, negative), threshold =
    20log10(5) x (-0.3 -> -0.1) over trend 19 -> 23;
  * suppressed if (lo + hi)/2 < threshold; BSR = % suppressed over the last 63 s (126
    epochs; fewer at the start, as MATLAB movmean).
Epoch n (numbered from 1, as in MATLAB, so the 63 s and 20 min windows fill exactly as
the published code's do) is complete when sample 64n + 544 has arrived (data end
(64n+544)/128 s), the same timing as OpenIBIS-R's epoch n, so the two line up.

Assumes 128 Hz EEG in uV, artefact-free. Not validated by OAM against a BIS monitor.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

FS = 128
STRIDE = 64
SEG = 128
LATENCY = 544                         # samples needed for epoch 0: (0+8.5)*64
TREND_EPOCHS = 2400                   # 1200 s / 0.5 s
BSR_EPOCHS = 126                      # 63 s / 0.5 s
DB_REF = 20 * np.log10(5.0)
_W = np.blackman(SEG)
_WSUM = np.sum(_W ** 2)
_V = np.vstack([np.arange(1, SEG + 1), np.ones(SEG)]).T


def _baseline(x):
    coef, *_ = np.linalg.lstsq(_V, x, rcond=None)
    return _V @ coef


def _piecewise(x, xp, yp):
    return np.interp(np.clip(x, xp[0], xp[-1]), xp, yp)


def matlab_prctile(x, p):
    """MATLAB prctile for a vector: sorted values at (k-0.5)/n, linear between, clamped."""
    s = np.sort(np.asarray(x, float))
    n = s.size
    if n == 1:
        return float(s[0])
    pos = 100.0 * (np.arange(1, n + 1) - 0.5) / n
    return float(np.interp(p, pos, s))


def spectrum(seg):
    """Lines 20-26: three compressions, then Blackman-windowed power, 1 Hz bins 0..63 Hz."""
    x = np.asarray(seg, float)
    for _ in range(3):
        base = _baseline(x)
        limit = 7.0 * np.std(x)                     # std(x,1): population SD
        r = np.clip((x - base) / limit, -1, 1) if limit > 0 else np.zeros_like(x)
        x = base + ((1 - r ** 2) ** 2) * (x - base)
    f = np.fft.fft(_W * (x - _baseline(x)))
    return 2 * np.abs(f[:SEG // 2]) ** 2 / (SEG * _WSUM)


def _total_power_db(psd, lo, hi):
    v = psd[lo:hi + 1]                              # 1 Hz bins: index == frequency
    with np.errstate(divide="ignore"):
        return 10 * np.log10(np.sum(v[~np.isnan(v)]))


@dataclass
class BsrResult:
    epoch: int
    t_data_end_s: float
    bsr: float
    suppressed: bool
    lo_db: float
    hi_db: float
    ref_trend_db: float
    threshold_db: float


class OpenBSR:
    """Streaming OpenBSR. push(128 Hz uV samples) -> list of BsrResult, one per 0.5 s."""

    def __init__(self):
        self._buf = np.zeros(0)
        self._off = 0
        self._total = 0
        self._n = 1                     # MATLAB's first epoch is n = 1, so windows match exactly
        self._ref = deque(maxlen=TREND_EPOCHS)
        self._map = deque(maxlen=BSR_EPOCHS)

    def push(self, samples):
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        self._buf = np.concatenate((self._buf, x))
        self._total += x.size
        out = []
        while self._total >= STRIDE * self._n + LATENCY:
            st = STRIDE * self._n + 416 - self._off
            psd = spectrum(self._buf[st:st + SEG])
            hi = _total_power_db(psd, 31, 47)
            lo = _total_power_db(psd, 1, 30)
            ref = 19.0
            if lo - hi > 15:
                ref = float(np.clip(_total_power_db(psd, 1, 20), 19, 23))
            self._ref.append(ref)
            trend = matlab_prctile(self._ref, 95)
            hi_f = max(hi, float(_piecewise(trend, [19, 23], [-16, -14])))
            thr = DB_REF * float(_piecewise(trend, [19, 23], [-0.3, -0.1]))
            sup = bool((lo + hi_f) / 2 < thr)
            self._map.append(sup)
            out.append(BsrResult(self._n, (STRIDE * self._n + LATENCY) / FS,
                                 100.0 * float(np.mean(self._map)), sup, lo, hi_f, trend, thr))
            self._n += 1
        keep = STRIDE * self._n + 416 - self._off
        if keep > 8192:
            self._buf = self._buf[keep:]
            self._off += keep
        return out


def openbsr(eeg):
    """Whole-record convenience: returns (bsr, bsr_map) arrays, one value per epoch."""
    r = OpenBSR().push(eeg)
    return np.array([a.bsr for a in r]), np.array([a.suppressed for a in r])
