# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
kugler.py - OAM rule-based Kugler-type EEG stage (A0 ... F).

16 Dec 2026: REVISION 4 BELOW IS NO LONGER USED BY THE MONITOR. The research display now uses
revision 3 with its EMG and eye epochs set aside plus a separate EMG alert (oam/kugler_research.py,
oam/kugler_rev3.py). This module is kept for its tests and history.

RESEARCH_NOTICE: Intended primary output of the finished monitor; currently NON-FUNCTIONAL. Research
display only: not a measure of depth of anaesthesia or conscious state. Reads light through most of
anaesthesia on the BIS sensor (14 Dec 2026).
The absolute-amplitude Kugler-type stage is PAUSED (decision: A. Humphreys, 14 Dec 2026). The code
still runs, and the stage still leads the display layout, so that recordings can be inspected.

Role (decision: A. Humphreys, 15 Dec 2026): a Kugler-type stage remains the INTENDED PRIMARY depth
output of the finished monitor. The current scheme is non-functional; a replacement is being
designed (plans/depth-stage-relative-scheme-brief.md). OpenIBIS-R, the open BIS-type index, is a
core output alongside it because BIS is the current standard of care. Enabled by default. NOT
validated (see revision 2 below).

LABEL: "OAM Kugler-type stage". This is NOT Narcotrend and NOT a validated classifier.
Narcotrend's automated staging is proprietary (multivariate discriminant functions trained
on expert-labelled EEG; Schultz & Schultz, US 6,011,990, priority 1995, now expired). There
is no published open algorithm, so OAM implements Kugler's stage descriptions directly
as transparent rules. The stage list follows US 6,011,990 Table 1 and the OAM
specification section 9: A0 A1 A2 B0 B1 B2 C0 C1 C2 D0 D1 D2 E F.

KUGLER'S STAGE DESCRIPTIONS - transcribed from Kugler's own comparative table ("Vergleichende
Uebersicht ueber die EEG-Stadien des Schlafes", Abb. 42, chapter "Aenderung des Bewusstseins",
p. 55; page supplied by A. Humphreys 13 Dec 2026). Source: Kugler J. Elektroenzephalographie in
Klinik und Praxis. 3rd ed. Stuttgart: Thieme, 1981 - the scheme's source as cited by Doenicke,
Kugler et al., Anesth Analg 2007;105:982-92 (that the page is from this edition is assumed).
Kugler's later refined criteria for propofol: docs/spec/kugler_refined_criteria.md.
Leading EEG feature / reaction:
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

REVISION 4 (13 Dec 2026; docs/validation/kugler_rev4_eeg_only.md) - revision 3 REJECTED:
EMG and ocular activity must never be evidence of conscious state (decision A. Humphreys).
CLARIFIED 15 Dec 2026 (A. Humphreys): the PRESENCE of EMG may be used as evidence of possible
consciousness; its ABSENCE is never evidence of unconsciousness. It acts only through a separate
"EMG present: possible responsiveness" alert, never through this stage, which stays EEG-only
(nothing above 20 Hz changes it). Eye movements remain remove/withhold/invalidate only.
The stage now uses only 0.5-15 Hz; ocular-type and very large slow activity is removed as
artefact (window INVALID if > 50 % artefact); delta counts as depth only with an anaesthetic-type
frontal alpha peak. EMG-invariance is a unit test. On 105 development cases awake valid results
were still staged D1-E 35 % of the time: FAILS. Not usable as a measure of conscious state.

HOW OAM APPLIES THEM (revision 2, 13 Dec 2026; revisions 3 and 4 change this - see above)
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
EXTRA_BANDS = {"sigma": (12.0, 15.0)}
STATE_BAND = (0.5, 15.0)        # revision 4: the stage uses ONLY 0.5-15 Hz cortical EEG (no EMG band)
LABELS = ("flat", "artefact", "delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed")
CONTEXT_S = 10.0                                   # context for the ocular-artefact test
_EYE_B, _EYE_A = _sig.butter(2, [0.5, 3.5], "bandpass", fs=FS)

RESEARCH_NOTICE = ("Intended primary output of the finished monitor; currently NON-FUNCTIONAL. Research display only: "
                   "not a measure of depth of anaesthesia or conscious state. Reads light through most of "
                   "anaesthesia on the BIS sensor (14 Dec 2026).")

STAGES = ("A0", "A1", "A2", "B0", "B1", "B2", "C0", "C1", "C2", "D0", "D1", "D2", "E", "F")

