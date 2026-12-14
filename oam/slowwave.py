# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Slow-wave detection for the depth stage (revision 5 candidate): detect_waves, shape_label, run rule.

RESEARCH_NOTICE: Research display only. Not a measure of depth of anaesthesia or conscious state. Reads light through most of anaesthesia on the BIS sensor (14 Dec 2026).
The absolute-amplitude stage is paused (plans/, 14 Dec 2026): it failed gates G1 and G1b and the
VitalDB development check. Nothing in this module is used by the monitor.

Specification: plans/depth-stage-fable-response.md, sections 2.3, 2.4 and 2.8. Gate G1 of that
plan (plans/depth-stage-g1-plan.md) asks whether a frontal channel alone can tell ocular
activity from cortical slow waves by amplitude, shape and timing.

Design rules that this module must keep (brief section 3):

* Nothing above 20 Hz may raise or lower the stage. The 25-45 Hz envelope is used once, to
  DELETE samples that coincide with a movement burst; deleted time leaves numerator and
  denominator alike.
* Eye movements are never evidence of state. A wave labelled OCULAR or STEP is removed as
  data; it never counts as "not delta".
* Depth has to be earned: a slow wave counts only if it is a CANDIDATE by shape and is part
  of a run of abutting waves of similar period.

Every number in SlowWaveParams is an OAM choice (O) unless marked. Defaults are those frozen
after development on the HMC development nights (see docs/validation/depth_stage_g1_hmc.md).

Offline implementation: zero-phase filters over a whole record. A streaming version must be
shown to give the same labels before it is used in the monitor.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy import ndimage, signal

OCULAR, STEP, CANDIDATE = "OCULAR", "STEP", "CANDIDATE"

RESEARCH_NOTICE = ("Research display only. Not a measure of depth of anaesthesia or conscious state. "
                   "Reads light through most of anaesthesia on the BIS sensor (14 Dec 2026).")

# Flat signal (a dead or disconnected input). Added 14 Dec 2026, after the G1 and G1b results, which
# were produced without it. Kept out of SlowWaveParams so that the frozen parameter files still match.
FLAT_SD_UV = 1.0          # slow-band standard deviation below this is "flat"
FLAT_WINDOW_S = 4.0       # length of the running window for the per-sample flat mask


@dataclass(frozen=True)
class SlowWaveParams:
    slow_band: tuple = (0.5, 4.0)        # Hz, wave detection
    wide_band: tuple = (0.1, 30.0)       # Hz, shape tests only; the low edge must not turn a blink biphasic
    hf_band: tuple = (25.0, 45.0)        # Hz, used ONLY to delete movement-contaminated samples
    min_period_s: float = 0.25           # 4 Hz
    max_period_s: float = 2.0            # 0.5 Hz
    a_any: float = 40.0                  # uV p-p, low-grade wave; also the smallest wave examined
    a_high: float = 75.0                 # uV p-p, 0.5-2 Hz: "high" delta (decision 3.6; AASM/R&K)
    a_e: float = 100.0                   # uV p-p, 0.5-3 Hz: Kugler's E amplitude (K)
    high_fmax: float = 2.0
    e_fmax: float = 3.0
    # shape: ocular-type transient
    flank_s: float = 0.25                # margin either side of the wave for the shape segment
    unipolarity_min: float = 0.6
    lobe_max_ms: float = 400.0
    isolation_min: float = 4.0
    background_s: float = 4.0            # background measured this long either side of the wave
    ocular_pad_s: float = 0.1
    # shape: step-type transient
    rise_frac_max: float = 0.10          # a sinusoid gives 0.30
    # shape: positive-dominant wave (exploratory, off by default; see docs/validation/depth_stage_g1_hmc.md)
    polarity_max: float = float("inf")   # (max + min) / (max - min) on the slow band; >= this is removed
    # run rule
    run_min_waves: int = 3
    run_max_gap_s: float = 0.5
    run_cv_max: float = 0.5
    run_member_min_pp: float = 40.0      # a run is made of waves at least this large
    # hard faults and movement
    abs_limit: float = 250.0             # uV
    step_limit: float = 150.0            # uV within step_ms
    step_ms: float = 20.0
    fault_pad_s: float = 0.5
    hf_ratio: float = 5.0                # envelope above this multiple of its running median
    hf_median_s: float = 30.0
    move_pad_s: float = 0.5
    # epoch
    usable_min: float = 0.5
    # bilateral agreement (two-channel use only)
    bi_overlap_min: float = 0.5
    bi_ratio: tuple = (0.5, 2.0)
    bi_r_min: float = 0.7


