# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""EOG regression (oam/eog.py) on synthetic frontal EEG + EOG with a known ocular source."""
import numpy as np
from scipy import signal

from oam.eog import EogRegressor, bipolar_eog

FS = 250
T = np.arange(0, 300, 1 / FS)          # 5 min: the regressor's tau is 120 s


def bandpower(x, lo, hi):
    f, p = signal.welch(x, FS, nperseg=4 * FS)
    m = (f >= lo) & (f < hi)
    return np.sum(p[m]) * (f[1] - f[0])


def eye_sources(seed):
    """Horizontal saccades (smoothed steps) and vertical blinks, in uV at the eye."""
    rng = np.random.default_rng(seed)
    h = np.zeros(T.size)
    level = 0.0
    for t0 in np.sort(rng.uniform(0, T[-1], 120)):
        level = rng.uniform(-150, 150)
        h[T >= t0] = level
    h = signal.filtfilt(*signal.butter(2, 4, fs=FS), h)
    v = np.zeros(T.size)
    for t0 in rng.uniform(0, T[-1] - 1, 90):
        k = (T >= t0) & (T < t0 + 0.3)
        v[k] += 250 * np.sin(np.pi * (T[k] - t0) / 0.3)
    return h, v


def cortex(kind, seed):
    rng = np.random.default_rng(seed)
    if kind == "awake":            # low-amplitude, fast-ish, no slow waves
        x = signal.lfilter([1], [1, -0.5], rng.normal(0, 4, T.size))
    else:                          # anaesthetic: slow waves + frontal alpha
        x = 40 * np.sin(2 * np.pi * 0.9 * T + rng.uniform(0, 6)) + 12 * np.sin(2 * np.pi * 10 * T) + rng.normal(0, 2, T.size)
    return x


def montage(c1, c2, h, v, seed, cortical_leak=0.15):
    """Fp1, Fp2 and LOC, ROC, IO, with ocular spread and some cortical signal in the EOG."""
    rng = np.random.default_rng(seed)
    n = lambda s: rng.normal(0, s, T.size)
    eeg = np.vstack((c1 + 0.20 * h + 0.50 * v + n(1), c2 - 0.20 * h + 0.50 * v + n(1)))
    loc = h + 0.3 * v + cortical_leak * c1 + n(2)
    roc = -h + 0.3 * v + cortical_leak * c2 + n(2)
    io = -0.8 * v + cortical_leak * 0.5 * (c1 + c2) + n(2)
    so = 0.8 * v + cortical_leak * 0.5 * (c1 + c2) + n(2)    # dedicated supraorbital electrode
    return eeg, bipolar_eog(loc, roc, io, so)


def hp(x):
    return signal.sosfilt(signal.butter(2, 0.3, "highpass", fs=FS, output="sos"), x)


def test_removes_eye_movements_from_awake_eeg():
    h, v = eye_sources(1)
    c1, c2 = cortex("awake", 2), cortex("awake", 3)
    eeg, eog = montage(c1, c2, h, v, 4)
    clean = EogRegressor(FS, 2, 2).push(eeg, eog)
    late = T > 120                                      # after the covariance has built up
    for i, c in enumerate((c1, c2)):
        ocular_before = bandpower(hp(eeg[i])[late] - hp(c)[late], 0.5, 3.5)
        ocular_after = bandpower(clean[i][late] - hp(c)[late], 0.5, 3.5)
        assert ocular_after < 0.1 * ocular_before                  # > 90 % of ocular delta removed
        assert np.corrcoef(clean[i][late], hp(c)[late])[0, 1] > 0.9


def test_paralysed_patient_cortical_slow_waves_are_kept():
    # no eye movement (paralysed): only cortical signal leaks into the EOG channels
    zero = np.zeros(T.size)
    c1, c2 = cortex("ga", 5), cortex("ga", 6)
    eeg, eog = montage(c1, c2, zero, zero, 7)
    clean = EogRegressor(FS, 2, 2).push(eeg, eog)
    late = T > 120
    for i in range(2):
        ratio = bandpower(clean[i][late], 0.5, 3.5) / bandpower(hp(eeg[i])[late], 0.5, 3.5)
        assert 0.9 < ratio < 1.1, ratio      # paralysed: cortical slow waves essentially untouched


