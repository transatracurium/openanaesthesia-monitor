# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Slow-wave detection, shape labels and the run rule (oam/slowwave.py) on synthetic signals.

Synthetic shapes only: these show the code does what the specification says, not that the
specification works on patients. See docs/validation/depth_stage_g1_hmc.md for real data.
"""
import numpy as np
import pytest
from scipy import signal

from oam import slowwave as sw

FS = 128
P = sw.SlowWaveParams()


def background(seconds, rms=6.0, seed=0):
    """Low-amplitude 1/f-like EEG background."""
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.standard_normal(int(seconds * FS)))
    x = signal.sosfiltfilt(signal.butter(2, [1.0, 30], "bandpass", fs=FS, output="sos"), x)
    return x / x.std() * rms


def delta(seconds, freq=1.2, pp=120.0):
    t = np.arange(int(seconds * FS)) / FS
    return 0.5 * pp * np.sin(2 * np.pi * freq * t)


def add_blink(x, at_s, amp=150.0, fwhm_s=0.2):
    t = np.arange(len(x)) / FS
    return x + amp * np.exp(-0.5 * ((t - at_s) / (fwhm_s / 2.355)) ** 2)


def add_saccade(x, at_s, amp=120.0, tau_s=1.0):
    t = np.arange(len(x)) / FS - at_s
    return x + np.where(t >= 0, amp * np.exp(-np.clip(t, 0, None) / tau_s), 0.0)


def emg(seconds, rms, seed=1):
    rng = np.random.default_rng(seed)
    x = signal.sosfiltfilt(signal.butter(4, 22, "highpass", fs=FS, output="sos"), rng.standard_normal(int(seconds * FS)))
    return x / x.std() * rms


def stage(x, a_s=10, b_s=30, **kw):
    an = sw.analyse(x, FS, P, **kw)
    return sw.raw_slow_stage(sw.window_features(an, a_s * FS, b_s * FS, P)), an


def test_detect_waves_measures_frequency_and_amplitude():
    waves = sw.detect_waves(delta(20, 1.0, 100.0), FS, P)
    assert len(waves) >= 17
    assert all(abs(w.freq - 1.0) < 0.05 and abs(w.pp - 100.0) < 2.0 for w in waves)


def test_detect_waves_ignores_periods_outside_half_to_four_hz():
    assert sw.detect_waves(delta(20, 0.3, 100.0), FS, P) == []
    assert sw.detect_waves(delta(20, 6.0, 100.0), FS, P) == []


def labels_near(an, at_s, tol_s=0.6):
    return {w.label for w in an.waves if w.start / FS - tol_s <= at_s <= w.end / FS + tol_s}


def test_blink_is_ocular_and_removed():
    x = add_blink(background(40), 20.0)
    s, an = stage(x)
    assert sw.OCULAR in labels_near(an, 20.0)
    assert an.bad[int(20.0 * FS)] and not an.any_.any()
    assert s == "<D0"


def test_saccade_is_step_and_removed():
    x = add_saccade(background(40), 20.0)
    s, an = stage(x)
    assert labels_near(an, 20.0) & {sw.STEP, sw.OCULAR, "MOVEMENT"}      # any removal label
    assert not an.high.any() and s == "<D0"


def test_continuous_delta_is_candidate_cortical_and_reads_e():
    x = delta(40) + background(40, rms=3.0)
    s, an = stage(x)
    inner = [w for w in an.waves if 5 * FS < w.start < 35 * FS]
    assert all(w.label == sw.CANDIDATE and w.cortical for w in inner)
    assert s == "E"


def test_run_rule_needs_three_abutting_waves_of_similar_period():
    mk = lambda a, per: sw.Wave(a, a + int(per * FS), 1.0 / per, 100.0, sw.CANDIDATE)   # noqa: E731
    run = [mk(i * FS, 1.0) for i in range(4)]
    lone = [mk(20 * FS, 1.0)]
    pair = [mk(30 * FS, 1.0), mk(31 * FS, 1.0)]
    irregular = [mk(40 * FS, 0.25), mk(int(40.25 * FS), 2.0), mk(int(42.25 * FS), 0.25)]
    cortical, isolated = sw.run_rule(run + lone + pair + irregular, FS, P)
    assert cortical == run
    assert isolated == lone + pair + irregular


def test_isolated_slow_wave_is_removed_not_counted():
    x = background(40)
    x[20 * FS:21 * FS] += 0.5 * 120.0 * np.sin(2 * np.pi * np.arange(FS) / FS)     # one biphasic wave, K-complex-like
    s, an = stage(x)
    assert not an.high.any() and s == "<D0"
    assert an.bad[int(20.5 * FS)]


def test_scattered_blinks_never_read_d0_or_deeper():
    x = background(60, seed=3)
    for t in (8.0, 11.5, 16.2, 19.0, 24.4, 27.1, 33.0, 36.8, 41.5, 44.2, 49.9):
        x = add_blink(x, t, amp=140.0)
    an = sw.analyse(x, FS, P)
    for a in range(5, 36, 5):
        assert sw.raw_slow_stage(sw.window_features(an, a * FS, (a + 20) * FS, P)) in ("<D0", "INVALID")


@pytest.mark.xfail(strict=True, reason="Known weakness: a regular train of blinks about 1 s apart is no longer isolated, "
                   "forms a run and passes as delta. Seen on real data too: docs/validation/depth_stage_g1_hmc.md")
def test_rhythmic_blink_train_never_reads_d0_or_deeper():
    x = background(60, seed=3)
    for t in np.arange(8.0, 52.0, 1.1):
        x = add_blink(x, t, amp=140.0)
    an = sw.analyse(x, FS, P)
    for a in range(5, 36, 5):
        assert sw.raw_slow_stage(sw.window_features(an, a * FS, (a + 20) * FS, P)) in ("<D0", "INVALID")


def test_polarity_rule_is_off_by_default_and_removes_positive_waves_when_on():
    x = background(60, seed=3)
    for t in np.arange(8.0, 52.0, 1.1):
        x = add_blink(x, t, amp=140.0)
    assert not np.isfinite(P.polarity_max)
    an = sw.analyse(x, FS, sw.with_params(polarity_max=0.2))
    assert not an.high.any()


def test_removed_time_leaves_numerator_and_denominator():
    """Artefact must not dilute coverage: half delta, half blink-filled, still reads as delta."""
    x = background(40, rms=3.0)
    x[10 * FS:20 * FS] += delta(10)
    for t in np.arange(20.8, 29.5, 0.9):
        x = add_blink(x, t, amp=160.0)
    an = sw.analyse(x, FS, P)
    f = sw.window_features(an, 10 * FS, 30 * FS, P)
    plain = sw.window_features(sw.analyse(background(40, rms=3.0) + np.r_[np.zeros(10 * FS), delta(10), np.zeros(20 * FS)], FS, P),
                               10 * FS, 30 * FS, P)
    assert f is None or f["c_high"] >= plain["c_high"]


def test_epoch_invalid_when_most_of_it_is_fault():
    x = background(40)
    x[10 * FS:25 * FS] = 400.0
    an = sw.analyse(x, FS, P)
    assert sw.window_features(an, 10 * FS, 30 * FS, P) is None
    assert sw.raw_slow_stage(None) == "INVALID"


def test_stationary_emg_changes_no_slow_stage():
    """EMG is never evidence of state: stationary activity above 20 Hz leaves D/E decisions alone."""
    for base in (delta(40) + background(40, rms=3.0), background(40), add_blink(background(40), 20.0),
                 delta(40, 1.0, 85.0) * (np.arange(40 * FS) % (4 * FS) < 2 * FS) + background(40, rms=3.0)):
        ref, _ = stage(base)
        for rms in (2.0, 5.0):
            got, _ = stage(base + emg(40, rms))
            assert got == ref


def test_emg_burst_can_only_delete():
    """A movement burst coinciding with delta removes time; it cannot make the stage deeper."""
    x = delta(40, 1.0, 85.0) * (np.arange(40 * FS) % (4 * FS) < 2 * FS) + background(40, rms=3.0)
    ref, _ = stage(x)
    burst = np.zeros(40 * FS)
    burst[18 * FS:20 * FS] = emg(2, 30.0)
    got, _ = stage(x + burst)
    order = sw.SLOW_ORDER
    assert got == "INVALID" or order.index(got) <= order.index(ref)


def test_bilateral_partner_required_when_second_channel_given():
    x = delta(40) + background(40, rms=3.0, seed=1)
    same = delta(40) + background(40, rms=3.0, seed=2)
    flat = background(40, rms=3.0, seed=2)
    assert stage(x, partner=same)[0] == "E"
    s, an = stage(x, partner=flat)
    assert not an.high.any() and s in ("<D0", "INVALID")


def test_smaller_channel_sets_bilateral_amplitude():
    x = delta(40, pp=120.0) + background(40, rms=2.0, seed=1)
    weak = delta(40, pp=60.0) + background(40, rms=2.0, seed=2)
    s, an = stage(x, partner=weak)
    assert an.any_.any() and not an.high.any()


def test_stage_boundaries():
    f = lambda c_high, c_e=0.0: dict(c_any=1.0, c_high=c_high, c_E=c_e)      # noqa: E731
    assert [sw.raw_slow_stage(f(v)) for v in (0.09, 0.10, 0.29, 0.30, 0.49, 0.50)] == ["<D0", "D0", "D0", "D1", "D1", "D2"]
    assert sw.raw_slow_stage(f(0.9, 0.79)) == "D2" and sw.raw_slow_stage(f(0.9, 0.80)) == "E"


# --- ocular flag and the withheld state (gate G1b) -------------------------------------------

SLOW = ["INVALID", "<D0", "D0", "D1", "D2", "E"]


def test_withheld_never_maps_to_a_light_stage_raw():
    """G1b endpoint P3, raw mapping: every combination of slow stage, light stage and flag."""
    for slow in SLOW:
        for light in sw.LIGHT:
            for flag in (False, True):
                got = sw.raw_state(slow, light, flag)
                if slow == "INVALID":
                    assert got == sw.INVALID
                elif slow == "<D0":
                    assert got == light                      # the flag does not touch light windows
                elif flag:
                    assert got == sw.WITHHELD and got not in sw.LIGHT
                else:
                    assert got == slow


def test_flag_never_lightens_a_window():
    """Setting the flag can only turn D0-E into WITHHELD; it never produces a different stage."""
    for slow in SLOW:
        for light in sw.LIGHT:
            off, on = sw.raw_state(slow, light, False), sw.raw_state(slow, light, True)
            assert on == off or (off in sw.DEEP and on == sw.WITHHELD)


def test_withheld_never_maps_to_a_light_stage_display():
    """G1b endpoint P3, display rule: exhaustive over all histories of length 1-5 from the 8 raw states."""
    import itertools
    states = sw.LIGHT + sw.DEEP + [sw.WITHHELD, sw.INVALID]
    for n in range(1, 6):
        for h in itertools.product(states, repeat=n):
            got = sw.displayed_state(h)
            if got in sw.LIGHT:
                assert got in h                              # a light display only if a window really was light
            if sw.WITHHELD in h and got in sw.DEEP:
                raise AssertionError(f"deep stage displayed with a withheld window in the last 60 s: {h}")
            if got in sw.DEEP:
                assert all(s in sw.DEEP or s == sw.INVALID for s in h)
                assert got == min((s for s in h if s in sw.DEEP), key=sw.DISPLAY_ORDER.index)


def test_display_rule_examples():
    W, I = sw.WITHHELD, sw.INVALID
    assert sw.displayed_state(["D1"] * 12 + [W]) == W
    assert sw.displayed_state([W] * 13) == W
    assert sw.displayed_state(["D2"] * 12 + ["D0"]) == "D0"
    assert sw.displayed_state([W] * 12 + ["B2-C"]) == "B2-C"         # lightening is immediate
    assert sw.displayed_state([I] * 7 + ["E"] * 6) == I
    assert sw.displayed_state([I] * 6 + [W] * 7) == W


def test_flag_set_for_blink_train_and_withholds_depth():
    x = background(80, seed=3)
    for t in np.arange(8.0, 72.0, 1.1):
        x = add_blink(x, t, amp=140.0)
    an = sw.analyse(x, FS, P)
    idx = sw.FlagIndex(an)
    a, b = 50 * FS, 70 * FS
    slow = sw.raw_slow_stage(sw.window_features(an, a, b, P))
    assert slow in sw.DEEP                                   # the G1 weakness: the train passes as delta
    assert sw.ocular_flag(idx, a, b, FS)
    assert sw.raw_state(slow, "B2-C", sw.ocular_flag(idx, a, b, FS)) == sw.WITHHELD


def test_flag_clear_for_negative_dominant_rhythmic_delta():
    t = np.arange(80 * FS) / FS
    ph = 2 * np.pi * 1.0 * t
    x = -60.0 * (np.cos(ph) + 0.35 * np.cos(2 * ph)) + background(80, rms=3.0)     # sharp negative, broad positive
    an = sw.analyse(x, FS, P)
    a, b = 50 * FS, 70 * FS
    assert sw.raw_slow_stage(sw.window_features(an, a, b, P)) in sw.DEEP
    assert not sw.ocular_flag(sw.FlagIndex(an), a, b, FS)


def test_flag_set_when_there_is_nothing_to_judge():
    an = sw.analyse(background(80, rms=2.0), FS, P)
    assert sw.ocular_flag(sw.FlagIndex(an), 50 * FS, 70 * FS, FS)


def test_flag_ignores_activity_above_20_hz():
    t = np.arange(80 * FS) / FS
    x = -60.0 * (np.cos(2 * np.pi * t) + 0.35 * np.cos(4 * np.pi * t)) + background(80, rms=3.0)
    ref = sw.ocular_flag(sw.FlagIndex(sw.analyse(x, FS, P)), 50 * FS, 70 * FS, FS)
    for rms in (2.0, 5.0):
        assert sw.ocular_flag(sw.FlagIndex(sw.analyse(x + emg(80, rms), FS, P)), 50 * FS, 70 * FS, FS) == ref


def test_light_stage_routes():
    assert sw.light_stage(0.0, 0.0) == "A-B1"
    assert sw.light_stage(0.10, 0.0) == "B2-C" and sw.light_stage(0.0, 0.30) == "B2-C"
    assert sw.light_stage(0.0, 0.0, beta_db=3.0) == "B2-C" and sw.light_stage(0.0, 0.0, beta_db=None) == "A-B1"


# --- flat signal: a dead input is INVALID, never A-B1 (14 Dec 2026) -------------------------
def _raw_states(x, partner=None):
    """Raw state of every 20 s window (5 s hop), with the flag as the scoring scripts compute it."""
    an = sw.analyse(x, FS, partner=partner)
    idx = sw.FlagIndex(an)
    out = []
    for b in range(20 * FS, len(x) + 1, 5 * FS):
        a = b - 20 * FS
        f = sw.window_features(an, a, b)
        slow = sw.raw_slow_stage(f)
        light = sw.light_stage(f["c_any"], 0.0) if f is not None else "A-B1"
        out.append(sw.raw_state(slow, light, sw.ocular_flag(idx, a, b, FS)))
    return an, out


@pytest.mark.parametrize("offset", [0.0, 37.5, -800.0])
def test_flat_signal_is_invalid_never_a_b1(offset):
    an, states = _raw_states(np.full(60 * FS, offset))
    assert an.bad.all()                               # scoring scripts that use the mask see it too
    assert states and set(states) == {sw.INVALID}
    assert sw.displayed_state(states[-13:]) == sw.INVALID


def test_nearly_flat_noise_below_one_microvolt_is_invalid():
    x = 0.3 * np.random.default_rng(3).standard_normal(60 * FS)
    assert set(_raw_states(x)[1]) == {sw.INVALID}


def test_quiet_real_background_is_not_flat():
    an, states = _raw_states(background(60))
    assert not sw.flat_mask(an.slow, FS).any()
    assert set(states) == {"A-B1"}


def test_dead_channel_beside_a_live_one():
    live, dead = background(60, seed=4), np.zeros(60 * FS)
    assert set(_raw_states(live)[1]) == {"A-B1"}      # the live channel alone is staged
    assert set(_raw_states(dead)[1]) == {sw.INVALID}  # the dead channel alone is not
    for x, partner in ((live, dead), (dead, live)):   # as a pair, a dead member invalidates the window
        assert set(_raw_states(x, partner=partner)[1]) == {sw.INVALID}


def test_signal_that_goes_dead_part_way():
    x = np.concatenate((delta(60) + background(60, seed=5), np.zeros(60 * FS)))
    _, states = _raw_states(x)
    t_end = np.arange(20, 121, 5)                     # window end times, s
    assert all(s == sw.INVALID for s, t in zip(states, t_end) if t >= 75)     # more than half dead
    assert all(s != sw.INVALID for s, t in zip(states, t_end) if t <= 60)
    assert "A-B1" not in [s for s, t in zip(states, t_end) if t > 60]         # dead time never reads lightest