@dataclass
class Wave:
    start: int          # sample index of the positive-going zero crossing that opens the wave
    end: int            # sample index of the next positive-going zero crossing
    freq: float         # Hz
    pp: float           # uV peak-to-peak on the slow band
    label: str = ""     # OCULAR / STEP / CANDIDATE; "" if not examined (below a_any)
    cortical: bool = False
    pol: float = 0.0    # (max + min) / (max - min) on the slow band: +1 all positive, -1 all negative

    def duration_s(self, fs):
        return (self.end - self.start) / fs


def bandpass(x, lo, hi, fs, order=2):
    sos = signal.butter(order, [lo, hi], "bandpass", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, np.asarray(x, float))


def detect_waves(slow, fs, p: SlowWaveParams = SlowWaveParams()):
    """Waves between successive positive-going zero crossings of the slow-band signal.

    Keeps periods of min_period_s..max_period_s (0.5-4 Hz by default) and measures the
    peak-to-peak amplitude inside each wave.
    """
    slow = np.asarray(slow, float)
    neg = slow < 0
    zc = np.flatnonzero(neg[:-1] & ~neg[1:]) + 1
    waves = []
    if len(zc) < 2:
        return waves
    mx = np.maximum.reduceat(slow, zc)[:-1]
    mn = np.minimum.reduceat(slow, zc)[:-1]
    for a, b, hi, lo in zip(zc[:-1], zc[1:], mx, mn):
        period = (b - a) / fs
        if p.min_period_s <= period <= p.max_period_s:
            waves.append(Wave(int(a), int(b), 1.0 / period, float(hi - lo)))
    return waves


def background_pp(wide, w: Wave, fs, p: SlowWaveParams = SlowWaveParams(), bad=None):
    """Peak-to-peak size of the wide-band background in the seconds either side of a wave.

    The 10th-90th percentile range, scaled so that a sinusoid returns its peak-to-peak value.
    Returns nan if less than 1 s of usable background exists.
    """
    n, m, g = len(wide), int(p.background_s * fs), int(p.flank_s * fs)
    lo = slice(max(0, w.start - g - m), max(0, w.start - g))
    hi = slice(min(n, w.end + g), min(n, w.end + g + m))
    seg = np.concatenate((wide[lo], wide[hi]))
    if bad is not None:
        seg = seg[~np.concatenate((bad[lo], bad[hi]))]
    if len(seg) < fs:
        return float("nan")
    q10, q90 = np.percentile(seg, [10, 90])
    return float((q90 - q10) / 0.951)


def shape_metrics(w: Wave, wide, fs, p: SlowWaveParams = SlowWaveParams()):
    """Unipolarity, half-height width of the dominant lobe (ms), and fastest-flank rise fraction.

    Measured on the wide-band signal: a 0.5-4 Hz filter turns a blink into a biphasic wavelet.
    """
    g = int(p.flank_s * fs)
    a, b = max(0, w.start - g), min(len(wide), w.end + g)
    seg = np.asarray(wide[a:b], float)
    flanks = np.concatenate((seg[: w.start - a], seg[len(seg) - (b - w.end):])) if (w.start - a) + (b - w.end) > 0 else seg
    seg = seg - np.median(flanks)
    pos, neg = np.clip(seg, 0, None).sum(), np.clip(-seg, 0, None).sum()
    unipolarity = abs(pos - neg) / (pos + neg) if pos + neg > 0 else 0.0
    k = int(np.argmax(np.abs(seg)))
    half = 0.5 * abs(seg[k])
    same = (seg * np.sign(seg[k])) >= half
    i = k
    while i > 0 and same[i - 1]:
        i -= 1
    j = k
    while j < len(seg) - 1 and same[j + 1]:
        j += 1
    lobe_ms = 1000.0 * (j - i + 1) / fs
    # fastest flank: the shortest time in which the signal crosses 80% of the segment's range
    # (the 10-90% rise of its steepest flank). A sinusoid gives 0.30 of its period.
    target = 0.8 * (seg.max() - seg.min())
    rise_frac = 1.0
    if target > 0:
        for k in range(1, len(seg)):
            if np.abs(seg[k:] - seg[:-k]).max() >= target:
                rise_frac = k / fs * w.freq
                break
    return float(unipolarity), float(lobe_ms), float(rise_frac)


