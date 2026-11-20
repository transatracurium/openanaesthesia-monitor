# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
dsa.py - density spectral array (DSA) engine. Pure numpy, no GUI, fully testable.

One spectrum row per hop (default 1 s, as in the OAM specification section 7), computed
from the most recent window (default 4 s) of 128 Hz EEG in microvolts:
    linear detrend -> Hann window -> FFT -> one-sided power spectral density (uV^2/Hz) -> dB.
Rows cover 0.5-50 Hz. The window length (4 s, 0.25 Hz resolution) and Hann window are OAM
display choices; the specification fixes only the range, the 1 s update and the display span.

The DSA is a DISPLAY of the signal. It is not part of the OpenIBIS calculation, which uses
its own 2 s Blackman-windowed epochs (see oam.openibis).
"""
from __future__ import annotations
import numpy as np
from scipy import signal

FLOOR_UV2_HZ = 1e-6      # avoids log(0) for a flat signal (-60 dB)


class DsaEngine:
    def __init__(self, fs=128, win_s=4.0, hop_s=1.0, fmin=0.5, fmax=50.0):
        self.fs = int(fs)
        self.n = int(round(win_s * fs))
        self.hop = int(round(hop_s * fs))
        f = np.fft.rfftfreq(self.n, 1.0 / fs)
        self._sel = (f >= fmin) & (f <= fmax)
        self.freqs = f[self._sel]
        self._w = np.hanning(self.n)
        self._norm = fs * np.sum(self._w ** 2)
        self._buf = np.zeros(0)
        self._off = 0                      # absolute index of _buf[0]
        self._total = 0
        self._next = self.n                # absolute end index of the next row

    def _row(self, seg):
        seg = signal.detrend(seg, type="linear")
        F = np.fft.rfft(seg * self._w)[self._sel]
        p = 2.0 * np.abs(F) ** 2 / self._norm
        return 10.0 * np.log10(np.maximum(p, FLOOR_UV2_HZ))

    def push(self, samples):
        """Feed 128 Hz uV samples. Returns a list of (t_end_s, row_dB) for each hop completed."""
        x = np.asarray(samples, float).ravel()
        if x.size == 0:
            return []
        self._buf = np.concatenate((self._buf, x))
        self._total += x.size
        out = []
        while self._total >= self._next:
            i = self._next - self._off
            out.append((self._next / self.fs, self._row(self._buf[i - self.n:i])))
            self._next += self.hop
        keep_from = self._next - self.n
        if keep_from - self._off > 4096:
            self._buf = self._buf[keep_from - self._off:]
            self._off = keep_from
        return out
