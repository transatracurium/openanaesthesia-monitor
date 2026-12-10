# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
agreement.py - statistics for comparing an OAM index with a commercial index.

Implements the outcome measures in docs/validation/OAM_alpha_test_strategy_0.1_draft.md,
sections 7.4 and 7.4a. Each function is checked against hand-worked examples in
tests/test_agreement.py. None of this has been reviewed by a statistician yet.

* ba_repeated()   Bland-Altman limits of agreement for repeated measures per subject,
                  where the true value varies within a subject (Bland JM, Altman DG.
                  Stat Methods Med Res 2007;16:571-82, section 5; one-way ANOVA variance
                  components, unequal numbers of pairs per subject allowed).
* cluster_bootstrap_ci()  percentile CI resampling whole subjects (the subject is the
                  unit, because samples within a subject are autocorrelated).
* prediction_probability()  Pk (Smith WD, Dutton RC, Smith NT. Anesthesiology
                  1996;84:38-51): over all pairs of observations from DIFFERENT states,
                  Pk = (Pc + Ptx/2) / (Pc + Pd + Ptx), where Pc/Pd count pairs the
                  indicator orders the same/opposite way as the states and Ptx counts
                  pairs with tied indicator values. Pairs with tied states are excluded.
                  Convention: a higher indicator should mean a higher state.
* bands(), confusion(), weighted_kappa()  clinical-band agreement (item 2 of 7.4).
"""
from __future__ import annotations

import numpy as np

BAND_EDGES = (40.0, 60.0, 80.0)          # strategy 7.4 item 2: <40, 40-60, 60-80, >80
BAND_LABELS = ("<40", "40-60", "60-80", ">80")


def ba_repeated(diff, subject) -> dict:
    """Bias and 95% limits of agreement with subject as the unit.

    diff: paired differences (test - reference); subject: subject label for each.
    Returns bias (mean of all differences), within- and between-subject SDs of the
    differences, total SD = sqrt(sd_w^2 + sd_b^2), and the limits bias +/- 1.96 * SD.
    """
    d = np.asarray(diff, float)
    s = np.asarray(subject)
    ok = np.isfinite(d)
    d, s = d[ok], s[ok]
    subs, inv, n_i = np.unique(s, return_inverse=True, return_counts=True)
    k, N = len(subs), d.size
    if k < 1 or N < 2:
        raise ValueError("need at least two differences")
    means = np.bincount(inv, weights=d) / n_i
    bias = float(d.mean())
    ss_w = float(np.sum((d - means[inv]) ** 2))
    ms_w = ss_w / (N - k) if N > k else 0.0
    if k > 1:
        ms_b = float(np.sum(n_i * (means - bias) ** 2)) / (k - 1)
        divisor = (N ** 2 - np.sum(n_i.astype(float) ** 2)) / ((k - 1) * N)
        var_b = max((ms_b - ms_w) / divisor, 0.0)
    else:
        var_b = 0.0
    sd = float(np.sqrt(var_b + ms_w))
    return dict(bias=bias, sd_total=sd, sd_within=float(np.sqrt(ms_w)), sd_between=float(np.sqrt(var_b)),
                loa_lower=bias - 1.96 * sd, loa_upper=bias + 1.96 * sd, n_pairs=int(N), n_subjects=int(k))


def cluster_bootstrap_ci(stat, *arrays, subject, n_boot=2000, seed=0, level=0.95):
    """Percentile CI for stat(*arrays, subject) resampling subjects with replacement.

    Resampled subjects get new labels, so a subject drawn twice counts as two subjects.
    Returns (low, high), or (nan, nan) with fewer than two subjects.
    """
    subject = np.asarray(subject)
    arrays = [np.asarray(a) for a in arrays]
    subs = np.unique(subject)
    if len(subs) < 2:
        return float("nan"), float("nan")
    idx = {u: np.flatnonzero(subject == u) for u in subs}
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        pick = rng.choice(subs, size=len(subs), replace=True)
        rows = np.concatenate([idx[u] for u in pick])
        lab = np.concatenate([np.full(idx[u].size, j) for j, u in enumerate(pick)])
        try:
            vals.append(stat(*[a[rows] for a in arrays], lab))
        except ValueError:
            continue
    a = (1 - level) / 2
    return float(np.nanquantile(vals, a)), float(np.nanquantile(vals, 1 - a))


def prediction_probability(indicator, state) -> dict:
    """Smith et al. (1996) Pk. Returns dict(pk, n_concordant, n_discordant, n_ind_ties, n_pairs).

    Exact counts over all pairs with different states, computed by sorting
    (O(n log n) per pair of state levels), so long recordings are fine.
    """
    x = np.asarray(indicator, float)
    y = np.asarray(state, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    levels = np.unique(y)
    pc = pd = ptx = 0
    groups = [np.sort(x[y == lv]) for lv in levels]
    for i in range(len(levels)):
        lo = groups[i]
        for j in range(i + 1, len(levels)):
            hi = groups[j]
            # for each value in the lower state, count higher-state values above/equal/below it
            n_le = np.searchsorted(hi, lo, side="right")
            n_lt = np.searchsorted(hi, lo, side="left")
            pc += int(np.sum(hi.size - n_le))
            ptx += int(np.sum(n_le - n_lt))
            pd += int(np.sum(n_lt))
    tot = pc + pd + ptx
    pk = (pc + 0.5 * ptx) / tot if tot else float("nan")
    return dict(pk=float(pk), n_concordant=pc, n_discordant=pd, n_ind_ties=ptx, n_pairs=tot)


def bands(x, edges=BAND_EDGES) -> np.ndarray:
    """Band index 0..len(edges); value v goes in band i where edges[i-1] <= v < edges[i]."""
    return np.digitize(np.asarray(x, float), edges)


def confusion(a, b, k=len(BAND_EDGES) + 1) -> np.ndarray:
    """k x k counts, rows = a (test), columns = b (reference)."""
    m = np.zeros((k, k), int)
    np.add.at(m, (np.asarray(a, int), np.asarray(b, int)), 1)
    return m


def weighted_kappa(m, weights="linear") -> float:
    """Cohen's weighted kappa from a confusion matrix (linear or quadratic weights)."""
    m = np.asarray(m, float)
    k = m.shape[0]
    n = m.sum()
    if n == 0:
        return float("nan")
    i, j = np.indices((k, k))
    w = np.abs(i - j) / (k - 1) if weights == "linear" else ((i - j) / (k - 1)) ** 2
    expected = np.outer(m.sum(1), m.sum(0)) / n
    den = np.sum(w * expected)
    return float(1 - np.sum(w * m) / den) if den else float("nan")