def shape_label(w: Wave, wide, background, fs, p: SlowWaveParams = SlowWaveParams()):
    """OCULAR (blink / vertical eye movement type), STEP (saccade or electrode pop) or CANDIDATE."""
    unipolarity, lobe_ms, rise_frac = shape_metrics(w, wide, fs, p)
    isolation = w.pp / background if background and np.isfinite(background) and background > 0 else 0.0
    if unipolarity >= p.unipolarity_min and lobe_ms <= p.lobe_max_ms and isolation >= p.isolation_min:
        return OCULAR
    if rise_frac <= p.rise_frac_max:
        return STEP
    return CANDIDATE


def group_runs(waves, fs, max_gap_s):
    """Split time-ordered waves into groups whose members abut (gap <= max_gap_s)."""
    runs, cur = [], []
    for w in waves:
        if cur and (w.start - cur[-1].end) / fs > max_gap_s:
            runs.append(cur)
            cur = []
        cur.append(w)
    if cur:
        runs.append(cur)
    return runs


def run_rule(candidates, fs, p: SlowWaveParams = SlowWaveParams()):
    """Return (cortical, isolated): waves in a run of >= run_min_waves abutting waves with
    period CV <= run_cv_max, and the rest. Isolated waves are removed as data by the caller."""
    cortical, isolated = [], []
    for run in group_runs(candidates, fs, p.run_max_gap_s):
        periods = np.array([1.0 / w.freq for w in run])
        ok = len(run) >= p.run_min_waves and periods.std() / periods.mean() <= p.run_cv_max
        (cortical if ok else isolated).extend(run)
    return cortical, isolated


def hard_fault_mask(x, fs, p: SlowWaveParams = SlowWaveParams()):
    x = np.asarray(x, float)
    k = max(1, int(round(p.step_ms * fs / 1000.0)))
    bad = np.abs(x) > p.abs_limit
    step = np.zeros(len(x), bool)
    step[k:] = np.abs(x[k:] - x[:-k]) > p.step_limit
    bad |= step
    return _dilate(bad, int(p.fault_pad_s * fs))


def flat_mask(slow, fs):
    """Samples where the slow band is flat: running standard deviation over FLAT_WINDOW_S below
    FLAT_SD_UV. Flat time is treated as a hard fault, so it is removed as data and a window that
    is mostly flat is INVALID. Without this a dead input has no waves and would read A-B1.

    A real EEG this quiet in 0.5-4 Hz (deep suppression) is also removed; the stage for that is F,
    which this module does not assign."""
    slow = np.asarray(slow, float)
    k = min(len(slow), max(1, int(round(FLAT_WINDOW_S * fs))))
    if k < 2:
        return np.ones(len(slow), bool)
    m1 = ndimage.uniform_filter1d(slow, k, mode="nearest")
    m2 = ndimage.uniform_filter1d(slow * slow, k, mode="nearest")
    return np.sqrt(np.maximum(m2 - m1 * m1, 0.0)) < FLAT_SD_UV


