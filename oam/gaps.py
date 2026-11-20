# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Packet-loss detection and gap filling from the board's rolling sample counter.

OpenBCI Cyton increments an 8-bit sample number per sample (wraps at 256). A jump other than
+1 means samples were lost. We insert linearly interpolated samples so that time alignment
is preserved, and report how many were lost so the pipeline can invalidate algorithm output.
Cyton+Daisy counters do not step by 1 per output row; call detect_step() first and disable
gap filling if the step is not 1.
"""
import numpy as np


def detect_step(pkt, n=64):
    p = np.asarray(pkt, int)[:n]
    if p.size < 3:
        return None
    d = np.diff(p) % 256
    vals, cnt = np.unique(d, return_counts=True)
    return int(vals[np.argmax(cnt)])


def fill_gaps(data, pkt, last_pkt, max_fill=2000):
    """data: (n_ch, n) uV. pkt: (n,) counters. last_pkt: previous chunk's last counter or None.
    Returns (data_filled, n_lost, last_pkt_new)."""
    n = data.shape[1]
    if n == 0:
        return data, 0, last_pkt
    pkt = np.asarray(pkt, int)
    prev = np.concatenate(([last_pkt if last_pkt is not None else (pkt[0] - 1) % 256], pkt[:-1]))
    lost = (pkt - prev - 1) % 256                        # samples missing before each row
    total = int(lost.sum())
    if total == 0:
        return data, 0, int(pkt[-1])
    if total > max_fill or np.any(lost > 128):           # implausible (reordering / restart)
        return data, total, int(pkt[-1])
    cols, i = [], 0
    for j in range(n):
        k = int(lost[j])
        if k:
            a = data[:, j - 1] if j > 0 else data[:, 0]
            b = data[:, j]
            for q in range(1, k + 1):
                cols.append(a + (b - a) * q / (k + 1))
        cols.append(data[:, j])
    return np.array(cols).T, total, int(pkt[-1])
