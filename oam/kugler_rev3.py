# FROZEN COPY of oam/kugler.py at commit 7dd67e7 (Kugler revision 3), byte-for-byte below this
# header. Used only through oam/kugler_research.py, the research display chosen by the project
# lead on 16 Dec 2026. Do not edit: the pre-registered Narcotrend-equivalent test loaded this
# code from git at 7dd67e7 (docs/validation/kugler_narcotrend_equivalent_results.md).

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
kugler.py - OAM rule-based Kugler-type EEG stage (A0 ... F).

OAM's PRIMARY depth-of-anaesthesia output (decision: A. Humphreys, 13 Dec 2026); OpenIBIS-R
is secondary. Enabled by default. Research use only: NOT validated (see revision 2 below).

LABEL: "OAM Kugler-type stage". This is NOT Narcotrend and NOT a validated classifier.
Narcotrend's automated staging is proprietary (multivariate discriminant functions trained
on expert-labelled EEG; Schultz & Schultz, US 6,011,990, priority 1995, now expired). There
is no published open algorithm, so OAM implements Kugler's stage descriptions directly
as transparent rules. The stage list follows US 6,011,990 Table 1 and the OAM
specification section 9: A0 A1 A2 B0 B1 B2 C0 C1 C2 D0 D1 D2 E F.

KUGLER'S STAGE DESCRIPTIONS - transcribed from Kugler's own comparative table ("Vergleichende
Uebersicht ueber die EEG-Stadien des Schlafes", Abb. 42, chapter "Aenderung des Bewusstseins",
p. 55; page supplied by A. Humphreys 13 Dec 2026; probably Kugler J, Elektroenzephalographie
in Klinik und Praxis, Thieme - edition and year TO CONFIRM). Leading EEG feature / reaction:
  A0 Wachheit       alpha occipital, normal variant          / visual blocking reaction (VBR)
  A1 Subvigilanz    alpha diffusion (spread forwards)        / VBR reduced
  A2                alpha low, sparse, slow; theta low       / VBR paradoxical
  B0 Schlaefrigkeit theta low, alpha occasional              / VBR absent
  B1                theta low to medium                      / low vertex waves
  B2                theta medium-high, sigma (spindles) sparse / high vertex waves
  C0/C1/C2 leichter Schlaf   theta high 30% / 50% of the time / high, slow, continuous   / K-complexes
  D0/D1/D2 mittlerer Schlaf  delta up to 30% / 50% / 80% of the time / broad K-complexes, delta activation
  E  tiefer Schlaf  delta continuous                         / none
  F  Narkose, Koma  periodic slow groups / low-voltage stretches (burst suppression) / none
  R&K equivalents in the same table (approximate; the W/1 boundary falls within A1-A2):
  W ~ A0-A1; stage 1 ~ A2-B2; 2 = C; 3 = D; 4 = E.
  Corrections against the earlier (patent-derived) list: slow alpha is A2, not A1; B1 is
  low-medium theta, not "occasional alpha"; B2 is medium-high theta with spindles, NOT "very
  flat". A1 (alpha diffusion) is a topographic finding that one frontal channel cannot see,
  so OAM never assigns A1. The "reaction" column needs stimuli or wave morphology (vertex
  waves, K-complexes) and is not used.
  Bands (Kugler convention): delta 0.5-3.5, theta 3.5-7.5, alpha 7.5-12.5, beta 12.5-30 Hz.
  OAM also uses sigma 12-15 Hz (spindles) and 30-47 Hz (EMG/arousal).

REVISION 3 (13 Dec 2026; docs/validation/kugler_rev3_prereg.md) - after playback showed quiet,
awake, pre-induction EEG staged D1-E: EMG gate 1.5 -> 1.2 uV; a delta epoch with alpha < 5 % and
0.5-3.5 Hz kurtosis > 0.5 over 10 s is labelled "eye", not delta; if beta + eye >= 50 % of the
window the stage is A0 before any delta rule. Pre-registered test on 60 fresh VitalDB cases:
awake results staged D1-E fell from 30.2 % (rev 2) to 5.01 % - just over the 5 % criterion, so
the test was FAILED as specified; maintenance results staged A0 4.1 %. Not cleared for display
to clinicians as the primary output. Does not address awake patients under neuromuscular block.

