# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026-2027 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
kugler_rev3n.py - CANDIDATE "revision 3N": the research-display stage (oam/kugler_research.py)
with two rules taken from Narcotrend's adaptation of Kugler's scheme. Not shown on the monitor;
not tested. Added 1 Jan 2027 at the project lead's request.

Source of the two rules: a teaching slide of Narcotrend's stage table (31 Dec 2026), confirmed by
the project lead as Narcotrend's adaptation of Kugler, not Kugler's own scheme. Its D (delta up to
30/50/80 %) and F0/F1 match the Narcotrend (NCT) column of Doenicke, Kugler et al., Anesth Analg
2007;105:982-92, Table 1; its C (high theta with delta below 30 %/50 %) is from the slide alone (the
NCT column as summarised in the Project gives C as high theta 30 %/50 %/continuous). Source
references for the slide not yet known. They are Narcotrend's definitions, and any
stage computed with them is "Kugler-type (Narcotrend definitions for C/D and F)".

RULE 1 - C versus D by dominance. Narcotrend's table gives C0/C1 as high-amplitude theta with
delta below 30 % / 50 % of the time, and D0/D1 as delta below 30 % / 50 % with K-complexes:
the two overlap in delta fraction and are told apart by what dominates. Revision 3 calls D0 as
soon as delta epochs reach d0_min (10 %), whatever the theta. Here, when the delta fraction is in
the D0/D1 band (d0_min <= delta < 0.5) and high-theta epochs are at least as common as delta
epochs, the stage is C instead: C2 if high theta >= 0.8, else C1 if delta >= 0.3, else C0.
This only ever moves a reading LIGHTER (D -> C), the safe direction under OAM's rules.
K-complexes are not detected (frontal pair); D2 and E are unchanged.

RULE 2 - F by suppression run length. Narcotrend's table gives E2 as smooth periodic slow bursts
with gaps under 2 s, F0 as burst suppression with suppressions of 2-20 s, and F1 with
suppressions over 20 s. Revision 3 calls F whenever OpenBSR >= 5 % (about 3-4 s of suppression
in 63 s, which a few isolated short suppressions can reach). Here F requires at least one
continuous suppression of >= f_run_s (2.0 s) within the stage window (window_s, 30 s), measured
from OpenBSR's per-epoch decisions: k consecutive suppressed 0.5 s epochs, each judging an
overlapping 1 s segment, span 0.5*(k-1) + 1 s. The longest run is reported, with the Narcotrend
sub-stage ("F0" if < 20 s, "F1" if >= 20 s) in `f_substage`; the stage itself stays "F" so the
display's stage set is unchanged. Shorter suppressions fall through to the delta ladder (E/D).
Because the look-back is the 30 s stage window rather than OpenBSR's 63 s, F also clears sooner
after suppression ends (lightening shown sooner).

Everything else is exactly the research display's variant_stage(): EMG ("beta") and eye epochs
set aside, WITHHELD when they fill half the window, separate EMG alert, no awake term.
Eye movements are never evidence of state; EMG absence is never evidence of unconsciousness.

STATUS: candidate only. Must pass a pre-registered test on fresh data before it can replace the
research display (project process). It does not address why the frontal stage failed (awake eye
movements and anaesthetic slow waves overlap below 20 Hz on a frontal derivation).
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import numpy as np

from . import kugler_rev3 as _k3
from .kugler_research import ALERT_FRAC, WITHHELD

STAGES = _k3.STAGES
THRESHOLDS_3N = dict(f_run_s=2.0, f1_run_s=20.0, cd_dominance=1.0)
BSR_STRIDE_S = 0.5
BSR_SEG_S = 1.0


def run_seconds(k):
    """Span of k consecutive suppressed OpenBSR epochs, in seconds (0 if k == 0)."""
    return 0.0 if k <= 0 else BSR_STRIDE_S * (k - 1) + BSR_SEG_S


def longest_run_s(flags):
    """Longest continuous suppression, in seconds, in a sequence of per-epoch booleans."""
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return run_seconds(best)


