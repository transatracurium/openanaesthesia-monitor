# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Synthetic EEG for tests and hardware-free demos. NOT physiological ground truth:
band-limited noise whose spectra loosely mimic published awake/sedated/GA/burst-suppression
patterns, so that algorithms can be exercised and compared."""
import numpy as np
from scipy import signal

# state -> {band(Hz): rms uV}; plus white-noise floor
_STATES = {
    "awake":    {(0.5, 4): 12, (4, 8): 10, (8, 12): 12, (13, 30): 8, (30, 47): 6, "floor": 3.0},
    "sedated":  {(0.5, 4): 20, (4, 8): 10, (8, 12): 18, (13, 30): 14, (30, 47): 2.0, "floor": 0.8},
    "ga":       {(0.5, 4): 40, (4, 8): 12, (8, 12): 25, (13, 30): 4, (30, 47): 0.4, "floor": 0.3},
}


def _band(rng, fs, n, lo, hi, rms):
    sos = signal.butter(4, [lo, min(hi, fs / 2 * 0.95)], "band", fs=fs, output="sos")
    x = signal.sosfilt(sos, rng.normal(size=n + 2 * fs))[fs:fs + n]
    return x * rms / (x.std() + 1e-12)


def generate(state, seconds, fs=128, seed=0):
    """state in {'awake','sedated','ga','burst'} -> 1-D array in uV."""
    rng = np.random.default_rng(seed)
    n = int(seconds * fs)
    if state == "burst":
        x = rng.normal(0, 1.2, n)                       # suppressed baseline (<5 uV)
        t = 0
        while t < n:
            t += int(rng.uniform(3, 7) * fs)            # inter-burst interval
            L = int(rng.uniform(0.8, 1.8) * fs)
            if t + L >= n:
                break
            b = _band(rng, fs, L, 0.5, 12, 60) * np.hanning(L)
            x[t:t + L] += b
            t += L
        return x
    spec = _STATES[state]
    x = rng.normal(0, spec["floor"], n)
    for k, rms in spec.items():
        if k != "floor":
            x += _band(rng, fs, n, k[0], k[1], rms)
    return x


def schedule(plan, fs=128, seed=0):
    """plan = [(state, seconds), ...] -> concatenated uV signal."""
    return np.concatenate([generate(s, d, fs, seed + i) for i, (s, d) in enumerate(plan)])


def add_ksaw(x, fs, times_s, amp=80.0):
    """Insert sawtooth K-complex-like ramps (rising over 5 samples at 128 Hz) for detector tests."""
    x = x.copy()
    for t in times_s:
        i = int(t * fs)
        ramp = np.concatenate((np.zeros(fs // 2 - 5), np.arange(1, 6) * amp / 5))
        x[i:i + ramp.size] += ramp
    return x