def test_report_cortical_loss_from_bidirectional_contamination(capsys):
    # documents the known limit: how much genuine cortical delta regression removes when the
    # EOG electrodes also pick up frontal EEG (15 % leak), with and without eye movements
    out = {}
    for eyes in (False, True):
        h, v = eye_sources(8) if eyes else (np.zeros(T.size), np.zeros(T.size))
        c1, c2 = cortex("ga", 9), cortex("ga", 10)
        eeg, eog = montage(c1, c2, h, v, 11)
        clean = EogRegressor(FS, 2, 2).push(eeg, eog)
        late = T > 120
        kept = bandpower(clean[0][late] - 0, 0.5, 3.5)
        true = bandpower(hp(c1)[late], 0.5, 3.5)
        out[eyes] = kept / true
    print("cortical delta kept (fraction of true):", {k: round(v, 3) for k, v in out.items()})
    assert out[False] > 0.9                  # no eye movements: nothing removed
    assert 0.7 < out[True] < 1.3             # with eye movements: modest cortical loss/gain


def test_chunk_size_invariance():
    h, v = eye_sources(12)
    eeg, eog = montage(cortex("awake", 13), cortex("awake", 14), h, v, 15)
    whole = EogRegressor(FS, 2, 2).push(eeg, eog)
    r, parts, i = EogRegressor(FS, 2, 2), [], 0
    for n in np.random.default_rng(0).integers(1, 3 * FS, 10_000):
        if i >= T.size:
            break
        parts.append(r.push(eeg[:, i:i + n], eog[:, i:i + n]))
        i += n
    # coefficients update once per second of each block, so allow tiny differences
    got = np.hstack(parts)
    late = T > 120
    assert np.corrcoef(got[0][late], whole[0][late])[0, 1] > 0.999


def test_recovers_true_ocular_spread():
    # Fp1 = c + 0.20 h + 0.50 v ; HEOG = 2 h ; VEOG = SO - IO = 1.6 v  ->  b = (0.10, 0.3125)
    h, v = eye_sources(16)
    eeg, eog = montage(cortex("awake", 17), cortex("awake", 18), h, v, 19)
    r = EogRegressor(FS, 2, 2)
    r.push(eeg, eog)
    assert abs(r.b[0, 0] - 0.10) < 0.02 and abs(r.b[1, 0] - 0.3125) < 0.03


def test_monitor_cleans_derivations_when_eog_configured():
    from oam.pipeline import Monitor, Derivation

    class Src:                      # Fp1, Fp2, LOC, ROC, IO, SO at 250 Hz, with eye movements
        fs, n_ch = FS, 6

        def __init__(self):
            h, v = eye_sources(20)
            c1, c2 = cortex("awake", 21), cortex("awake", 22)
            rng = np.random.default_rng(23)
            n = lambda s: rng.normal(0, s, T.size)
            self.c1 = c1
            self.x = np.vstack((c1 + 0.2 * h + 0.5 * v + n(1), c2 - 0.2 * h + 0.5 * v + n(1),
                                h + 0.3 * v + 0.15 * c1 + n(2), -h + 0.3 * v + 0.15 * c2 + n(2),
                                -0.8 * v + 0.075 * (c1 + c2) + n(2), 0.8 * v + 0.075 * (c1 + c2) + n(2)))
            self.i = 0

        def start(self):
            pass

        def read(self):
            from oam.sources import Chunk
            if self.i >= T.size:
                return None
            j = min(T.size, self.i + 50)
            ch = Chunk(self.x[:, self.i:j], None, T[self.i:j])
            self.i = j
            return ch

        def stop(self):
            pass

    got = {}
    for eog in (None, (2, 3, 4, 5)):
        src = Src()
        seen = []
        mon = Monitor(src, [Derivation("L", 0)], eog=eog, max_abs_uv=1e9,
                      on_samples=lambda name, y: seen.append(y))
        mon.run(None)
        y = np.concatenate(seen)
        late = y[int(120 * 128):]
        f, p = signal.welch(late, 128, nperseg=512)
        got[eog is not None] = np.sum(p[(f >= 0.5) & (f < 3.5)])
    assert got[True] < 0.1 * got[False]           # ocular delta largely gone after cleaning


def test_fp1_as_supraorbital_would_remove_cortex():
    # documents why SO must be a dedicated electrode: VEOG = Fp1 - IO is mostly cortical signal
    zero = np.zeros(T.size)
    c1, c2 = cortex("ga", 24), cortex("ga", 25)
    eeg, _ = montage(c1, c2, zero, zero, 26)
    rng = np.random.default_rng(27)
    io = 0.075 * (c1 + c2) + rng.normal(0, 2, T.size)
    loc, roc = 0.15 * c1 + rng.normal(0, 2, T.size), 0.15 * c2 + rng.normal(0, 2, T.size)
    clean = EogRegressor(FS, 2, 2).push(eeg, bipolar_eog(loc, roc, io, so=eeg[0]))
    late = T > 120
    assert bandpower(clean[0][late], 0.5, 3.5) < 0.5 * bandpower(hp(c1)[late], 0.5, 3.5)