THRESHOLDS = dict(
    flat_rms_uv=2.0, rel_delta=0.5, delta_rms_uv=6.0,
    rel_theta=0.2, theta_mid_uv=3.0, theta_high_uv=5.0, rel_alpha=0.2, sigma_uv=3.0,
    alpha_slow_hz=9.0, window_s=30.0, f_bsr_pct=5.0, d0_min=0.1,
    # revision 4 - artefact handling (data removal only, never evidence of state)
    art_kurtosis=0.5, art_alpha_rel=0.05, art_delta_rms_uv=50.0, max_artefact_frac=0.5,
    # revision 4 - positive cortical evidence required before delta is read as depth
    deep_alpha_prom_db=2.0,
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
        self._prom = deque(maxlen=self._labels.maxlen)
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
        """Label of one 2 s epoch, its alpha peak frequency, spindle flag and alpha prominence (dB).
        Revision 4: uses only 0.5-15 Hz, so muscle activity (EMG) cannot act as evidence of state.
        Ocular-type and very large slow activity is labelled "artefact" and removed - it is never
        counted as awake or as deep. ctx: the last CONTEXT_S seconds ending with this epoch."""
        th = self.th
        x = x - np.polyval(np.polyfit(self._t, x, 1), self._t)
        p = np.abs(np.fft.rfft(x * self._w)) ** 2
        p *= 2.0 / (FS * np.sum(self._w ** 2))
        f = self._f
        df = f[1] - f[0]

        def bandp(lo, hi):
            return np.sum(p[(f >= lo) & (f < hi)]) * df
        bands = dict(KUGLER_BANDS, beta=(12.5, STATE_BAND[1]))
        bp = {b: bandp(*r) for b, r in bands.items()}
        tot = bandp(*STATE_BAND)
        am = (f >= 7.5) & (f < 12.5)
        apeak = float(f[am][np.argmax(p[am])])
        spindle = bool(np.sqrt(bandp(*EXTRA_BANDS["sigma"])) >= th["sigma_uv"])
        # alpha prominence: mean 8-13 Hz log power above a log-log line fitted to 4-7 and 13-15 Hz
        fit = ((f >= 4) & (f < 7)) | ((f > 13) & (f <= STATE_BAND[1]))
        co = np.polyfit(np.log10(f[fit]), np.log10(p[fit] + 1e-12), 1)
        a8 = (f >= 8) & (f <= 13)
        prom = float(10 * np.mean(np.log10(p[a8] + 1e-12) - np.polyval(co, np.log10(f[a8]))))
        if np.sqrt(tot) < th["flat_rms_uv"]:
            return "flat", apeak, False, prom
        rel = {b: v / tot for b, v in bp.items()}
        d_rms = np.sqrt(bp["delta"])
        if d_rms > th["art_delta_rms_uv"]:
            return "artefact", apeak, False, prom
        if rel["delta"] >= th["rel_delta"] and d_rms >= th["delta_rms_uv"]:
            if (ctx is not None and len(ctx) >= int(CONTEXT_S * FS) and rel["alpha"] < th["art_alpha_rel"]
                    and _stats.kurtosis(_sig.filtfilt(_EYE_B, _EYE_A, ctx)) > th["art_kurtosis"]):
                return "artefact", apeak, False, prom    # transient, peaky slow waves: ocular type
            return "delta", apeak, spindle, prom
        if rel["theta"] >= th["rel_theta"]:
            a = np.sqrt(bp["theta"])
            lab = "theta_high" if a >= th["theta_high_uv"] else ("theta_mid" if a >= th["theta_mid_uv"] else "theta_low")
            return lab, apeak, spindle, prom
        if rel["alpha"] >= th["rel_alpha"]:
            return "alpha", apeak, spindle, prom
        return "mixed", apeak, spindle, prom

    def stage(self):
        """(stage, fractions, median alpha peak, enough_clean_data)."""
        th = self.th
        n = len(self._labels)
        c = Counter(self._labels)
        art = c["artefact"] / n
        clean = n - c["artefact"]
        fr = {k: (c[k] / clean if clean else 0.0) for k in LABELS if k != "artefact"}
        fr["artefact"] = art
        fr["spindle"] = (sum(sp for sp, l in zip(self._spindle, self._labels) if l != "artefact") / clean) if clean else 0.0
        proms = [pr for pr, l in zip(self._prom, self._labels) if l not in ("artefact", "flat")]
        fr["alpha_prom_db"] = float(np.median(proms)) if proms else float("nan")
        alpha_ep = [a for a, l in zip(self._apeak, self._labels) if l == "alpha"]
        apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
        if self._bsr >= th["f_bsr_pct"]:
            return "F", fr, apk, True
        if art > th["max_artefact_frac"]:
            return "?", fr, apk, False             # too little clean EEG: no stage, shown INVALID
        theta = fr["theta_high"] + fr["theta_mid"] + fr["theta_low"]
        mid_high = fr["theta_high"] + fr["theta_mid"]
        # positive evidence: delta counts as depth only with an anaesthetic-type alpha peak
        signature = np.isfinite(fr["alpha_prom_db"]) and fr["alpha_prom_db"] >= th["deep_alpha_prom_db"]
        delta = fr["delta"] if signature else 0.0
        if delta >= 0.8:
            s = "E"
        elif delta >= 0.5:
            s = "D2"
        elif delta >= 0.3:
            s = "D1"
        elif delta >= th["d0_min"]:
            s = "D0"
        elif fr["theta_high"] >= 0.8:
            s = "C2"
        elif fr["theta_high"] >= 0.5:
            s = "C1"
        elif fr["theta_high"] >= 0.3:
            s = "C0"
        elif fr["alpha"] >= 0.5:
            s = "A2" if (np.isfinite(apk) and apk < th["alpha_slow_hz"]) else "A0"
        elif fr["alpha"] >= 0.2 and theta > 0:
            s = "A2"
        elif mid_high >= 0.3:
            s = "B2" if (fr["theta_high"] > 0 or fr["spindle"] >= 0.1) else "B1"
        elif fr["theta_low"] >= 0.3:
            s = "B0" if fr["alpha"] > 0 else "B1"
        else:
            s = "?"
        return s, fr, apk, True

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
            lab, apk, spin, prom = self.label_epoch(seg, ctx)
            self._labels.append(lab)
            self._apeak.append(apk)
            self._spindle.append(spin)
            self._prom.append(prom)
            s, fr, apk_med, enough = self.stage()
            full = len(self._labels) == self._labels.maxlen
            t_end = self._next / FS
            ok = full and enough and self.enabled and t_end > self._invalid_until
            out.append(KuglerResult(t_end, s, fr, apk_med, valid=ok))
            self._next += STRIDE
        return out