HOW OAM APPLIES THEM (revision 2, 13 Dec 2026; revision 3 changes listed above)
  1. Every 0.5 s, the last 2 s of EEG is labelled (periodogram, Hann, linear detrend):
        flat   0.5-30 Hz rms < flat_rms_uv
        beta   30-47 Hz rms >= gamma_uv OR 15-30 Hz >= rel_beta of 0.5-30 Hz power
               (15 Hz, not 12.5, so that sleep/anaesthetic spindles are not read as arousal).
               OAM ADDITION, not Kugler: an arousal/EMG gate, applied BEFORE delta, so that
               eye movements in the awake frontal EEG are not read as delta.
        delta  delta >= rel_delta AND delta rms >= delta_rms_uv
        theta  theta >= rel_theta; graded low / mid / high by theta rms
               (theta_mid_uv, theta_high_uv) for Kugler's niedrig / mittelhoch / hoch
        alpha  alpha >= rel_alpha
        mixed  none of these
     A spindle flag is set when 12-15 Hz rms >= sigma_uv.
  2. Over the last 30 s, the fraction of each label is counted; first matching rule wins:
        F   BSR >= f_bsr_pct (OpenBSR)
        E   delta >= 0.8 ; D2 >= 0.5 ; D1 >= 0.3 ; D0 >= d0_min
        C2  high theta >= 0.8 ; C1 >= 0.5 ; C0 >= 0.3
        A0  beta + alpha >= 0.5, unless alpha dominates with median alpha peak < 9 Hz -> A2
        A2  alpha >= 0.2 and some theta
        B2  mid+high theta >= 0.3 with any high theta or spindles >= 0.1
        B1  mid+high theta >= 0.3, or low theta >= 0.3 without alpha
        B0  low theta >= 0.3 with occasional alpha
        otherwise "?" (unclassified; includes low-voltage EEG that is not burst suppression)
  The 30/50/80 % cut-offs are Kugler's. Every other threshold (THRESHOLDS) is a provisional
  OAM choice for the Algorithm Governance Board.

KNOWN HAZARDS
  * Kugler's scheme comes from sleep and anaesthesia EEG read visually, largely posteriorly.
    OAM records frontally; A0/A1 depend on occipital alpha and its topography.
  * On frontal EEG delta carries most of the power in almost every state, awake included
    (eye movements), and theta is never the dominant band. Kugler's visual "delta x% of the
    time" therefore had to be operationalised with amplitude as well as relative power.
  * Propofol and volatile agents produce frontal alpha during general anaesthesia.
  * Ketamine, nitrous oxide, dexmedetomidine, children and the elderly change these patterns.
  Needs calibration and validation against expert-labelled EEG before any interpretation.

FIRST SANITY CHECK FAILED (13 Dec 2026, 4 VitalDB cases, against the recorded BIS): awake
frontal EEG (BIS 80-100) was mostly staged D (eye movements read as delta); volatile
anaesthesia at BIS 40-60 was mostly staged A (frontal anaesthetic alpha read as awake);
deep TIVA was mostly D0 or "?".
REVISION 2 (same day), after Kugler's own table: B-stage definitions corrected, arousal gate
and amplitude criteria added; thresholds chosen by inspecting band-amplitude distributions in
16 VitalDB cases, then checked unchanged on 29 held-out cases (analysis/kugler_eval.py;
docs/validation/kugler_revision2.md). On the held-out cases BIS 80-100 was staged A0 57-70%
of the time and BIS 40-60 mostly D1-E; stage vs BIS Spearman -0.51 (per-case median;
roughly -0.3 for revision 1 in an approximate re-run).
B and C stages were almost never assigned. BIS is not a reference standard for stages. Until
the rules are rebuilt and validated on expert-labelled frontal EEG, every result has
valid=False unless the stager is created with experimental=True (research use only).
13 Dec 2026, later: made the primary output and ENABLED BY DEFAULT (decision: A. Humphreys).
valid is now False only while the 30 s window is filling, until artefact or packet loss has
left the 30 s window (invalidate()), or if the stager is created with enabled=False.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import numpy as np
from scipy import signal as _sig
from scipy import stats as _stats