def variant_stage_3n(st, longest_s, th3n=None):
    """Revision 3N stage from rev 3's labels (beta and eye set aside) and the longest suppression
    run (s) in the stage window. Returns (stage, f_substage or None)."""
    t3 = dict(THRESHOLDS_3N, **(th3n or {}))
    th, labs = st.th, list(st._labels)
    n = len(labs)
    c = Counter(labs)
    if longest_s >= t3["f_run_s"]:                                   # RULE 2
        return "F", ("F1" if longest_s >= t3["f1_run_s"] else "F0")
    if (c["beta"] + c["eye"]) / n >= 0.5:
        return WITHHELD, None
    keep = [(l, a, s) for l, a, s in zip(labs, st._apeak, st._spindle) if l not in ("beta", "eye")]
    m = len(keep)
    ck = Counter(l for l, _, _ in keep)
    fr = {k: ck[k] / m for k in ("flat", "delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed")}
    fr["spindle"] = sum(s for _, _, s in keep) / m
    alpha_ep = [a for l, a, _ in keep if l == "alpha"]
    apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
    theta = fr["theta_high"] + fr["theta_mid"] + fr["theta_low"]
    mid_high = fr["theta_high"] + fr["theta_mid"]
    d = fr["delta"]
    if d >= 0.8:
        return "E", None
    if d >= 0.5:
        return "D2", None
    if d >= th["d0_min"]:
        if fr["theta_high"] >= t3["cd_dominance"] * d:               # RULE 1: theta dominates
            if fr["theta_high"] >= 0.8:
                return "C2", None
            return ("C1" if d >= 0.3 else "C0"), None
        return ("D1" if d >= 0.3 else "D0"), None
    if fr["theta_high"] >= 0.8:
        return "C2", None
    if fr["theta_high"] >= 0.5:
        return "C1", None
    if fr["theta_high"] >= 0.3:
        return "C0", None
    if fr["alpha"] >= 0.5:
        return ("A2" if (np.isfinite(apk) and apk < th["alpha_slow_hz"]) else "A0"), None
    if fr["alpha"] >= 0.2 and theta > 0:
        return "A2", None
    if mid_high >= 0.3:
        return ("B2" if (fr["theta_high"] > 0 or fr["spindle"] >= 0.1) else "B1"), None
    if fr["theta_low"] >= 0.3:
        return ("B0" if fr["alpha"] > 0 else "B1"), None
    return "?", None


@dataclass
class Rev3NResult:
    t_data_end_s: float
    stage: str                       # A0 ... F, "WITHHELD" or "?"
    f_substage: str | None = None    # "F0" / "F1" (Narcotrend) when stage is F
    longest_suppression_s: float = 0.0
    alert: bool = False              # EMG present: possible responsiveness
    emg_frac: float = 0.0
    eye_frac: float = 0.0
    valid: bool = True
    fractions: dict = field(default_factory=dict)


class Rev3NStager:
    """Streaming candidate revision 3N for one derivation (128 Hz, uV). Feed OpenBSR's per-epoch
    results with push_bsr(bsr_pct, suppressed) as they arrive (same 0.5 s epochs as the stager)."""

    def __init__(self, thresholds=None, thresholds_3n=None, enabled=True):
        self._st = _k3.KuglerStager(thresholds=thresholds, enabled=enabled)
        self.th = self._st.th
        self.th3n = dict(THRESHOLDS_3N, **(thresholds_3n or {}))
        self._supp = deque(maxlen=int(self.th["window_s"] / BSR_STRIDE_S))

    def invalidate(self, seconds):
        self._st.invalidate(seconds)

    def push_bsr(self, bsr_pct, suppressed):
        self._st.set_bsr(bsr_pct)
        self._supp.append(bool(suppressed))

    def push(self, samples):
        out = []
        for r in self._st.push(samples):
            labs = list(self._st._labels)
            n = len(labs)
            if n == 0:
                out.append(Rev3NResult(r.t_data_end_s, "?", valid=False))
                continue
            run = longest_run_s(self._supp)
            stage, fsub = variant_stage_3n(self._st, run, self.th3n)
            emg = labs.count("beta") / n
            out.append(Rev3NResult(r.t_data_end_s, stage, f_substage=fsub, longest_suppression_s=run,
                                   alert=emg >= ALERT_FRAC, emg_frac=emg, eye_frac=labs.count("eye") / n,
                                   valid=r.valid, fractions=r.fractions))
        return out
