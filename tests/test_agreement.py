# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Agreement statistics checked against hand-worked examples."""
import numpy as np
import pytest
from oam import agreement as ag


# --- Pk (Smith, Dutton & Smith 1996) --------------------------------------------
def test_pk_perfect_reversed_and_chance():
    assert ag.prediction_probability([1, 2, 3], [0, 1, 2])["pk"] == 1.0
    assert ag.prediction_probability([3, 2, 1], [0, 1, 2])["pk"] == 0.0
    assert ag.prediction_probability([5, 5], [0, 1])["pk"] == 0.5


def test_pk_hand_example_with_ties():
    # states 0,0,1 with indicator 1,2,2. Pairs across states: (1 vs 2) concordant,
    # (2 vs 2) indicator tie. Pk = (1 + 0.5) / 2 = 0.75. The state-tied pair (1,2 both
    # state 0) is excluded.
    r = ag.prediction_probability([1, 2, 2], [0, 0, 1])
    assert (r["n_concordant"], r["n_discordant"], r["n_ind_ties"], r["n_pairs"]) == (1, 0, 1, 2)
    assert r["pk"] == pytest.approx(0.75)


def test_pk_hand_example_mixed():
    # states 0,0,1,1 with indicator 1,3,2,2: (1,2)c x2, (3,2)d x2 -> 0.5
    r = ag.prediction_probability([1, 3, 2, 2], [0, 0, 1, 1])
    assert (r["n_concordant"], r["n_discordant"], r["n_ind_ties"]) == (2, 2, 0)
    assert r["pk"] == 0.5


def test_pk_matches_brute_force():
    rng = np.random.default_rng(1)
    x = rng.integers(0, 6, 60).astype(float)
    s = rng.integers(0, 4, 60)
    c = d = t = 0
    for i in range(60):
        for j in range(60):
            if s[i] < s[j]:
                c += x[i] < x[j]
                d += x[i] > x[j]
                t += x[i] == x[j]
    r = ag.prediction_probability(x, s)
    assert (r["n_concordant"], r["n_discordant"], r["n_ind_ties"]) == (c, d, t)


# --- Bland-Altman, repeated measures (Bland & Altman 2007) -------------------------
def test_ba_hand_example_equal_n():
    # two subjects, two differences each: A = 1, 3 ; B = 5, 7
    # overall mean 4; subject means 2, 6; MS_within = (1+1+1+1)/(4-2) = 2;
    # MS_between = 2*(4+4)/(2-1) = 16; divisor = n = 2 -> var_b = (16-2)/2 = 7;
    # total SD = sqrt(7 + 2) = 3; limits 4 +/- 5.88.
    r = ag.ba_repeated([1, 3, 5, 7], ["A", "A", "B", "B"])
    assert r["bias"] == 4
    assert r["sd_within"] == pytest.approx(np.sqrt(2))
    assert r["sd_between"] == pytest.approx(np.sqrt(7))
    assert r["sd_total"] == pytest.approx(3.0)
    assert (r["loa_lower"], r["loa_upper"]) == pytest.approx((4 - 5.88, 4 + 5.88))


def test_ba_unequal_n_divisor():
    # n = (1, 3): N=4, sum n^2 = 10, divisor = (16-10)/(1*4) = 1.5
    d = [10.0, 0.0, 2.0, 4.0]
    s = [0, 1, 1, 1]
    # means: 10 and 2; overall mean 4; MS_w = (4+0+4)/(4-2) = 4
    # MS_b = (1*36 + 3*4)/1 = 48; var_b = (48-4)/1.5 = 29.333
    r = ag.ba_repeated(d, s)
    assert r["sd_between"] ** 2 == pytest.approx(44 / 1.5)
    assert r["sd_within"] ** 2 == pytest.approx(4)


def test_ba_single_subject_reduces_to_ordinary():
    d = np.random.default_rng(0).normal(2, 5, 500)
    r = ag.ba_repeated(d, np.zeros(500))
    assert r["sd_total"] == pytest.approx(np.std(d, ddof=1))
    assert r["sd_between"] == 0


def test_cluster_bootstrap_covers_true_bias():
    rng = np.random.default_rng(2)
    subj = np.repeat(np.arange(30), 40)
    offs = rng.normal(0, 3, 30)[subj]
    d = 1.0 + offs + rng.normal(0, 2, subj.size)
    lo, hi = ag.cluster_bootstrap_ci(lambda a, lab: ag.ba_repeated(a, lab)["bias"], d,
                                     subject=subj, n_boot=400, seed=1)
    assert lo < 1.0 < hi and hi - lo < 4


# --- bands and kappa ---------------------------------------------------------------
def test_bands_edges():
    assert list(ag.bands([0, 39.9, 40, 59.9, 60, 80, 100])) == [0, 0, 1, 1, 2, 3, 3]


def test_weighted_kappa_hand_example():
    m = np.array([[10, 0], [0, 10]])
    assert ag.weighted_kappa(m) == pytest.approx(1.0)
    # 2x2 with 2 categories: linear and quadratic weights coincide with Cohen's kappa.
    m = np.array([[20, 5], [10, 15]])          # po = 0.7, pe = (25*30 + 25*20)/2500 = 0.5
    assert ag.weighted_kappa(m) == pytest.approx(0.4)
    assert ag.weighted_kappa(m, "quadratic") == pytest.approx(0.4)
    assert ag.confusion([0, 1, 1], [0, 0, 1], k=2).tolist() == [[1, 0], [1, 1]]
