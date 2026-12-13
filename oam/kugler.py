# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
kugler.py - OAM rule-based Kugler-type EEG stage (A0 ... F). EXPERIMENTAL.

LABEL: "OAM Kugler-type stage". This is NOT Narcotrend and NOT a validated classifier.
Narcotrend's automated staging is proprietary (multivariate discriminant functions trained
on expert-labelled EEG; Schultz & Schultz, US 6,011,990, priority 1995, now expired). There
is no published open algorithm, so OAM implements Kugler's stage descriptions directly
as transparent rules. The stage list follows US 6,011,990 Table 1 and the OAM
specification section 9: A0 A1 A2 B0 B1 B2 C0 C1 C2 D0 D1 D2 E F.

KUGLER'S STAGE DESCRIPTIONS (as given in US 6,011,990, Table 1 and text)
  A0 alpha, standard variant (awake)        A1 alpha diffusion          A2 alpha low, sparse, slow, low theta
  B0 low theta                              B1 occasional alpha         B2 low-medium theta, very flat
  C0/C1/C2 high theta for ~30% / ~50% / continuously
  D0/D1/D2 delta for up to 30% / 50% / 80% of the time
  E  continuous (high-amplitude) delta      F  periodic slow groups / flat stretches (burst suppression)
  Bands (Kugler convention): delta 0.5-3.5, theta 3.5-7.5, alpha 7.5-12.5, beta 12.5-30 Hz.

HOW OAM APPLIES THEM
  1. Every 0.5 s, the last 2 s of EEG is labelled by its dominant activity using band-limited
     power (periodogram, Hann, linear detrend) within 0.5-30 Hz:
        flat   total rms < flat_rms_uv
        delta  delta >= rel_delta of 0.5-30 Hz power AND delta rms >= delta_rms_uv
        theta  theta >= rel_theta (and not delta); "high" if theta rms >= theta_high_rms_uv
        alpha  alpha >= rel_alpha (and not delta/theta)
        beta   beta  >= rel_beta  (activated, eyes-open or EMG-contaminated)
        mixed  none of these
  2. Over the last 30 s, the fraction of each label is counted, and the stage is the first
     rule that matches:
        F   BSR >= f_bsr_pct (from the burst suppression engine)
        E   delta >= 0.8 ; D2 >= 0.5 ; D1 >= 0.3 ; D0 >= d0_min
        C2  high theta >= 0.8 ; C1 >= 0.5 ; C0 >= 0.3
        A0  alpha + beta >= 0.5 and alpha peak >= 9 Hz (or beta-dominant)
        A1  alpha + beta >= 0.5 and alpha peak < 9 Hz
        A2  alpha >= 0.2 and some theta
        B1  alpha >= 0.1
        B2  flat >= 0.5
        B0  theta >= 0.3
        otherwise "?" (unclassified)
  The 30/50/80 % cut-offs are Kugler's. Every other threshold (THRESHOLDS) is a provisional
  OAM choice, set without labelled data, for the Algorithm Governance Board.

KNOWN HAZARDS
  * Kugler's scheme comes from sleep and anaesthesia EEG read visually, largely posteriorly.
    OAM records frontally. Propofol produces frontal alpha during general anaesthesia; the
    rule order (delta before alpha) is meant to stop alpha-with-delta being read as awake,
    but this is untested.
  * Ketamine, nitrous oxide, dexmedetomidine, children and the elderly change these patterns.
  * EMG and eye movement can mimic beta and delta respectively.
  Needs calibration and validation against expert-labelled EEG before any interpretation.

FIRST SANITY CHECK FAILED (13 Dec 2026, 4 VitalDB cases, against the recorded BIS): awake
frontal EEG (BIS 80-100) was mostly staged D (eye movements read as delta); volatile
anaesthesia at BIS 40-60 was mostly staged A (frontal anaesthetic alpha read as awake);
deep TIVA was mostly D0 or "?". The thresholds were NOT re-tuned on those cases. Until
the rules are rebuilt and validated on expert-labelled frontal EEG, every result has
valid=False unless the stager is created with experimental=True (research use only).
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import numpy as np

FS = 128
STRIDE = 64
EPOCH = 2 * FS
KUGLER_BANDS = {"delta": (0.5, 3.5), "theta": (3.5, 7.5), "alpha": (7.5, 12.5), "beta": (12.5, 30.0)}
STAGES = ("A0", "A1", "A2", "B0", "B1", "B2", "C0", "C1", "C2", "D0", "D1", "D2", "E", "F")

THRESHOLDS = dict(
    flat_rms_uv=5.0, rel_delta=0.6, delta_rms_uv=15.0, rel_theta=0.35, theta_high_rms_uv=8.0,
    rel_alpha=0.35, rel_beta=0.4, window_s=30.0, f_bsr_pct=5.0, d0_min=0.1,
)


