# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Read and write BIS Vista raw-EEG files (``.r2a``).

A BIS Vista monitor's USB data download stores the raw EEG in a ``.r2a`` file:
no header, the two EEG channels interleaved sample by sample as signed 16-bit
little-endian integers, at 128 Hz, with

    microvolts = counts x 1675.42688 / 32767

This layout and scale are as published by Connor (Emulation of the BIS engine.
J Clin Monit Comput 2022;36:483-92, Table 3, doi:10.1007/s10877-021-00676-2) and
were confirmed with him for the OAM comparison of December 2026.

Scope and limits:

* Only the ``.r2a`` waveform is handled. The rest of a data download (the
  per-second ``.spa`` trend with BIS, SR, SQI and EMG, the ``.f_a`` spectral
  array, event and message logs, and the ``.o_a`` time/offset index) is decoded
  by the MIT-licensed `bisdecode <https://github.com/bsharif/bisdecode>`_
  package; use it for those files.
* The ``.o_a`` index may mark where recording stopped and restarted within one
  ``.r2a`` file. This reader does not use it, because OAM has not yet had a
  real data download to check its meaning against. Until then, treat a whole
  ``.r2a`` file as possibly discontinuous, and do not run OpenIBIS-R across a
  known gap.
* The scale is for the BIS Vista. Other BIS models may differ; ``uv_per_count``
  can be set explicitly.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

FS = 128.0                          # Hz
UV_PER_COUNT = 1675.42688 / 32767   # BIS Vista; Connor 2022, Table 3
N_CHANNELS = 2


def read_r2a(path, n_channels: int = N_CHANNELS, uv_per_count: float = UV_PER_COUNT,
             counts: bool = False) -> np.ndarray:
    """Read a ``.r2a`` file.

    Returns an array of shape ``(n_samples, n_channels)``: microvolts as float64,
    or the raw int16 counts if ``counts`` is True. A trailing partial frame (an
    odd number of int16 values for two channels) is ignored; a file whose size
    is not a whole number of 16-bit values raises ``ValueError``.
    """
    path = Path(path)
    size = path.stat().st_size
    if size % 2:
        raise ValueError(f"{path}: {size} bytes is not a whole number of 16-bit samples")
    raw = np.fromfile(path, dtype="<i2")
    n = (raw.size // n_channels) * n_channels
    frames = raw[:n].reshape(-1, n_channels)
    if counts:
        return frames
    return frames.astype(np.float64) * uv_per_count


def to_counts(uv, uv_per_count: float = UV_PER_COUNT):
    """Convert microvolts to int16 counts, rounding to the nearest count.

    Values beyond the int16 range are clipped, as a BIS Vista would store them.
    Returns ``(counts, n_clipped)``. NaN is not allowed: split a recording at
    its gaps and write each contiguous run to its own file, never zero-filled,
    because zeros would look like an isoelectric EEG.
    """
    uv = np.asarray(uv, dtype=np.float64)
    if np.isnan(uv).any():
        raise ValueError("NaN in EEG: split at gaps and write each run separately")
    c = np.rint(uv / uv_per_count)
    n_clipped = int(np.sum((c > 32767) | (c < -32768)))
    return np.clip(c, -32768, 32767).astype("<i2"), n_clipped


def write_r2a(path, eeg_uv, uv_per_count: float = UV_PER_COUNT) -> int:
    """Write EEG in microvolts, shape ``(n_samples, n_channels)``, as a ``.r2a`` file.

    Returns the number of clipped samples. Round trip error is at most half a
    count (about 0.026 uV) for unclipped samples.
    """
    eeg_uv = np.asarray(eeg_uv, dtype=np.float64)
    if eeg_uv.ndim != 2:
        raise ValueError("eeg_uv must have shape (n_samples, n_channels)")
    c, n_clipped = to_counts(eeg_uv, uv_per_count)
    c.tofile(Path(path))          # row-major = channels interleaved per sample
    return n_clipped
