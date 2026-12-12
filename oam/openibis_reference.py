# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
openibis_reference.py - LITERAL, line-by-line Python port of the MATLAB listing in

    Connor CW. Open Reimplementation of the BIS Algorithms for Depth of Anesthesia.
    Anesth Analg 2022;135(4):855-64, Table (lines 1-64).

PURPOSE
    This is the test oracle for oam.openibis (the optimised streaming engine). It is
    deliberately slow and unclever: every function keeps the MATLAB name, 1-based epoch
    index `n` and the MATLAB helper definitions so that it can be audited against the
    printed listing side by side. Do not optimise it.

    Input : column vector of EEG in microvolts at 128 Hz (artefact-free).
    Output: one depth-of-anaesthesia score (0-100) per 0.5 s epoch.

MATLAB SEMANTICS THAT MATTER (and are reproduced here)
    * segment(): eeg(from*nStride + (1:number*nStride)) - 1-based, so the 0-based start
      is from*nStride (NOT (from-1)*nStride).
    * bound() uses min(max(x,lo),hi). MATLAB max/min IGNORE NaN, so piecewise(NaN,...)
      returns yp(1) rather than NaN. numpy.fmax/fmin have the same behaviour.
    * movmean(x,[k,0]) shrinks at the start of the record.
    * trimmean(.,50) ignores NaN and removes round(n/4) values from each end (MATLAB's
      default 'round' flag). This matters whenever the 30 s window holds NaN rows from
      burst-suppressed epochs. Until 12 Dec 2026 floor() was used here, which differed from
      Connor's code in about 1 epoch in 1,000 on VitalDB data, by up to ~9.5 points.

