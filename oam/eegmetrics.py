# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
eegmetrics.py - spectral measures and the OAM signal quality index (SQI), streaming.

OUTPUTS, every 0.5 s (one row per OpenIBIS-R stride), from 128 Hz EEG in uV:
  * Band power, absolute (dB re 1 uV^2) and relative (% of 0.25-47 Hz power):
        slow 0.1-1, delta 1-4, theta 4-8, alpha 8-12, beta 12-30, gamma 30-47 Hz
    Bands are half-open [lo, hi); with 0.25 Hz resolution "slow" is the 0.25-0.75 Hz bins.
  * SEF90 and SEF95 over 0.5-30 Hz. 30 Hz is the BIS monitor's SEF ceiling (Connor's
    disassembly found its SEF routine returns 30 Hz for an isoelectric EEG); here an
    isoelectric or near-flat epoch gives NaN instead of a spurious value.
  * Alpha/delta ratio (alpha power / delta power, linear, and in dB).
  * OAM SQI, 0-100 (below).
  * BSR from OpenBSR (oam.openbsr), filled in by the pipeline (latest value at each step).
  Plus EmgMeter: EMG power, 70-110 Hz, from the board-rate signal (needs fs >= 250 Hz),
  the band the BIS monitor documents for its EMG bar.

SPECTRUM. Welch estimate over the most recent 8 s: 4 s Hann segments, 50% overlap, linear
detrend per segment, one-sided PSD in uV^2/Hz, 0.25 Hz bins; band power = sum of PSD x
0.25 Hz. Separate from OpenIBIS-R's own 2 s Blackman epochs, which are high-pass filtered at
0.65 Hz and so cannot show the slow band. The 8 s window means these measures lag a step
change by about 4 s.

