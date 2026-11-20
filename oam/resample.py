# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Streaming resampler: any board rate -> 128 Hz (openibis requires exactly 128 Hz).

Built on scipy.signal.resample_poly (existing FOSS) run block-wise with overlap context so
the output is continuous and phase-aligned across chunk boundaries. Filter: Kaiser FIR,
cutoff 64 Hz (the 128 Hz Nyquist), passband flat to ~50 Hz, stopband from ~76 Hz, which
keeps aliasing out of the 0.5-47 Hz band the algorithm uses.
Latency: ~0.1 s filter delay + up to one block + one context pad (~0.5 s at 250 Hz).
"""
from fractions import Fraction
import numpy as np
from scipy import signal


class StreamResampler:
    def __init__(self, fs_in: int, fs_out: int = 128, half_width_s: float = 0.1, beta: float = 8.0):
        fr = Fraction(fs_out, fs_in)
        self.up, self.down = fr.numerator, fr.denominator
        self.fs_in, self.fs_out = fs_in, fs_out
        if self.up == self.down:
            self.h = None
            return
        hin = int(np.ceil(half_width_s * fs_in))
        ntap = 2 * hin * self.up + 1
        cutoff = 0.5 * fs_out                                    # Hz
        h = signal.firwin(ntap, cutoff, window=("kaiser", beta), fs=fs_in * self.up)
        self.h = h          # resample_poly applies the `up` gain itself
        self.pad = self.down * int(np.ceil((hin + 1) / self.down))   # context, multiple of `down`
        self.block = self.down                                       # inputs per `up` outputs
        self._buf = None

    def push(self, x):
        x = np.asarray(x, float).ravel()
        if self.h is None:
            return x
        if self._buf is None:
            if x.size == 0:
                return np.zeros(0)
            self._buf = np.concatenate((np.full(self.pad, x[0]), x))    # edge-hold pre-roll
        else:
            self._buf = np.concatenate((self._buf, x))
        out = []
        P, J = self.pad, self.block
        k = (len(self._buf) - 2 * P) // J                               # whole blocks available
        if k <= 0:
            return np.zeros(0)
        seg = self._buf[:2 * P + k * J]
        y = signal.resample_poly(seg, self.up, self.down, window=self.h)
        a = P * self.up // self.down
        out = y[a:a + k * self.up]
        self._buf = self._buf[k * J:]
        return out