FS = 128
STRIDE = 64
EPOCH = 2 * FS
KUGLER_BANDS = {"delta": (0.5, 3.5), "theta": (3.5, 7.5), "alpha": (7.5, 12.5), "beta": (12.5, 30.0)}
EXTRA_BANDS = {"sigma": (12.0, 15.0), "beta_hi": (15.0, 30.0), "gamma": (30.0, 47.0)}
LABELS = ("flat", "beta", "eye", "delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed")
CONTEXT_S = 10.0                                   # context for the eye-movement test (revision 3)
_EYE_B, _EYE_A = _sig.butter(2, [0.5, 3.5], "bandpass", fs=FS)
STAGES = ("A0", "A1", "A2", "B0", "B1", "B2", "C0", "C1", "C2", "D0", "D1", "D2", "E", "F")

THRESHOLDS = dict(
    flat_rms_uv=2.0, gamma_uv=1.2, rel_beta=0.3, rel_delta=0.5, delta_rms_uv=6.0,
    rel_theta=0.2, theta_mid_uv=3.0, theta_high_uv=5.0, rel_alpha=0.2, sigma_uv=3.0,
    alpha_slow_hz=9.0, window_s=30.0, f_bsr_pct=5.0, d0_min=0.1,
    eye_alpha_rel=0.05, eye_kurtosis=0.5, awake_first_frac=0.5,   # revision 3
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

    def __init__(self, thresholds=None, enabled=True):
        self.th = dict(THRESHOLDS, **(thresholds or {}))
        self.enabled = enabled
        self._invalid_until = 0.0
        self._labels = deque(maxlen=int(self.th["window_s"] * FS / STRIDE))
        self._apeak = deque(maxlen=self._labels.maxlen)
        self._spindle = deque(maxlen=self._labels.maxlen)
        self._buf = np.zeros(0)
        self._total = 0
        self._next = EPOCH
        self._bsr = 0.0
        self._w = np.hanning(EPOCH)
        self._f = np.fft.rfftfreq(EPOCH, 1.0 / FS)
        self._t = np.arange(EPOCH)

    def invalidate(self, seconds):
        """Mark results invalid after artefact or packet loss: for `seconds` of data from now, and
        at least until the bad data has left the stage window (window_s)."""
        hold = max(seconds, self.th["window_s"])
        self._invalid_until = max(self._invalid_until, self._total / FS + hold)

    def set_bsr(self, bsr_pct):
        self._bsr = float(bsr_pct) if np.isfinite(bsr_pct) else 0.0

    def label_epoch(self, x, ctx=None):
        """Label of one 2 s epoch, its alpha peak frequency, and whether spindles are present.
        ctx: the last CONTEXT_S seconds ending with this epoch, for the eye-movement test."""
        th = self.th
        x = x - np.polyval(np.polyfit(self._t, x, 1), self._t)
        p = np.abs(np.fft.rfft(x * self._w)) ** 2
        p *= 2.0 / (FS * np.sum(self._w ** 2))
        df = self._f[1] - self._f[0]

        def bandp(lo, hi):
            return np.sum(p[(self._f >= lo) & (self._f < hi)]) * df
        bp = {b: bandp(*r) for b, r in KUGLER_BANDS.items()}
        sigma_rms, gamma_rms = (np.sqrt(bandp(*EXTRA_BANDS[k])) for k in ("sigma", "gamma"))
        tot = sum(bp.values())
        am = (self._f >= 7.5) & (self._f < 12.5)
        apeak = float(self._f[am][np.argmax(p[am])])
        spindle = bool(sigma_rms >= th["sigma_uv"])
        if np.sqrt(tot) < th["flat_rms_uv"]:
            return "flat", apeak, False
        rel = {b: v / tot for b, v in bp.items()}
        if gamma_rms >= th["gamma_uv"] or bandp(*EXTRA_BANDS["beta_hi"]) / tot >= th["rel_beta"]:
            return "beta", apeak, spindle
        if rel["delta"] >= th["rel_delta"] and np.sqrt(bp["delta"]) >= th["delta_rms_uv"]:
            if (ctx is not None and len(ctx) >= int(CONTEXT_S * FS) and rel["alpha"] < th["eye_alpha_rel"]
                    and _stats.kurtosis(_sig.filtfilt(_EYE_B, _EYE_A, ctx)) > th["eye_kurtosis"]):
                return "eye", apeak, spindle   # delta that is transient and peaky, with almost no alpha
            return "delta", apeak, spindle
        if rel["theta"] >= th["rel_theta"]:
            a = np.sqrt(bp["theta"])
            lab = "theta_high" if a >= th["theta_high_uv"] else ("theta_mid" if a >= th["theta_mid_uv"] else "theta_low")
            return lab, apeak, spindle
        if rel["alpha"] >= th["rel_alpha"]:
            return "alpha", apeak, spindle
        return "mixed", apeak, spindle

    def stage(self):
        th = self.th
        n = len(self._labels)
        c = Counter(self._labels)
        fr = {k: c[k] / n for k in LABELS}
        fr["spindle"] = sum(self._spindle) / n
        alpha_ep = [a for a, l in zip(self._apeak, self._labels) if l == "alpha"]
        apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
        theta = fr["theta_high"] + fr["theta_mid"] + fr["theta_low"]
        mid_high = fr["theta_high"] + fr["theta_mid"]
        awake = fr["beta"] + fr["eye"]
        if self._bsr >= th["f_bsr_pct"]:
            s = "F"
        elif awake >= th["awake_first_frac"]:
            s = "A0"                           # revision 3: awake pattern outranks delta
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
        elif fr["alpha"] + awake >= 0.5:
            slow = fr["alpha"] > awake and np.isfinite(apk) and apk < th["alpha_slow_hz"]
            s = "A2" if slow else "A0"
        elif fr["alpha"] >= 0.2 and theta > 0:
            s = "A2"
        elif mid_high >= 0.3:
            s = "B2" if (fr["theta_high"] > 0 or fr["spindle"] >= 0.1) else "B1"
        elif fr["theta_low"] >= 0.3:
            s = "B0" if fr["alpha"] > 0 else "B1"
        else:
            s = "?"
        return s, fr, apk

    def push(self, samples):
        """Returns a list of KuglerResult, one per 0.5 s once 2 s of data have arrived.
        valid is False until the 30 s window is full, during an invalidate() hold, and always
        if enabled=False."""
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        keep = max(EPOCH, int(CONTEXT_S * FS)) + 4 * STRIDE + x.size
        self._buf = np.concatenate((self._buf, x))[-keep:]
        self._total += x.size
        out = []
        while self._total >= self._next:
            back = self._total - self._next
            end = len(self._buf) - back
            seg = self._buf[end - EPOCH:end]
            ctx = self._buf[max(0, end - int(CONTEXT_S * FS)):end]
            lab, apk, spin = self.label_epoch(seg, ctx)
            self._labels.append(lab)
            self._apeak.append(apk)
            self._spindle.append(spin)
            s, fr, apk_med = self.stage()
            full = len(self._labels) == self._labels.maxlen
            t_end = self._next / FS
            ok = full and self.enabled and t_end > self._invalid_until
            out.append(KuglerResult(t_end, s, fr, apk_med, valid=ok))
            self._next += STRIDE
        return out