OAM SQI (an OAM definition; NOT comparable with the BIS monitor's proprietary SQI).
  Each 0.5 s step looks at the last 1 s of EEG and flags:
    clip      any |x| >= clip_uv (default 500 uV, as the pipeline's amplitude limit)
    flat      peak-to-peak < flat_uv (0.5 uV): a dead or disconnected lead. Real burst
              suppression is not this flat (it is judged against +/-5 uV), so it isn't flagged.
    spike     largest sample-to-sample step > step_uv (100 uV in 1/128 s): movement/electrode pop
    mains     power within 1 Hz of 50 or 60 Hz exceeds 0.5-47 Hz power (128 Hz data reach 64 Hz)
    emg       EMG power (from EmgMeter, if available) > emg_db_max (provisional: 15 dB re
              1 uV^2, about 5.6 uV rms in 70-110 Hz; to be calibrated on real recordings)
    gap       packet loss reported by the pipeline (mark_gap)
  SQI = 100 x (fraction of clean steps in the last 60 s) x impedance factor.
  Impedance factor (electrode impedance from the last check, kOhm, worst electrode):
    1.0 at <= 10 kOhm, falling linearly to 0.5 at 50 kOhm, 0 above 200 kOhm (lead off);
    1.0 if impedance has never been measured (reported separately as impedance_known=False).
  The OpenBCI Cyton measures impedance by injecting a lead-off current, which disturbs
  the EEG, so impedance is checked between recordings or in a check mode, not continuously.
  All thresholds are provisional OAM choices for the Algorithm Governance Board.

All outputs are research measures, not validated, not for clinical decisions.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np

FS = 128
STRIDE = 64                                   # 0.5 s, as OpenIBIS-R
BANDS = {"slow": (0.1, 1.0), "delta": (1.0, 4.0), "theta": (4.0, 8.0),
         "alpha": (8.0, 12.0), "beta": (12.0, 30.0), "gamma": (30.0, 47.0)}
TOTAL_BAND = (0.25, 47.0)
SEF_BAND = (0.5, 30.0)
FLOOR = 1e-12

THRESHOLDS = dict(
    clip_uv=500.0, flat_uv=0.5, step_uv=100.0, mains_ratio=1.0, emg_db_max=15.0,
    sqi_window_s=60.0, imp_good_kohm=10.0, imp_half_kohm=50.0, imp_off_kohm=200.0,
    sef_min_power_uv2=1.0,      # below this total 0.5-30 Hz power (about 1 uV rms) SEF is NaN
)


def welch_psd(x, fs=FS, seg_s=4.0):
    """Welch PSD (uV^2/Hz) of x: Hann, 50% overlap, linear detrend. Returns (f, psd)."""
    n = int(seg_s * fs)
    step = n // 2
    w = np.hanning(n)
    norm = fs * np.sum(w ** 2)
    t = np.arange(n)
    A = np.vstack([t, np.ones(n)]).T
    acc, k = None, 0
    for s in range(0, x.size - n + 1, step):
        seg = x[s:s + n]
        coef, *_ = np.linalg.lstsq(A, seg, rcond=None)
        F = np.fft.rfft((seg - A @ coef) * w)
        p = np.abs(F) ** 2 / norm
        p[1:-1] *= 2.0
        acc = p if acc is None else acc + p
        k += 1
    return np.fft.rfftfreq(n, 1.0 / fs), acc / k


def band_power(f, psd, lo, hi):
    df = f[1] - f[0]
    m = (f >= lo) & (f < hi)
    return float(np.sum(psd[m]) * df)


def spectral_edge(f, psd, pct, lo=SEF_BAND[0], hi=SEF_BAND[1], min_power=None):
    """Frequency below which pct % of the lo-hi power lies, linearly interpolated within the bin."""
    m = (f >= lo) & (f <= hi)
    ff, pp = f[m], psd[m]
    tot = pp.sum()
    if min_power is not None and tot * (f[1] - f[0]) < min_power:
        return float("nan")
    if tot <= 0:
        return float("nan")
    c = np.cumsum(pp) / tot
    i = int(np.searchsorted(c, pct / 100.0))
    if i == 0:
        return float(ff[0])
    frac = (pct / 100.0 - c[i - 1]) / (c[i] - c[i - 1])
    return float(ff[i - 1] + frac * (ff[i] - ff[i - 1]))


@dataclass
class MetricsResult:
    epoch: int
    t_data_end_s: float
    valid: bool
    sef90: float = float("nan")
    sef95: float = float("nan")
    abs_db: dict = field(default_factory=dict)
    rel_pct: dict = field(default_factory=dict)
    total_db: float = float("nan")
    adr: float = float("nan")
    adr_db: float = float("nan")
    flags: dict = field(default_factory=dict)
    sqi: float = float("nan")
    impedance_kohm: float = float("nan")
    impedance_known: bool = False
    emg_db: float = float("nan")
    bsr: float = float("nan")              # OpenBSR (Connor 2025), latest value, %
    bsr_suppressed: float = float("nan")   # 1 if OpenBSR's latest 0.5 s epoch was suppressed

    def row(self):
        r = dict(epoch=self.epoch, t_data_end_s=self.t_data_end_s, valid=float(self.valid),
                 sef90=self.sef90, sef95=self.sef95, total_db=self.total_db, adr=self.adr,
                 adr_db=self.adr_db, sqi=self.sqi, impedance_kohm=self.impedance_kohm,
                 emg_db=self.emg_db, bsr=self.bsr, bsr_suppressed=self.bsr_suppressed)
        for b in BANDS:
            r[f"{b}_db"] = self.abs_db.get(b, float("nan"))
            r[f"{b}_pct"] = self.rel_pct.get(b, float("nan"))
        for k in ("clip", "flat", "spike", "mains", "emg", "gap"):
            r[f"flag_{k}"] = float(self.flags.get(k, False))
        return r


ROW_COLS = list(MetricsResult(0, 0.0, False).row())


class EegMetrics:
    """Streaming spectral measures and SQI for one derivation (128 Hz, uV)."""

    def __init__(self, window_s=8.0, thresholds=None):
        self.th = dict(THRESHOLDS, **(thresholds or {}))
        self.nwin = int(window_s * FS)
        self._buf = np.zeros(0)
        self._off = 0
        self._total = 0
        self._next = self.nwin             # absolute end sample of the next output
        self._epoch = 0
        n_sqi = int(self.th["sqi_window_s"] * FS / STRIDE)
        self._clean = deque(maxlen=n_sqi)
        self._gap_until = 0
        self._emg_db = float("nan")
        self._imp = None

    # -- inputs from the pipeline -------------------------------------------------------------
    def mark_gap(self, seconds):
        """Packet loss or another pipeline fault: flag steps as 'gap' for `seconds`."""
        self._gap_until = max(self._gap_until, self._total + int(seconds * FS))

    def set_emg(self, emg_db):
        self._emg_db = float(emg_db)

    def set_impedance(self, kohm):
        """Worst-electrode impedance from the latest check (kOhm), or None if unknown."""
        self._imp = None if kohm is None else float(kohm)

    def impedance_factor(self):
        if self._imp is None:
            return 1.0
        z, th = self._imp, self.th
        if z > th["imp_off_kohm"]:
            return 0.0
        return float(np.interp(z, [th["imp_good_kohm"], th["imp_half_kohm"]], [1.0, 0.5]))

    # -- per-step calculation -----------------------------------------------------------------
    def _flags(self, last1s, f, psd, end):
        th = self.th
        fl = dict(
            clip=bool(np.max(np.abs(last1s)) >= th["clip_uv"]),
            flat=bool(np.ptp(last1s) < th["flat_uv"]),
            spike=bool(np.max(np.abs(np.diff(last1s))) > th["step_uv"]),
            gap=bool(end <= self._gap_until),
            emg=bool(np.isfinite(self._emg_db) and self._emg_db > th["emg_db_max"]),
        )
        mains = band_power(f, psd, 49, 51.25) + band_power(f, psd, 59, 61.25)
        fl["mains"] = bool(mains > th["mains_ratio"] * band_power(f, psd, 0.5, 47.0))
        return fl

    def _compute(self, x, end):
        f, psd = welch_psd(x)
        tot = band_power(f, psd, *TOTAL_BAND)
        r = MetricsResult(epoch=self._epoch, t_data_end_s=end / FS, valid=True)
        for b, (lo, hi) in BANDS.items():
            p = band_power(f, psd, lo, hi)
            r.abs_db[b] = 10 * np.log10(max(p, FLOOR))
            r.rel_pct[b] = 100 * p / tot if tot > 0 else float("nan")
        r.total_db = 10 * np.log10(max(tot, FLOOR))
        mp = self.th["sef_min_power_uv2"]
        r.sef90 = spectral_edge(f, psd, 90, min_power=mp)
        r.sef95 = spectral_edge(f, psd, 95, min_power=mp)
        pa, pd = band_power(f, psd, *BANDS["alpha"]), band_power(f, psd, *BANDS["delta"])
        if pd > 0 and pa > 0:
            r.adr, r.adr_db = pa / pd, 10 * np.log10(pa / pd)
        r.flags = self._flags(x[-FS:], f, psd, end)
        clean = not any(r.flags.values())
        self._clean.append(clean)
        r.sqi = 100.0 * float(np.mean(self._clean)) * self.impedance_factor()
        r.impedance_known = self._imp is not None
        r.impedance_kohm = self._imp if self._imp is not None else float("nan")
        r.emg_db = self._emg_db
        # spectral measures from a window containing artefact are not reported
        if r.flags["clip"] or r.flags["flat"] or r.flags["gap"]:
            r.valid = False
        return r

    def push(self, samples):
        """Feed 128 Hz uV samples. Returns a list of MetricsResult, one per completed 0.5 s step."""
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        self._buf = np.concatenate((self._buf, x))
        self._total += x.size
        out = []
        while self._total >= self._next:
            i = self._next - self._off
            out.append(self._compute(self._buf[i - self.nwin:i], self._next))
            self._epoch += 1
            self._next += STRIDE
        keep_from = self._next - self.nwin
        if keep_from - self._off > 8192:
            self._buf = self._buf[keep_from - self._off:]
            self._off = keep_from
        return out


class EmgMeter:
    """EMG power, 70-110 Hz, from the board-rate signal (uV). Needs fs >= 250 Hz.

    Power is from a 1 s Hann-windowed periodogram, updated every 0.5 s, in dB re 1 uV^2.
    The BIS monitor documents 70-110 Hz for its EMG measure; this is an OAM implementation.
    """

    def __init__(self, fs, lo=70.0, hi=110.0):
        self.fs = int(fs)
        self.ok = fs >= 2.2 * hi
        self.lo, self.hi = lo, hi
        self.n = self.fs
        self.hop = self.fs // 2
        self._buf = np.zeros(0)
        self._off = 0
        self._total = 0
        self._next = self.n
        self.latest_db = float("nan")

    def push(self, samples):
        """Returns a list of (t_end_s, emg_db). Empty if the sample rate is too low."""
        if not self.ok:
            return []
        x = np.asarray(samples, float).ravel()
        self._buf = np.concatenate((self._buf, x))
        self._total += x.size
        out = []
        while self._total >= self._next:
            i = self._next - self._off
            seg = self._buf[i - self.n:i]
            w = np.hanning(self.n)
            F = np.fft.rfft((seg - seg.mean()) * w)
            p = 2 * np.abs(F) ** 2 / (self.fs * np.sum(w ** 2))
            f = np.fft.rfftfreq(self.n, 1.0 / self.fs)
            m = (f >= self.lo) & (f < self.hi)
            self.latest_db = 10 * np.log10(max(np.sum(p[m]) * (f[1] - f[0]), FLOOR))
            out.append((self._next / self.fs, self.latest_db))
            self._next += self.hop
        keep_from = self._next - self.n
        if keep_from - self._off > 4 * self.n:
            self._buf = self._buf[keep_from - self._off:]
            self._off = keep_from
        return out
