# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
kugler_research.py - the OAM Kugler-type stage as shown on the RESEARCH display (16 Dec 2026).

Project lead's decision (16 Dec 2026; plans/depth-stage-decision-research-display.md): the monitor
shows the configuration tested in docs/validation/kugler_narcotrend_equivalent_prereg.md, with the
"currently non-functional" notice kept:

  * EEG stage: Kugler revision 3 (oam/kugler_rev3.py, a frozen copy of oam/kugler.py at 7dd67e7)
    with its EMG ("beta") and eye epochs SET ASIDE. If they make up >= 50 % of the 30 s window
    the stage is WITHHELD; otherwise revision 3's ladder runs on the remaining epochs with no
    "awake" term, so neither EMG nor eye movements can produce a lighter stage. F (burst
    suppression, from OpenBSR) comes first. variant_stage() below is copied unchanged from
    analysis/kugler_rev3_alert_explore.py (b512bde); tests check the two agree.
  * EMG alert: "EMG present: possible responsiveness" when "beta" epochs make up >= 50 % of the
    window. It never changes the stage. Its ABSENCE is never evidence of unconsciousness
    (project lead's rule, 15 Dec 2026). Eye movements are never evidence of state.

Result of the pre-registered test (16 Dec 2026, 40 fresh TIVA VitalDB cases): NOT Narcotrend-
equivalent. Gross state separation matched BIS only because of the alert; drug tracking at
induction failed (median rho 0.09); in awake patients 19.5 % of readings showed D1-E with no
alert. The EEG stage reads an awake EEG as deep. Research use only.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from . import kugler_rev3 as _k3

STAGES = _k3.STAGES
WITHHELD = "WITHHELD"
ALERT_FRAC = 0.5
ALERT_TEXT = "EMG present: possible responsiveness"

RESEARCH_NOTICE = (
    "Intended primary output of the finished monitor; currently NON-FUNCTIONAL. Research display only: "
    "not a measure of depth of anaesthesia or conscious state. Failed its pre-registered test "
    "(16 Dec 2026): in awake patients 20% of readings showed D1-E with no EMG alert. "
    "No EMG alert never means unconscious.")


def variant_stage(st, bsr):
    """EEG-only stage from rev 3's labels, beta (EMG) and eye epochs set aside.
    Copied unchanged from analysis/kugler_rev3_alert_explore.py at b512bde."""
    th, labs = st.th, list(st._labels)
    n = len(labs)
    c = Counter(labs)
    aside = c["beta"] + c["eye"]
    if bsr >= th["f_bsr_pct"]:
        return "F"
    if aside / n >= 0.5:
        return "WITHHELD"
    keep = [(l, a, s) for l, a, s in zip(labs, st._apeak, st._spindle) if l not in ("beta", "eye")]
    m = len(keep)
    ck = Counter(l for l, _, _ in keep)
    fr = {k: ck[k] / m for k in ("flat", "delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed")}
    fr["spindle"] = sum(s for _, _, s in keep) / m
    alpha_ep = [a for l, a, _ in keep if l == "alpha"]
    apk = float(np.median(alpha_ep)) if alpha_ep else float("nan")
    theta = fr["theta_high"] + fr["theta_mid"] + fr["theta_low"]
    mid_high = fr["theta_high"] + fr["theta_mid"]
    if fr["delta"] >= 0.8:
        return "E"
    if fr["delta"] >= 0.5:
        return "D2"
    if fr["delta"] >= 0.3:
        return "D1"
    if fr["delta"] >= th["d0_min"]:
        return "D0"
    if fr["theta_high"] >= 0.8:
        return "C2"
    if fr["theta_high"] >= 0.5:
        return "C1"
    if fr["theta_high"] >= 0.3:
        return "C0"
    if fr["alpha"] >= 0.5:
        return "A2" if (np.isfinite(apk) and apk < th["alpha_slow_hz"]) else "A0"
    if fr["alpha"] >= 0.2 and theta > 0:
        return "A2"
    if mid_high >= 0.3:
        return "B2" if (fr["theta_high"] > 0 or fr["spindle"] >= 0.1) else "B1"
    if fr["theta_low"] >= 0.3:
        return "B0" if fr["alpha"] > 0 else "B1"
    return "?"


@dataclass
class ResearchKuglerResult:
    t_data_end_s: float
    stage: str                       # A0 ... F, "WITHHELD" or "?"
    alert: bool = False              # EMG present: possible responsiveness
    emg_frac: float = 0.0
    eye_frac: float = 0.0
    valid: bool = True               # revision 3's own validity (window filling, artefact hold)
    fractions: dict = field(default_factory=dict)


class ResearchKuglerStager:
    """Streaming research-display stage + EMG alert for one derivation (128 Hz, uV)."""

    def __init__(self, thresholds=None, enabled=True):
        self._st = _k3.KuglerStager(thresholds=thresholds, enabled=enabled)
        self.th = self._st.th

    def invalidate(self, seconds):
        self._st.invalidate(seconds)

    def set_bsr(self, bsr_pct):
        self._st.set_bsr(bsr_pct)

    def push(self, samples):
        out = []
        for r in self._st.push(samples):
            labs = list(self._st._labels)
            n = len(labs)
            if n == 0:
                out.append(ResearchKuglerResult(r.t_data_end_s, "?", valid=False))
                continue
            emg = labs.count("beta") / n
            eye = labs.count("eye") / n
            stage = variant_stage(self._st, self._st._bsr)
            out.append(ResearchKuglerResult(r.t_data_end_s, stage, alert=emg >= ALERT_FRAC,
                                            emg_frac=emg, eye_frac=eye, valid=r.valid,
                                            fractions=r.fractions))
        return out
