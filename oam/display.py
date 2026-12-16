# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
display.py - thread-safe display state shared between the acquisition thread (writer) and
a GUI or snapshot renderer (reader). No GUI code here, so it is tested without a screen.

Holds, per derivation: the last `raw_s` seconds of 128 Hz EEG, a rolling DSA matrix, the
Kugler-type stage trend (intended primary output, currently non-functional; research display only; see oam.kugler.RESEARCH_NOTICE),
the OpenIBIS-R/BSR trend, and the
latest results with all their components.
"""
from __future__ import annotations
import threading
from collections import deque
import numpy as np
from .dsa import DsaEngine
from .kugler_research import STAGES

STAGE_ORD = {s: i for i, s in enumerate(STAGES)}     # A0 = 0 ... F = 13; "?" -> NaN

FS = 128


class DisplayBuffer:
    def __init__(self, names, raw_s=10, dsa_minutes=20, trend_minutes=60):
        self.names = list(names)
        self.raw_n = int(raw_s * FS)
        self._lock = threading.Lock()
        self._eng = {n: DsaEngine(FS) for n in self.names}
        self.freqs = self._eng[self.names[0]].freqs
        self.dsa_cols = int(dsa_minutes * 60)                       # 1 s per column
        self._raw = {n: np.zeros(0) for n in self.names}
        self._dsa = {n: np.full((self.freqs.size, self.dsa_cols), np.nan) for n in self.names}
        self._dsa_t = {n: 0.0 for n in self.names}                   # stream time of newest column
        self._trend = {n: deque(maxlen=int(trend_minutes * 60 * 2)) for n in self.names}
        self._ktrend = {n: deque(maxlen=int(trend_minutes * 60 * 2)) for n in self.names}
        self._latest = {}
        self._metrics = {}                  # latest EEG metrics (incl. OpenBSR) per derivation
        self._events = []
        self._reference = {}                # recorded comparison series, e.g. VitalDB BIS/BIS

    # ---- writer side (acquisition thread) --------------------------------------
    def on_samples(self, name, x):
        with self._lock:
            r = np.concatenate((self._raw[name], x))
            self._raw[name] = r[-self.raw_n:]
            for t, row in self._eng[name].push(x):
                m = self._dsa[name]
                m[:, :-1] = m[:, 1:]
                m[:, -1] = row
                self._dsa_t[name] = t

    def on_metrics(self, name, m, k=None):
        with self._lock:
            self._metrics[name] = (m, k)
            if k is not None and (not self._ktrend[name] or self._ktrend[name][-1][0] != k.t_data_end_s):
                self._ktrend[name].append((k.t_data_end_s, STAGE_ORD.get(k.stage, np.nan), k.valid))

    def on_result(self, name, r):
        # The trend's BSR is OpenBSR (Connor 2025) when available; OpenIBIS-R's internal,
        # simplified BSR is used only until OpenBSR has produced a value.
        with self._lock:
            self._latest[name] = r
            m = self._metrics.get(name)
            bsr = m[0].bsr if m is not None and np.isfinite(m[0].bsr) else r.bsr
            self._trend[name].append((r.t_data_end_s, r.depth, bsr, r.valid))

    def set_reference(self, name, t, v):
        """A recorded series to overlay for comparison (stream time in s, values)."""
        with self._lock:
            self._reference[name] = (np.asarray(t, float), np.asarray(v, float))

    def add_event(self, t, code):
        with self._lock:
            self._events.append((t, code))

    # ---- reader side (GUI thread) ----------------------------------------------
    def snapshot(self):
        """A consistent copy of everything a display needs."""
        with self._lock:
            return dict(
                freqs=self.freqs.copy(),
                raw={n: self._raw[n].copy() for n in self.names},
                dsa={n: self._dsa[n].copy() for n in self.names},
                dsa_t={n: self._dsa_t[n] for n in self.names},
                trend={n: np.array(self._trend[n], float).reshape(-1, 4) for n in self.names},
                kugler_trend={n: np.array(self._ktrend[n], float).reshape(-1, 3) for n in self.names},
                latest=dict(self._latest),
                metrics=dict(self._metrics),
                events=list(self._events),
                reference=dict(self._reference),
            )


# DSA colour scale required by the specification: blue -> green -> yellow -> red.
COLOUR_STOPS = [(0.0, (0, 0, 160)), (0.33, (0, 170, 60)), (0.66, (240, 220, 0)), (1.0, (220, 0, 0))]
DSA_DB_RANGE = (-10.0, 30.0)     # display range of the DSA in dB (uV^2/Hz); adjustable in the GUI


def colour_lut(n=256):
    """n x 3 uint8 lookup table interpolating COLOUR_STOPS."""
    xs = [s[0] for s in COLOUR_STOPS]
    out = np.zeros((n, 3), np.uint8)
    u = np.linspace(0, 1, n)
    for c in range(3):
        out[:, c] = np.interp(u, xs, [s[1][c] for s in COLOUR_STOPS]).round()
    return out
