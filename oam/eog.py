# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
eog.py - streaming removal of ocular artefact from EEG by regression on EOG channels.
RESEARCH USE ONLY.

OPTIONAL BY DESIGN (decision A. Humphreys, 14 Dec 2026): OAM must work with the frontal EEG
electrodes alone; no extra electrodes may be required. When EOG electrodes are fitted this step
can improve the signal, but nothing downstream may depend on it. The primary defence against
blinks and eye movements is amplitude-based artefact rejection in the depth stage: they produce
deflections roughly an order of magnitude larger than the EEG.

PRINCIPLE (A. Humphreys, 13 Dec 2026): eye movements are never evidence of conscious state, and
nothing here feeds the stage (EMG presence may drive only a separate alert; clarified 15 Dec 2026). EOG channels are used here only to CLEAN the EEG; nothing downstream sees the EOG.
A paralysed patient's eyes do not move, so the EOG is quiet and almost nothing is subtracted.

Method (after Gratton, Coles & Donchin 1983, adapted to run continuously):
  clean_eeg(t) = hp(eeg)(t) - sum_k  b_k * hp(eog_k)(t)
  hp: causal 0.3 Hz high-pass (removes electrode drift and DC before subtraction).
  b (n_eog x n_eeg) is the least-squares fit of EEG on EOG, estimated from band-limited copies
  of both signals (est_band, default 0.3-6 Hz, where ocular activity dominates), with
  exponentially decaying covariance (time constant tau_s, default 120 s) and ridge
  regularisation so that b stays near zero when the EOG is quiet.
  EVENT-GATED: the covariance is updated only from 1 s blocks in which some EOG channel
  exceeds gate_uv (default 40 uV) in est_band - i.e. from real eye movements. Without this,
  the regression learned to subtract genuine cortical slow waves that leak into the EOG
  electrodes (synthetic paralysed-anaesthetised test: > 99 % of cortical delta removed).
  With no eye movements (paralysis), nothing is learned and almost nothing is subtracted.
  Coefficients are clipped to |b| <= b_max (default 1): ocular spread to scalp EEG is
  attenuated, never amplified.

KNOWN LIMITS (documented, not hidden):
  * Bidirectional contamination: EOG electrodes near the forehead also record some frontal
    EEG, so regression removes a little genuine cortical slow activity along with the eye
    signal. tests/test_eog.py measures how much on synthetic data.
  * Assumes a fixed, linear spread of the eye signal to each EEG electrode over tau_s.
  * Not ICA; no source separation. Cheap enough for real time on the monitor.

USE BIPOLAR EOG (bipolar_eog): HEOG = LOC - ROC (side-to-side), VEOG = SO - IO (up-down/blinks;
SO = a DEDICATED electrode just above the eyebrow, IO just below the eye, same side). SO must not
be an EEG electrode such as Fp1: Fp1 carries the full frontal EEG, so Fp1 - IO is mostly cortex and
the regression then removes cortical activity (synthetic test: 97 % of cortical delta lost).
Feeding LOC, ROC and IO separately gives three regressors for two eye signals; the redundant
combination then fits cortical slow waves that leak into the EOG electrodes (synthetic test:
coefficients saturated and ocular artefact was not removed). HEOG also cancels most of the
cortical signal that is common to both sides.

SLEEP-DATA CHECKS (13 Dec 2026; docs/validation/eog_sleep_checks.md): on HMC sleep recordings
(AASM EOG above one eye and below the other), regressing F4 on each EOG electrode separately
removed 19 % of deep-sleep (N3) slow-wave power - cortical slow waves reach electrodes near
the eye, and the 40 uV gate does not exclude them. Regressing on the DIFFERENCE between an
above-eye and a below-eye electrode removed only ~3 % of N3 slow-wave power and most in REM
(eye movements). A vertical eye movement drives above- and below-eye electrodes in opposite
directions; cortical slow waves drive both the same way, so the difference keeps the eye
signal and largely cancels the cortex. Hence VEOG must be bipolar.
"""
from __future__ import annotations

import numpy as np
from scipy import signal


class EogRegressor:
    def __init__(self, fs, n_eeg, n_eog, tau_s=120.0, est_band=(0.3, 6.0), hp_hz=0.3, ridge=1e-3,
                 gate_uv=40.0, b_max=1.0):
        self.fs, self.n_eeg, self.n_eog = float(fs), int(n_eeg), int(n_eog)
        self.tau_s, self.ridge = float(tau_s), float(ridge)
        self.gate_uv, self.b_max = float(gate_uv), float(b_max)
        self._hp = signal.butter(2, hp_hz, "highpass", fs=fs, output="sos")
        self._bp = signal.butter(2, est_band, "bandpass", fs=fs, output="sos")
        n = self.n_eeg + self.n_eog
        self._zhp = np.zeros((self._hp.shape[0], n, 2))
        self._zbp = np.zeros((self._bp.shape[0], n, 2))
        self._cxx = np.zeros((self.n_eog, self.n_eog))
        self._cxy = np.zeros((self.n_eog, self.n_eeg))
        self.b = np.zeros((self.n_eog, self.n_eeg))

    def push(self, eeg, eog):
        """eeg: (n_eeg, n) uV; eog: (n_eog, n) uV, same samples. Returns cleaned (n_eeg, n).
        Coefficients are updated per sample block, then applied to that block (causal)."""
        eeg = np.atleast_2d(np.asarray(eeg, float))
        eog = np.atleast_2d(np.asarray(eog, float))
        n = eeg.shape[1]
        if n == 0:
            return np.zeros((self.n_eeg, 0))
        both = np.vstack((eeg, eog))
        hp = np.empty_like(both)
        bp = np.empty_like(both)
        for i in range(both.shape[0]):
            hp[i], self._zhp[:, i, :] = signal.sosfilt(self._hp, both[i], zi=self._zhp[:, i, :])
            bp[i], self._zbp[:, i, :] = signal.sosfilt(self._bp, both[i], zi=self._zbp[:, i, :])
        out = np.empty((self.n_eeg, n))
        step = max(1, int(self.fs))                       # update coefficients once per second
        for a in range(0, n, step):
            b_ = min(n, a + step)
            e_blk, o_blk = bp[: self.n_eeg, a:b_], bp[self.n_eeg:, a:b_]
            if o_blk.size and np.max(np.abs(o_blk)) >= self.gate_uv:     # an eye-movement block
                decay = np.exp(-(b_ - a) / (self.tau_s * self.fs))
                self._cxx = decay * self._cxx + o_blk @ o_blk.T
                self._cxy = decay * self._cxy + o_blk @ e_blk.T
                lam = self.ridge * max(np.trace(self._cxx) / self.n_eog, 1.0)
                self.b = np.clip(np.linalg.solve(self._cxx + lam * np.eye(self.n_eog), self._cxy),
                                 -self.b_max, self.b_max)
            out[:, a:b_] = hp[: self.n_eeg, a:b_] - self.b.T @ hp[self.n_eeg:, a:b_]
        return out


def bipolar_eog(loc, roc, io, so):
    """(2, n) array: HEOG = LOC - ROC, VEOG = SO - IO (dedicated electrodes above and below one eye)."""
    return np.vstack((np.asarray(loc, float) - np.asarray(roc, float),
                      np.asarray(so, float) - np.asarray(io, float)))
