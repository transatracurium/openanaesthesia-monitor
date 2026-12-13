# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
openibis.py - streaming, incremental implementation of the *openibis* algorithm.

PROVENANCE
    Algorithm: Connor CW. Open Reimplementation of the BIS Algorithms for Depth of
    Anesthesia. Anesth Analg 2022;135:855-64 (MATLAB listing in the paper's Table).
    This module and oam.openibis_reference are independent Python translations of that
    printed listing. Check the licence/permissions attached to the author's own released
    code before redistributing, and cite the paper in anything derived from this file.

WHAT THIS IS - AND IS NOT
    * openibis APPROXIMATES the BIS A-2000 (paper: r = 0.94, Bland-Altman 2.62 +/- 12.0
      against native BIS). It is not BIS, not clinically validated, not a medical device.
    * Algorithm assumptions (from the paper): input is ARTEFACT-FREE EEG in microvolts
      sampled at exactly 128 Hz; artefact handling belongs to the hardware/acquisition
      layer (see oam.pipeline for OAM's provisional policy).
    * The first 120 s are discarded as filter/buffer run-in in the paper; `valid` is False
      until then.

DESIGN
    Same arithmetic as oam.openibis_reference (tested to agree), but incremental: one
    0.5 s hop costs one 256-point FFT plus small window statistics, so it runs in real
    time on a Raspberry Pi. Every intermediate is returned (EpochResult) so that nothing
    is hidden from the display, in keeping with OAM's explainability requirement.

TIMING
    Epoch n (1-based) needs samples up to index 64n+544 (the 1 s burst-suppression
    segment ends there; the 2 s spectral epoch ends 0.25 s earlier). Results for epoch n
    are emitted as soon as that sample arrives: t_data_end_s = (64n+544)/128. The 30 s and
    63 s averaging windows dominate the effective lag of the score.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, asdict

import numpy as np
from scipy import signal

FS = 128
N_STRIDE = 64                 # 0.5 s
EPOCH_LEN = 4 * N_STRIDE      # 2 s = 256 samples
N_BINS = EPOCH_LEN // 2       # 128 bins, 0-63.5 Hz, 0.5 Hz resolution
BSR_ROWS = 126                # 63 s / 0.5 s
WIN30_ROWS = 60               # 30 s / 0.5 s
LATENCY_SAMPLES = 544         # data needed beyond 64n for epoch n
WARMUP_S = 120.0

_HP_B, _HP_A = signal.butter(2, 0.65 / (FS / 2), "high")
_BLACKMAN = signal.windows.blackman(EPOCH_LEN, sym=True)
_PSD_NORM = EPOCH_LEN * np.sum(_BLACKMAN ** 2)


def band_range(lo, hi, res=0.5):
    return np.arange(int(round(lo / res)), int(round(hi / res)) + 1)


def _bound(x, lo, hi):
    return np.fmin(np.fmax(x, lo), hi)          # NaN-ignoring (MATLAB min/max semantics)


def piecewise(x, xp, yp):
    xp = np.asarray(xp, float)
    return np.interp(_bound(np.asarray(x, float), xp[0], xp[-1]), xp, yp)


def scurve(x, e0, emax, x50, xwidth):
    with np.errstate(over="ignore"):
        return e0 - emax / (1 + np.exp((np.asarray(x, float) - x50) / xwidth))


_SUPP_FILTER = piecewise(np.arange(0, 64, 0.5), [0, 3, 6], [0, 0.25, 1]) ** 2
_SAW = np.concatenate((np.zeros(N_STRIDE - 5), np.arange(1, 6))).astype(float)
_SAW = (_SAW - _SAW.mean()) / _SAW.std()
_B = {k: band_range(*v) for k, v in dict(
    vh_a=(39.5, 46.5), vh_b=(40, 47), wh_a=(0.5, 46.5), wh_b=(1, 47),
    mid=(11, 20), high=(30, 47), low=(0.5, 4)).items()}


def _detrend(x):
    return signal.detrend(x, axis=-1, type="linear")


def _sawtooth(x) -> bool:
    L = _SAW.size
    r = x.size - L
    win = np.lib.stride_tricks.sliding_window_view(x, L)[:r]
    v = win.var(axis=1)
    m1 = (np.correlate(x, _SAW, "valid")[:r] / L) ** 2
    m2 = (np.correlate(x, _SAW[::-1], "valid")[:r] / L) ** 2
    ok = v > 10
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(ok, np.maximum(m1, m2) / v, 0.0)
    return bool(s.max() > 0.63)


def _prctmean_50_100(x):
    x = x[~np.isnan(x)]
    return np.nan if x.size == 0 else float(x[x >= np.median(x)].mean())


def _trimmean_50(x):
    x = np.sort(x[~np.isnan(x)])
    n = x.size
    if n == 0:
        return np.nan
    k = int(np.floor(n * 0.25 + 0.5))           # MATLAB trimmean 'round': nearest, halves up (checked vs Octave run of Connor's code, 12 Dec 2026)
    return float(x[k:n - k].mean()) if n - 2 * k > 0 else np.nan     # n = 2 trims everything: NaN, as MATLAB


def mix(c1, c2, c3, bsr):
    """The paper's mixer (listing lines 45-53). Scalars or arrays. Returns a dict."""
    sed = scurve(c1, 104.4, 49.4, -13.9, 5.29)
    gen = piecewise(c2, [-60.89, -30], [-40, 43.1])
    gen = gen + scurve(c2, 61.3, 72.6, -24.0, 3.55) * (np.asarray(c2) >= -30)
    bsr_score = piecewise(bsr, [0, 100], [50, 0])
    gen_w = piecewise(c3, [0, 5], [0.5, 1]) * (gen < sed)
    bsr_w = piecewise(bsr, [10, 50], [0, 1])
    x = sed * (1 - gen_w) + gen * gen_w
    y = piecewise(x, [-40, 10, 97, 110], [0, 10, 97, 100]) * (1 - bsr_w) + bsr_score * bsr_w
    return dict(depth=y, mixed=x, sedation_score=sed, general_score=gen,
                bsr_score=bsr_score, general_weight=gen_w, bsr_weight=bsr_w)


@dataclass
class EpochResult:
    epoch: int
    t_data_end_s: float
    depth: float
    bsr: float
    c_sedation_db: float          # component 1: high(30-47) - mid(11-20) band power, dB
    c_general_db: float           # component 2: very-high power concentration, dB
    c_lowmid_db: float            # component 3: low(0.5-4) - mid band power, dB
    sedation_score: float
    general_score: float
    bsr_score: float
    general_weight: float
    bsr_weight: float
    mixed_score: float
    epoch_suppressed: bool        # this epoch's 1 s segment stayed within +/-5 uV
    psd_available: bool           # False if burst-suppressed recently (psd row is NaN)
    sawtooth: bool                # K-complex detector fired (low frequencies attenuated)
    n_window_epochs: int          # epochs contributing to the 30 s statistics
    valid: bool                   # past warm-up and finite
    psd: np.ndarray = field(repr=False, default=None)   # 128 bins, uV^2 (NaN if unavailable)

    def row(self):
        d = asdict(self)
        d.pop("psd")
        return d


class OpenIBIS:
    """Feed 128 Hz uV samples with push(); get a list of EpochResult (one per 0.5 s)."""

    def __init__(self, warmup_s: float = WARMUP_S):
        self._warm = int(warmup_s * FS)
        self._raw = np.zeros(0)
        self._hp = np.zeros(0)
        self._off = 0                      # absolute index of _raw[0]
        self._total = 0
        self._zi = np.zeros(max(len(_HP_A), len(_HP_B)) - 1)
        self._n = 0
        self._bsrmap = deque(maxlen=BSR_ROWS)
        self._psd = deque(maxlen=WIN30_ROWS)
        self.invalid_until = 0             # absolute sample index; set by invalidate()

    @property
    def samples_received(self):
        return self._total

    def invalidate(self, seconds: float):
        """Flag outputs invalid until `seconds` after the newest sample (after gaps/artefact)."""
        self.invalid_until = max(self.invalid_until, self._total + int(seconds * FS))

    def push(self, samples):
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        hp, self._zi = signal.lfilter(_HP_B, _HP_A, x, zi=self._zi)   # causal, as MATLAB filter
        self._raw = np.concatenate((self._raw, x))
        self._hp = np.concatenate((self._hp, hp))
        self._total += x.size
        out = []
        while self._total >= N_STRIDE * (self._n + 1) + LATENCY_SAMPLES:
            out.append(self._epoch(self._n + 1))
            self._n += 1
        keep_from = N_STRIDE * (self._n + 1) + 256        # earliest sample still needed
        drop = keep_from - self._off
        if drop > 4096:                                   # trim occasionally
            self._raw, self._hp, self._off = self._raw[drop:], self._hp[drop:], keep_from
        return out

    # -- one epoch ---------------------------------------------------------------
    def _slice(self, arr, start, n):
        i = start - self._off
        return arr[i:i + n]

    def _epoch(self, n: int) -> EpochResult:
        seg1s = self._slice(self._raw, N_STRIDE * n + 416, 2 * N_STRIDE)        # segment(eeg,n+6.5,2)
        suppressed = bool(np.all(np.abs(_detrend(seg1s)) <= 5))
        self._bsrmap.append(suppressed)
        bsr = 100.0 * float(np.mean(self._bsrmap))

        psd_row = np.full(N_BINS, np.nan)
        saw = False
        last4 = list(self._bsrmap)[-4:]
        if n >= 4 and not any(last4):
            st = N_STRIDE * (n + 4)                                              # segment(.,n+4,4)
            ep_hp = self._slice(self._hp, st, EPOCH_LEN)
            f = np.fft.fft(_BLACKMAN * _detrend(ep_hp))[:N_BINS]
            psd_row = 2 * np.abs(f) ** 2 / _PSD_NORM
            if _sawtooth(self._slice(self._raw, st, EPOCH_LEN)):
                saw = True
                psd_row = psd_row * _SUPP_FILTER
        self._psd.append(psd_row)

        W = np.array(self._psd)
        W = W[~np.isnan(W[:, 0])]
        nwin = W.shape[0]
        if nwin:
            with np.errstate(all="ignore"):
                vh = np.sqrt(np.mean(W[:, _B["vh_a"]] * W[:, _B["vh_b"]], axis=1))
                wh = np.sqrt(np.mean(W[:, _B["wh_a"]] * W[:, _B["wh_b"]], axis=1))
                mid = _prctmean_50_100((10 * np.log10(W[:, _B["mid"]])).mean(axis=0))
                c1 = float((10 * np.log10(W[:, _B["high"]])).mean() - mid)
                c2 = _trimmean_50(10 * np.log10(vh / wh))
                c3 = float((10 * np.log10(W[:, _B["low"]])).mean() - mid)
        else:
            c1 = c2 = c3 = np.nan
        with np.errstate(all="ignore"):
            m = mix(np.array([c1]), np.array([c2]), np.array([c3]), np.array([bsr]))
        t_end = (N_STRIDE * n + LATENCY_SAMPLES) / FS
        depth = float(m["depth"][0])
        end_abs = N_STRIDE * n + LATENCY_SAMPLES
        valid = bool(np.isfinite(depth) and end_abs >= self._warm and end_abs >= self.invalid_until)
        return EpochResult(
            epoch=n, t_data_end_s=t_end, depth=depth, bsr=bsr,
            c_sedation_db=c1, c_general_db=c2, c_lowmid_db=c3,
            sedation_score=float(m["sedation_score"][0]), general_score=float(m["general_score"][0]),
            bsr_score=float(m["bsr_score"][0]), general_weight=float(m["general_weight"][0]),
            bsr_weight=float(m["bsr_weight"][0]), mixed_score=float(m["mixed"][0]),
            epoch_suppressed=suppressed, psd_available=bool(not np.isnan(psd_row[0])),
            sawtooth=saw, n_window_epochs=nwin, valid=valid, psd=psd_row)


def compute(eeg) -> dict:
    """Offline convenience: whole record -> dict of arrays, truncated to the paper's
    N = floor((len-128)/64) - 10 epochs so it is directly comparable with the reference."""
    eeg = np.asarray(eeg, float).ravel()
    eng = OpenIBIS(warmup_s=0)
    rows = eng.push(eeg)
    N = int(np.floor((len(eeg) - FS) / N_STRIDE)) - 10
    rows = rows[:max(N, 0)]
    keys = [k for k in rows[0].row()] if rows else []
    return {k: np.array([r.row()[k] for r in rows]) for k in keys}


def openibis(eeg):
    """Equivalent of the paper's openibis(eeg): one score per 0.5 s epoch."""
    return compute(eeg).get("depth", np.zeros(0))
