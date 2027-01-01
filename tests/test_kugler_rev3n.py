# SPDX-License-Identifier: GPL-3.0-or-later
"""Candidate revision 3N: research-display stage with Narcotrend's C/D and F definitions."""
from collections import deque

import numpy as np

from oam import kugler_research as kr, kugler_rev3 as k3, kugler_rev3n as k3n
from oam.display import STAGE_ORD

FS = 128


def _stager_with(labels, alpha_hz=10.0):
    """A rev 3 stager whose 30 s window holds exactly these epoch labels."""
    st = k3.KuglerStager()
    n = st._labels.maxlen
    labs = (list(labels) * (n // len(labels) + 1))[:n]
    st._labels = deque(labs, maxlen=n)
    st._apeak = deque([alpha_hz] * n, maxlen=n)
    st._spindle = deque([False] * n, maxlen=n)
    return st


def _mix(**frac):
    """A 60-epoch label list with the given fractions (rest 'mixed')."""
    out = []
    for lab, f in frac.items():
        out += [lab] * int(round(f * 60))
    return out + ["mixed"] * (60 - len(out))


def test_run_seconds():
    assert k3n.run_seconds(0) == 0.0
    assert k3n.run_seconds(1) == 1.0
    assert k3n.run_seconds(3) == 2.0
    assert k3n.longest_run_s([1, 1, 0, 1, 1, 1, 0]) == 2.0
    assert k3n.longest_run_s([]) == 0.0


def test_rule1_theta_dominant_delta_band_is_C_not_D():
    st = _stager_with(_mix(delta=0.2, theta_high=0.4))
    assert kr.variant_stage(st, 0.0) == "D0"
    assert k3n.variant_stage_3n(st, 0.0)[0] == "C0"
    st = _stager_with(_mix(delta=0.35, theta_high=0.4))
    assert kr.variant_stage(st, 0.0) == "D1"
    assert k3n.variant_stage_3n(st, 0.0)[0] == "C1"


def test_rule1_delta_dominant_stays_D():
    st = _stager_with(_mix(delta=0.2, theta_high=0.1))
    assert k3n.variant_stage_3n(st, 0.0)[0] == "D0"
    st = _stager_with(_mix(delta=0.4, theta_high=0.3))
    assert k3n.variant_stage_3n(st, 0.0)[0] == "D1"


def test_rule1_leaves_D2_and_E_alone():
    for frac, want in ((dict(delta=0.55, theta_high=0.45), "D2"), (dict(delta=0.85), "E")):
        st = _stager_with(_mix(**frac))
        assert k3n.variant_stage_3n(st, 0.0)[0] == want == kr.variant_stage(st, 0.0)


def test_rule1_only_ever_lightens():
    rng = np.random.default_rng(0)
    labs = ["delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed", "flat", "beta", "eye"]
    for _ in range(2000):
        w = rng.dirichlet(np.ones(len(labs)))
        seq = list(rng.choice(labs, size=60, p=w))
        st = _stager_with(seq)
        a, b = kr.variant_stage(st, 0.0), k3n.variant_stage_3n(st, 0.0)[0]
        if a == b:
            continue
        assert a.startswith("D") and b.startswith("C"), (a, b)
        assert STAGE_ORD[b] < STAGE_ORD[a]


def test_rule2_short_suppressions_are_not_F():
    st = _stager_with(_mix(delta=0.85))
    assert kr.variant_stage(st, 6.0) == "F"                 # rev 3: OpenBSR >= 5 % is enough
    assert k3n.variant_stage_3n(st, 1.5) == ("E", None)     # 3N: longest gap 1.5 s -> not F


def test_rule2_F0_and_F1():
    st = _stager_with(_mix(delta=0.85))
    assert k3n.variant_stage_3n(st, 2.0) == ("F", "F0")
    assert k3n.variant_stage_3n(st, 19.5) == ("F", "F0")
    assert k3n.variant_stage_3n(st, 20.0) == ("F", "F1")


def test_rule2_F_outranks_withheld_as_in_research_display():
    st = _stager_with(["beta"] * 60)
    assert k3n.variant_stage_3n(st, 5.0)[0] == "F"
    assert k3n.variant_stage_3n(st, 0.0)[0] == kr.WITHHELD


def test_otherwise_identical_to_research_display():
    rng = np.random.default_rng(1)
    labs = ["delta", "theta_high", "theta_mid", "theta_low", "alpha", "mixed", "flat", "beta", "eye"]
    for _ in range(2000):
        seq = list(rng.choice(labs, size=60, p=rng.dirichlet(np.ones(len(labs)))))
        st = _stager_with(seq)
        a = kr.variant_stage(st, 0.0)
        if a.startswith("D0") or a.startswith("D1"):
            continue
        assert k3n.variant_stage_3n(st, 0.0)[0] == a


def test_streaming_uses_suppression_runs_in_the_stage_window():
    t = np.arange(90 * FS) / FS
    x = 40 * np.sin(2 * np.pi * 1.5 * t) + 3 * np.random.default_rng(2).standard_normal(t.size)
    st = k3n.Rev3NStager()
    out = []
    for i in range(0, x.size, FS // 2):
        st.push_bsr(10.0, (i // (FS // 2)) % 10 < 5)       # 5 suppressed epochs in every 10 -> 3 s runs
        out += st.push(x[i:i + FS // 2])
    last = out[-1]
    assert last.stage == "F" and last.f_substage == "F0" and last.longest_suppression_s == 3.0
    st2 = k3n.Rev3NStager()
    out2 = []
    for i in range(0, x.size, FS // 2):
        st2.push_bsr(10.0, (i // (FS // 2)) % 4 == 0)      # isolated 1 s suppressions, BSR still 10 %
        out2 += st2.push(x[i:i + FS // 2])
    assert out2[-1].stage != "F" and out2[-1].longest_suppression_s == 1.0