def movement_burst_mask(x, fs, p: SlowWaveParams = SlowWaveParams()):
    """Samples where the 25-45 Hz envelope exceeds hf_ratio times its running median.

    Used only to delete coincident slow waves. It never changes a stage by its presence or
    absence other than by removing time."""
    hf = np.abs(signal.hilbert(bandpass(x, *p.hf_band, fs)))
    blk = max(1, int(fs // 8))
    n = len(hf) // blk
    if n < 3:
        return np.zeros(len(x), bool)
    env = hf[: n * blk].reshape(n, blk).mean(1)
    med = ndimage.median_filter(env, size=int(p.hf_median_s * fs / blk) | 1, mode="nearest")
    burst = np.repeat(env > p.hf_ratio * med, blk)
    return np.concatenate((burst, np.zeros(len(x) - len(burst), bool)))


def _dilate(mask, k):
    if k <= 0 or not mask.any():
        return mask
    return ndimage.binary_dilation(mask, structure=np.ones(2 * k + 1, bool))


@dataclass
class Analysis:
    fs: float
    waves: list            # every wave >= a_any, with label and cortical flag
    bad: np.ndarray        # samples removed as data
    any_: np.ndarray       # samples inside a cortical wave meeting each tier
    high: np.ndarray
    e: np.ndarray
    unguarded_high: np.ndarray   # >= a_high, 0.5-2 Hz waves with no shape, run or movement guard
    slow: np.ndarray = None      # the slow-band signal, kept for the window-level flat check


def analyse(x, fs, p: SlowWaveParams = SlowWaveParams(), partner=None):
    """Label every slow wave in one channel and build per-sample masks.

    partner: optional second frontal channel. If given, a wave must have a CANDIDATE partner
    (bilateral agreement, section 2.3) or it is removed. HMC has one frontal channel, so G1
    runs without it.
    """
    x = np.asarray(x, float)
    n = len(x)
    slow, wide = bandpass(x, *p.slow_band, fs), bandpass(x, *p.wide_band, fs)
    fault = hard_fault_mask(x, fs, p) | flat_mask(slow, fs)
    burst = movement_burst_mask(x, fs, p)
    bad = fault.copy()
    waves = [w for w in detect_waves(slow, fs, p) if w.pp >= p.a_any]
    unguarded_high = np.zeros(n, bool)
    pad_o, pad_m = int(p.ocular_pad_s * fs), int(p.move_pad_s * fs)
    candidates = []
    for w in waves:
        seg = slow[w.start:w.end]
        w.pol = float((seg.max() + seg.min()) / (seg.max() - seg.min()))
        if w.pp >= p.a_high and w.freq <= p.high_fmax and not fault[w.start:w.end].any():
            unguarded_high[w.start:w.end] = True
        if fault[w.start:w.end].any():
            w.label = "FAULT"
            continue
        if burst[w.start:w.end].any():
            w.label = "MOVEMENT"
            bad[max(0, w.start - pad_m): w.end + pad_m] = True
            continue
        w.label = shape_label(w, wide, background_pp(wide, w, fs, p, fault), fs, p)
        if w.label == CANDIDATE and np.isfinite(p.polarity_max):
            if w.pol >= p.polarity_max:
                w.label = "POSITIVE"
        if w.label == CANDIDATE:
            candidates.append(w)
        else:
            bad[max(0, w.start - pad_o): w.end + pad_o] = True
    if partner is not None:
        other = analyse(partner, fs, p)
        slow_r = bandpass(partner, *p.slow_band, fs)
        kept = []
        for w in candidates:
            m = match_bilateral(w, other.waves, slow, slow_r, fs, p)
            if m is None:
                w.label = "UNILATERAL"
                bad[w.start:w.end] = True
            else:
                w.pp = min(w.pp, m.pp)          # one loud channel cannot carry a wave over a threshold
                kept.append(w)
        bad |= other.bad
        candidates = [w for w in kept if w.pp >= p.a_any]
    members = [w for w in candidates if w.pp >= p.run_member_min_pp]
    cortical, isolated = run_rule(members, fs, p)
    for w in isolated:
        w.label = "ISOLATED"
        bad[w.start:w.end] = True
    for w in candidates:
        if w.pp < p.run_member_min_pp:          # too small to be a run member: neither counted nor removed
            w.label = "SMALL"
    any_, high, e = (np.zeros(n, bool) for _ in range(3))
    for w in cortical:
        w.cortical = True
        any_[w.start:w.end] = True
        if w.pp >= p.a_high and w.freq <= p.high_fmax:
            high[w.start:w.end] = True
        if w.pp >= p.a_e and w.freq <= p.e_fmax:
            e[w.start:w.end] = True
    for m in (any_, high, e):
        m &= ~bad
    return Analysis(fs, waves, bad, any_, high, e, unguarded_high, slow)


def match_bilateral(w: Wave, others, slow_l, slow_r, fs, p: SlowWaveParams = SlowWaveParams()):
    """The CANDIDATE wave on the other channel that agrees with w, or None.

    Agreement: overlap >= bi_overlap_min of the shorter wave, amplitude ratio within bi_ratio,
    and correlation of the two slow-band signals over w of at least bi_r_min."""
    for o in others:
        if o.end <= w.start:
            continue
        if o.start >= w.end:
            break
        if o.label != CANDIDATE and o.label not in ("ISOLATED", "SMALL"):
            continue
        ov = min(w.end, o.end) - max(w.start, o.start)
        if ov < p.bi_overlap_min * min(w.end - w.start, o.end - o.start):
            continue
        if not p.bi_ratio[0] <= w.pp / o.pp <= p.bi_ratio[1]:
            continue
        a, b = slow_l[w.start:w.end], slow_r[w.start:w.end]
        if a.std() == 0 or b.std() == 0 or np.corrcoef(a, b)[0, 1] < p.bi_r_min:
            continue
        return o
    return None


def window_features(an: Analysis, a: int, b: int, p: SlowWaveParams = SlowWaveParams()):
    """Coverage fractions over samples [a, b). None means INVALID: too little usable time, or a
    flat window (slow-band standard deviation below FLAT_SD_UV). A flat window is never A-B1."""
    usable = (b - a) - int(an.bad[a:b].sum())
    if usable < p.usable_min * (b - a):
        return None
    if an.slow is not None and b > a and float(np.std(an.slow[a:b])) < FLAT_SD_UV:
        return None
    return dict(c_any=an.any_[a:b].sum() / usable, c_high=an.high[a:b].sum() / usable,
                c_E=an.e[a:b].sum() / usable, usable=usable / (b - a))


SLOW_ORDER = ["<D0", "D0", "D1", "D2", "E"]


def raw_slow_stage(f):
    """The slow-wave part of raw_stage (section 2.8). Theta, beta and burst suppression are not
    used here: "<D0" covers A-B1 and B2-C, and F is outside this module."""
    if f is None:
        return "INVALID"
    if f["c_E"] >= 0.80:
        return "E"
    if f["c_high"] >= 0.50:
        return "D2"
    if f["c_high"] >= 0.30:
        return "D1"
    if f["c_high"] >= 0.10:
        return "D0"
    return "<D0"


def with_params(**kw):
    return replace(SlowWaveParams(), **kw)


# ---------------------------------------------------------------------------------------------
# Ocular flag and the "depth withheld" state (gate G1b)
#
# Decision of 14 Dec 2026 (plans/depth-stage-decision-ocular-withhold.md): in frontal-only mode
# D0-E is not displayed while ocular activity is detected. The flag only withholds. It never
# lowers a stage: a withheld window is its own state, like INVALID, and cannot display as
# A-B1 or B2-C. Thresholds were developed on the 67 HMC development nights and frozen in
# analysis/sleepedf_g1b_frozen.json. The flag reads the one frontal channel through the wave
# list; waves deleted for a 25-45 Hz burst (MOVEMENT) are left out of it, so nothing above
# 20 Hz reaches the flag.
# ---------------------------------------------------------------------------------------------

WITHHELD, INVALID = "WITHHELD", "INVALID"
LIGHT = ["A-B1", "B2-C"]
DEEP = ["D0", "D1", "D2", "E"]
DISPLAY_ORDER = LIGHT + DEEP                      # light -> deep


@dataclass(frozen=True)
class OcularFlagParams:
    context_s: float = 40.0        # the flag looks at the window and this long before it
    pol_min: float = -0.08         # amplitude-weighted mean polarity of waves at or above this: flag
    removed_min: float = 0.40      # share of wave time not counted as cortical at or above this: flag
    sharp_min: float = 0.10        # share of waves labelled STEP or OCULAR at or above this: flag
    theta_band: tuple = (4.0, 7.5)
    theta_pp: float = 20.0         # uV peak-to-peak equivalent
    theta_cov_min: float = 0.30
    c_any_min: float = 0.10
    beta_min_db: float = 3.0


class FlagIndex:
    """Prefix sums over the wave list so that the flag for any window costs two searches."""

    def __init__(self, an: Analysis):
        ws = [w for w in an.waves if w.label not in ("FAULT", "MOVEMENT")]
        self.start = np.array([w.start for w in ws], np.int64)
        self.end = np.array([w.end for w in ws], np.int64)
        pp = np.array([w.pp for w in ws], float)
        dur = (self.end - self.start).astype(float)
        cols = [pp, pp * np.array([w.pol for w in ws], float), dur,
                dur * np.array([w.cortical for w in ws], float),
                np.array([w.label in (STEP, OCULAR) for w in ws], float), np.ones(len(ws))]
        self.cum = np.vstack([np.concatenate(([0.0], np.cumsum(c))) for c in cols])

    def features(self, a, b):
        """(polarity, removed share, sharp share) of waves overlapping samples [a, b); None if there are none."""
        i, j = np.searchsorted(self.end, a, side="right"), np.searchsorted(self.start, b, side="left")
        if j <= i:
            return None
        pp, ppol, dur, dcor, sharp, n = self.cum[:, j] - self.cum[:, i]
        return ppol / pp, 1.0 - dcor / dur, sharp / n


def ocular_flag(index: FlagIndex, a, b, fs, fp: OcularFlagParams = OcularFlagParams()):
    """True if ocular activity may be present in window [a, b) or the context before it.

    Tuned for sensitivity: a false alarm costs availability, not safety. With no waves to
    judge, the flag is set."""
    f = index.features(a - int(fp.context_s * fs), b)
    if f is None:
        return True
    pol, removed, sharp = f
    return bool(pol >= fp.pol_min or removed >= fp.removed_min or sharp >= fp.sharp_min)


def theta_mask(x, fs, fp: OcularFlagParams = OcularFlagParams()):
    """Samples where the 4-7.5 Hz envelope exceeds theta_pp peak-to-peak equivalent."""
    return np.abs(signal.hilbert(bandpass(x, *fp.theta_band, fs))) >= fp.theta_pp / 2.0


def light_stage(c_any, theta_cov, beta_db=None, fp: OcularFlagParams = OcularFlagParams()):
    """A-B1 or B2-C (response section 2.8). beta_db None means not assessable or not used."""
    if theta_cov >= fp.theta_cov_min or c_any >= fp.c_any_min or (beta_db is not None and beta_db >= fp.beta_min_db):
        return "B2-C"
    return "A-B1"


def raw_state(slow_stage, light, flag):
    """Raw state of one window in frontal-only mode.

    slow_stage: output of raw_slow_stage. light: "A-B1" or "B2-C". flag: ocular flag.
    The flag acts only on D0-E, and only by replacing it with WITHHELD."""
    if slow_stage == INVALID:
        return INVALID
    if slow_stage in DEEP:
        return WITHHELD if flag else slow_stage
    return light


def displayed_state(history):
    """The 60 s display rule with the withheld state. history: raw states of the last 60 s.

    More than half INVALID: INVALID. Any window that really was light: the lightest of those
    (lightening is immediate). Otherwise any WITHHELD: WITHHELD. Otherwise the lightest of
    D0-E. WITHHELD is never turned into a light stage; a D-E display needs 60 s free of it."""
    history = list(history)
    if not history or history.count(INVALID) > len(history) / 2:
        return INVALID
    lights = [s for s in history if s in LIGHT]
    if lights:
        return min(lights, key=DISPLAY_ORDER.index)
    if WITHHELD in history:
        return WITHHELD
    return min((s for s in history if s in DEEP), key=DISPLAY_ORDER.index)
