# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Cortical beta vs EMG (oam/beta.py) on synthetic EEG with a known beta rhythm."""
import numpy as np
from scipy import signal

from oam.beta import cortical_beta

FS = 250
T = np.arange(0, 30, 1 / FS)


def pink(seed, rms, chi=1.5):
    """1/f^chi background shaped in the frequency domain."""
    rng = np.random.default_rng(seed)
    spec = np.fft.rfft(rng.normal(0, 1, T.size))
    f = np.fft.rfftfreq(T.size, 1 / FS)
    spec[1:] /= f[1:] ** (chi / 2)
    spec[0] = 0
    x = np.fft.irfft(spec, T.size)
    return rms * x / np.std(x)


def beta_rhythm(seed, rms, band=(15.0, 19.0)):
    """Cortical beta: narrowband 15-19 Hz activity of the given rms."""
    x = signal.sosfiltfilt(signal.butter(4, band, "bandpass", fs=FS, output="sos"),
                           np.random.default_rng(seed).normal(0, 1, T.size))
    return rms * x / np.std(x)


def emg(seed, rms):
    e = signal.lfilter(*signal.butter(4, 20, "highpass", fs=FS), np.random.default_rng(seed).normal(0, 1, T.size))
    return e * rms / np.std(e)


def psd(x):
    return signal.welch(x, FS, nperseg=4 * FS)


def test_beta_rhythm_measured_and_emg_alone_gives_none():
    base = pink(1, 20)
    with_beta = cortical_beta(*psd(base + beta_rhythm(2, 3)), FS)
    without = cortical_beta(*psd(base), FS)
    assert with_beta.excess_db > 3 and abs(without.excess_db) < 1
    assert with_beta.cortical_uv2 > 5 * max(without.cortical_uv2, 0.05)
    only_emg = cortical_beta(*psd(base + emg(3, 4)), FS)
    assert abs(only_emg.excess_db) < 1              # EMG adds no beta rhythm


def test_cortical_beta_is_stable_when_emg_is_added():
    base = pink(4, 20) + beta_rhythm(5, 3)
    ref = cortical_beta(*psd(base), FS)
    for rms in (1.0, 2.0, 4.0, 8.0):
        r = cortical_beta(*psd(base + emg(6, rms)), FS)
        if r.assessable:
            # EMG must never ADD beta; it may make genuine beta read slightly lower (documented)
            assert ref.excess_db - 1.5 < r.excess_db <= ref.excess_db + 0.5, (rms, r.excess_db, ref.excess_db)


def test_heavy_emg_makes_beta_not_assessable():
    r = cortical_beta(*psd(pink(7, 10) + emg(8, 25)), FS)
    assert not r.assessable


def test_works_at_128_hz():
    t = np.arange(0, 30, 1 / 128)
    rng = np.random.default_rng(9)
    x = signal.resample_poly(pink(10, 20) + beta_rhythm(11, 3), 64, 125)[: t.size]
    f, p = signal.welch(x, 128, nperseg=512)
    assert cortical_beta(f, p, 128).excess_db > 3


def test_emg_never_creates_beta():
    # relative to the same background without EMG; the estimator's own noise on 30 s of a pure
    # 1/f background is about +-1 dB, so "beta present" thresholds must sit above ~1.5 dB
    for seed in range(5):
        base = pink(20 + seed, 20)
        ref = cortical_beta(*psd(base), FS).excess_db
        assert abs(ref) < 1.2
        for rms in (2.0, 4.0, 8.0, 16.0):
            assert cortical_beta(*psd(base + emg(30 + seed, rms)), FS).excess_db < ref + 0.5