@dataclass
class KuglerResult:
    t_data_end_s: float
    stage: str
    fractions: dict = field(default_factory=dict)
    alpha_peak_hz: float = float("nan")
    valid: bool = True


class KuglerStager:
    """Streaming OAM Kugler-type staging for one derivation. Feed 128 Hz uV samples."""

    def __init__(self, thresholds=None, experimental=False):
        self.th = dict(THRESHOLDS, **(thresholds or {}))
        self.experimental = experimental
        self._labels = deque(maxlen=int(self.th["window_s"] * FS / STRIDE))
        self._apeak = deque(maxlen=self._labels.maxlen)
        self._buf = np.zeros(0)
        self._total = 0
        self._next = EPOCH
        self._bsr = 0.0
        self._w = np.hanning(EPOCH)
        self._f = np.fft.rfftfreq(EPOCH, 1.0 / FS)
        self._t = np.arange(EPOCH)

    def set_bsr(self, bsr_pct):
        self._bsr = float(bsr_pct) if np.isfinite(bsr_pct) else 0.0

    def label_epoch(self, x):
        """Dominant-activity label of one 2 s epoch, and its alpha peak frequency."""
        th = self.th
        x = x - np.polyval(np.polyfit(self._t, x, 1), self._t)
        p = np.abs(np.fft.rfft(x * self._w)) ** 2
        p *= 2.0 / (FS * np.sum(self._w ** 2))
        df = self._f[1] - self._f[0]
        bp = {b: np.sum(p[(self._f >= lo) & (self._f < hi)]) * df for b, (lo, hi) in KUGLER_BANDS.items()}
        tot = sum(bp.values())
        am = (self._f >= 7.5) & (self._f < 12.5)
        apeak = float(self._f[am][np.argmax(p[am])])
        if np.sqrt(tot) < th["flat_rms_uv"]:
            return "flat", apeak
        rel = {b: v / tot for b, v in bp.items()}
        if rel["delta"] >= th["rel_delta"] and np.sqrt(bp["delta"]) >= th["delta_rms_uv"]:
            return "delta", apeak
        if rel["theta"] >= th["rel_theta"]:
            return ("theta_high" if np.sqrt(bp["theta"]) >= th["theta_high_rms_uv"] else "theta_low"), apeak
        if rel["alpha"] >= th["rel_alpha"]:
            return "alpha", apeak
        if rel["beta"] >= th["rel_beta"]:
            return "beta", apeak
        return "mixed", apeak

    def stage(self):
        th = self.th
        n = len(self._labels)
        c = Counter(self._labels)
        fr = {k: c[k] / n for k in ("flat", "delta", "theta_high", "theta_low", "alpha", "beta", "mixed")}
        alpha_ep = [a for a, l in zip(self._apeak, self._labels) if l == "alpha"]
        apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
        theta = fr["theta_high"] + fr["theta_low"]
        if self._bsr >= th["f_bsr_pct"]:
            s = "F"
        elif fr["delta"] >= 0.8:
            s = "E"
        elif fr["delta"] >= 0.5:
            s = "D2"
        elif fr["delta"] >= 0.3:
            s = "D1"
        elif fr["delta"] >= th["d0_min"]:
            s = "D0"
        elif fr["theta_high"] >= 0.8:
            s = "C2"
        elif fr["theta_high"] >= 0.5:
            s = "C1"
        elif fr["theta_high"] >= 0.3:
            s = "C0"
        elif fr["alpha"] + fr["beta"] >= 0.5:
            s = "A1" if (fr["alpha"] >= fr["beta"] and np.isfinite(apk) and apk < 9.0) else "A0"
        elif fr["alpha"] >= 0.2 and theta > 0:
            s = "A2"
        elif fr["alpha"] >= 0.1:
            s = "B1"
        elif fr["flat"] >= 0.5:
            s = "B2"
        elif theta >= 0.3:
            s = "B0"
        else:
            s = "?"
        return s, fr, apk

    def push(self, samples):
        """Returns a list of KuglerResult, one per 0.5 s once 2 s of data have arrived.
        valid is False until the 30 s window is full, and always unless experimental=True."""
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        self._buf = np.concatenate((self._buf, x))[-(EPOCH + 4 * STRIDE + x.size):]
        self._total += x.size
        out = []
        while self._total >= self._next:
            back = self._total - self._next
            seg = self._buf[len(self._buf) - back - EPOCH:len(self._buf) - back]
            lab, apk = self.label_epoch(seg)
            self._labels.append(lab)
            self._apeak.append(apk)
            s, fr, apk_med = self.stage()
            full = len(self._labels) == self._labels.maxlen
            out.append(KuglerResult(self._next / FS, s, fr, apk_med, valid=full and self.experimental))
            self._next += STRIDE
        return out
