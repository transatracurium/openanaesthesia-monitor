# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
import numpy as np
import pytest
from oam import openibis as oi, openibis_reference as ref, synthetic as syn

PLAN = [("awake", 100), ("sedated", 100), ("ga", 100), ("burst", 100), ("ga", 60), ("awake", 40)]


@pytest.fixture(scope="module")
def eeg():
    return syn.add_ksaw(syn.schedule(PLAN), 128, [250, 262, 290, 330])


def test_engine_matches_literal_reference(eeg):
    a, r = oi.compute(eeg), ref.openibis(eeg)
    assert a["depth"].shape == r.shape
    assert np.array_equal(np.isfinite(a["depth"]), np.isfinite(r))
    np.testing.assert_allclose(a["depth"], r, atol=1e-6, equal_nan=True)
    assert a["sawtooth"].any(), "sawtooth detector never exercised by the test signal"
    assert a["epoch_suppressed"].any() and a["bsr"].max() > 50, "burst suppression never exercised"


def test_streaming_is_chunk_size_invariant(eeg):
    full = [r.depth for r in oi.OpenIBIS(0).push(eeg)]
    rng, eng, out, i = np.random.default_rng(3), oi.OpenIBIS(0), [], 0
    while i < len(eeg):
        k = int(rng.integers(1, 700))
        out += [r.depth for r in eng.push(eeg[i:i + k])]
        i += k
    np.testing.assert_allclose(out, full, atol=1e-9, equal_nan=True)


def test_state_ordering_and_bsr():
    d = oi.compute(syn.schedule(PLAN))
    m = lambda a, b: np.nanmean(d["depth"][int(a * 2):int(b * 2)])
    assert m(60, 100) > m(160, 200) > m(260, 300)             # awake > sedated > GA-like
    assert np.nanmean(d["bsr"][int(380 * 2):int(400 * 2)]) > 30


def test_flat_signal_gives_zero_and_bsr_100():
    d = oi.compute(np.random.default_rng(0).normal(0, 0.5, 128 * 150))
    assert d["bsr"][-1] == 100.0 and d["depth"][-1] == 0.0


def test_mixer_hand_values_from_listing():
    # sedation S-curve at its midpoint: 104.4 - 49.4/2
    assert oi.mix(-13.9, -40.0, 0.0, 0.0)["sedation_score"] == pytest.approx(79.7)
    m = oi.mix(np.array([-10.0]), np.array([-70.0]), np.array([0.0]), np.array([100.0]))
    assert m["bsr_score"][0] == 0 and m["bsr_weight"][0] == 1 and m["depth"][0] == 0
    # BSR = 50 -> bsr score 25, weight 1 -> output 25 regardless of EEG components
    assert oi.mix(-10.0, -30.0, 3.0, 50.0)["depth"] == pytest.approx(25.0)
    # general score at the linear-region lower end
    assert oi.mix(0, -60.89, 0, 0)["general_score"] == pytest.approx(-40.0)


def test_nan_components_follow_matlab_bound_semantics():
    """MATLAB min/max ignore NaN, so piecewise(NaN) -> yp(1): documented, not a bug."""
    nan = np.array([np.nan])
    assert oi.mix(nan, nan, nan, np.array([0.0]))["depth"][0] == 0.0
    assert oi.mix(nan, nan, nan, np.array([100.0]))["depth"][0] == 0.0       # bsr score at 100 = 0
    assert oi.mix(nan, nan, nan, np.array([60.0]))["depth"][0] == pytest.approx(20.0)  # 50-30


def test_warmup_and_invalidate():
    x = syn.generate("awake", 200)
    rows = oi.OpenIBIS().push(x)
    assert not any(r.valid for r in rows if r.t_data_end_s < 120)
    assert all(r.valid for r in rows if r.t_data_end_s > 125)
    e = oi.OpenIBIS(0); e.push(x[:128 * 60]); e.invalidate(10)
    rows = e.push(x[128 * 60:128 * 100])
    assert not rows[0].valid and rows[-1].valid