Cross-checked 12 Dec 2026 against Connor's published MATLAB code run in GNU Octave
(reference/connor2022/, analysis/octave_crosscheck.py): identical to ~1e-13 on synthetic
and VitalDB EEG after the trimmean fix. Not yet checked against MATLAB itself or against
the author's own outputs. See README "Verification status".
"""
import numpy as np
from scipy import signal

FS_REQUIRED = 128


# ---- helper functions (names as in the listing, lines 54-64) --------------------
def nEpochs(eeg, Fs, stride):
    nStride = int(Fs * stride)
    N = int(np.floor((len(eeg) - Fs) / nStride)) - 10
    return N, nStride


def bandRange(frm, to, bins):
    """0-based indices equivalent to MATLAB ((from/bins):(to/bins))+1 (1-based)."""
    return np.arange(int(round(frm / bins)), int(round(to / bins)) + 1)


def baseline(x):
    n = len(x)
    t = np.arange(1, n + 1, dtype=float)
    v = np.column_stack((t ** 0, t ** 1))            # (1:n)'.^(0:1)
    coef = np.linalg.lstsq(v, x, rcond=None)[0]      # v \ x
    return v @ coef


def bound(x, lo, hi):
    return np.fmin(np.fmax(x, lo), hi)               # NaN-ignoring, like MATLAB


def segment(eeg, frm, number, nStride):
    start = int(round(frm * nStride))
    return eeg[start:start + int(number * nStride)]


def isNotBurstSuppressed(BSRmap, n, p):
    """~((n<p) || any(BSRmap(n+((1-p):0)))) with 1-based n."""
    if n < p:
        return False
    return not np.any(BSRmap[n - p:n])               # elements n-p+1 .. n (1-based)


def timeRange(seconds, n, stride):
    return np.arange(max(1, n - int(seconds / stride) + 1), n + 1)   # 1-based


def prctmean(x, lo, hi):
    x = x[~np.isnan(x)]
    if x.size == 0:
        return np.nan
    v = np.percentile(x, [lo, hi])                   # MATLAB prctile: linear, same for 50/100
    return float(np.mean(x[(x >= v[0]) & (x <= v[1])]))


def piecewise(x, xp, yp):
    xp = np.asarray(xp, float)
    return np.interp(bound(np.asarray(x, float), xp[0], xp[-1]), xp, yp)


def scurve(x, Eo, Emax, x50, xwidth):
    with np.errstate(over="ignore"):
        return Eo - Emax / (1 + np.exp((np.asarray(x, float) - x50) / xwidth))


def meanBandPower(psd, frm, to, bins):
    v = psd[:, bandRange(frm, to, bins)]
    v = v[~np.isnan(v)]
    if v.size == 0:
        return np.nan
    with np.errstate(divide="ignore"):
        return float(np.mean(10 * np.log10(v)))


def trimmean(x, percent):
    x = np.sort(x[~np.isnan(x)])
    n = x.size
    if n == 0:
        return np.nan
    k = int(np.floor(n * (percent / 100) / 2 + 0.5))  # MATLAB 'round' (nearest, halves up); see header
    return float(np.mean(x[k:n - k]))


# ---- top level (lines 1-5) --------------------------------------------------------
def openibis(eeg):
    eeg = np.asarray(eeg, float).ravel()
    Fs, stride = FS_REQUIRED, 0.5
    BSRmap, BSR = suppression(eeg, Fs, stride)
    components = logPowerRatios(eeg, Fs, stride, BSRmap)
    return mixer(components, BSR)


def suppression(eeg, Fs, stride):
    N, nStride = nEpochs(eeg, Fs, stride)
    BSRmap = np.zeros(N, dtype=bool)
    for n in range(1, N + 1):
        x = segment(eeg, n + 6.5, 2, nStride)
        BSRmap[n - 1] = np.all(np.abs(x - baseline(x)) <= 5)
    w = int(63 / stride)                              # movmean(BSRmap,[(63/stride)-1,0])
    BSR = np.array([100 * BSRmap[max(0, i - (w - 1)):i + 1].mean() for i in range(N)])
    return BSRmap, BSR


def powerSpectralDensity(x):
    w = signal.windows.blackman(len(x), sym=True)
    f = np.fft.fft(w * (x - baseline(x)))
    return 2 * np.abs(f[:len(x) // 2]) ** 2 / (len(x) * np.sum(w ** 2))


def sawtoothDetector(eeg, nStride):
    saw = np.concatenate((np.zeros(nStride - 5), np.arange(1, 6))).astype(float)
    saw = (saw - saw.mean()) / saw.std()              # std(saw,1): population std
    L = len(saw)
    r = np.arange(len(eeg) - L)                       # 1:(length(eeg)-length(saw))
    v = np.array([np.var(eeg[i:i + L]) for i in r])   # movvar(eeg,[0 L-1],1)
    m = np.column_stack((np.convolve(eeg, saw[::-1], "valid"),
                         np.convolve(eeg, saw, "valid"))) / L
    m = m ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        a = (v > 10) * m[r, 0] / v
        b = (v > 10) * m[r, 1] / v
    both = np.concatenate((a, b))
    both = both[~np.isnan(both)]
    return bool(both.size and both.max() > 0.63)


def logPowerRatios(eeg, Fs, stride, BSRmap):
    N, nStride = nEpochs(eeg, Fs, stride)
    B, A = signal.butter(2, 0.65 / (Fs / 2), "high")
    eegHiPassFiltered = signal.lfilter(B, A, eeg)
    psd = np.full((N, 4 * nStride // 2), np.nan)
    suppressionFilter = piecewise(np.arange(0, 64, 0.5), [0, 3, 6], [0, 0.25, 1]) ** 2
    components = np.full((N, 3), np.nan)
    for n in range(1, N + 1):
        if isNotBurstSuppressed(BSRmap, n, 4):
            psd[n - 1, :] = powerSpectralDensity(segment(eegHiPassFiltered, n + 4, 4, nStride))
            if sawtoothDetector(segment(eeg, n + 4, 4, nStride), nStride):
                psd[n - 1, :] = suppressionFilter * psd[n - 1, :]
        thirtySec = timeRange(30, n, stride) - 1      # to 0-based
        P = psd[thirtySec, :]
        with np.errstate(all="ignore"):
            vhighPowerConc = np.sqrt(np.mean(P[:, bandRange(39.5, 46.5, 0.5)] * P[:, bandRange(40, 47, 0.5)], axis=1))
            wholePowerConc = np.sqrt(np.mean(P[:, bandRange(0.5, 46.5, 0.5)] * P[:, bandRange(1, 47, 0.5)], axis=1))
            mid = 10 * np.log10(P[:, bandRange(11, 20, 0.5)])
            ok = ~np.isnan(mid).all(axis=1)
            midBandPower = prctmean(mid[ok].mean(axis=0) if ok.any() else np.full(mid.shape[1], np.nan), 50, 100)
            components[n - 1, 0] = meanBandPower(P, 30, 47, 0.5) - midBandPower
            components[n - 1, 1] = trimmean(10 * np.log10(vhighPowerConc / wholePowerConc), 50)
            components[n - 1, 2] = meanBandPower(P, 0.5, 4, 0.5) - midBandPower
    return components


def mixer(components, BSR):
    c1, c2, c3 = components[:, 0], components[:, 1], components[:, 2]
    sedationScore = scurve(c1, 104.4, 49.4, -13.9, 5.29)
    generalScore = piecewise(c2, [-60.89, -30], [-40, 43.1])
    generalScore = generalScore + scurve(c2, 61.3, 72.6, -24.0, 3.55) * (c2 >= -30)
    bsrScore = piecewise(BSR, [0, 100], [50, 0])
    generalWeight = piecewise(c3, [0, 5], [0.5, 1]) * (generalScore < sedationScore)
    bsrWeight = piecewise(BSR, [10, 50], [0, 1])
    x = sedationScore * (1 - generalWeight) + generalScore * generalWeight
    y = piecewise(x, [-40, 10, 97, 110], [0, 10, 97, 100]) * (1 - bsrWeight) + bsrScore * bsrWeight
    return y
