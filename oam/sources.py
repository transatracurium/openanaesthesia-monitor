# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Data sources. Real hardware goes through BrainFlow (FOSS, handles the Cyton/Daisy serial
protocol, packet framing/resync and uV scaling for us). A numpy SyntheticSource allows
tests and demos with no hardware or BrainFlow install.

Every source yields Chunk(data[n_ch, n] in uV, pkt[n] counters or None, t_host[n])."""
from __future__ import annotations
import time
from dataclasses import dataclass
import numpy as np


@dataclass
class Chunk:
    data: np.ndarray
    pkt: np.ndarray | None
    t_host: np.ndarray | None


class BrainFlowSource:
    """OpenBCI Cyton / Cyton+Daisy / Ganglion / BrainFlow synthetic board via BrainFlow.

    NOT exercised in this repo's CI sandbox (BrainFlow was not installable there): treat
    as untested until run against a real board. Install: pip install brainflow
    """
    BOARDS = {"cyton": "CYTON_BOARD", "cyton_daisy": "CYTON_DAISY_BOARD",
              "ganglion": "GANGLION_BOARD", "synthetic": "SYNTHETIC_BOARD"}

    def __init__(self, board="cyton", serial_port=None, ring_buffer_samples=45000):
        from brainflow.board_shim import BoardShim, BrainFlowInputParams, BoardIds
        self._BoardShim = BoardShim
        self.board_id = BoardIds[self.BOARDS[board]].value
        p = BrainFlowInputParams()
        if serial_port:
            p.serial_port = serial_port
        self.board = BoardShim(self.board_id, p)
        self.fs = BoardShim.get_sampling_rate(self.board_id)
        self.eeg_rows = BoardShim.get_eeg_channels(self.board_id)
        try:
            self.pkt_row = BoardShim.get_package_num_channel(self.board_id)
        except Exception:
            self.pkt_row = None
        self.ts_row = BoardShim.get_timestamp_channel(self.board_id)
        self.n_ch = len(self.eeg_rows)
        self.ring = ring_buffer_samples
        # The gap filler assumes a Cyton-style counter that steps by 1 (0-255). The Ganglion counter
        # is different (compressed packets, 0-200), so loss detection by counter is not offered there.
        self.supports_gapfill = board != "ganglion"

    def start(self):
        self.board.prepare_session()
        self.board.start_stream(self.ring)

    def read(self):
        d = self.board.get_board_data()                  # drains ring buffer; uV for EEG rows
        if d.shape[1] == 0:
            return Chunk(np.zeros((self.n_ch, 0)), None, None)
        return Chunk(d[self.eeg_rows], d[self.pkt_row].astype(int) if self.pkt_row is not None else None,
                     d[self.ts_row])

    def mark(self, code: float):
        self.board.insert_marker(float(code))

    def stop(self):
        try:
            self.board.stop_stream()
        finally:
            self.board.release_session()


class SyntheticSource:
    """Hardware-free source producing multi-channel synthetic EEG at `fs` Hz.

    plan: [(state, seconds), ...] with states from oam.synthetic. If realtime, read() paces
    to the wall clock; otherwise it returns `chunk_s` of data per call (as fast as possible).
    drop_at: sample indices after which `drop_n` samples are removed (simulates packet loss)."""

    def __init__(self, plan, fs=250, n_ch=2, chunk_s=0.2, realtime=False, drop_at=(), drop_n=3, seed=0):
        from . import synthetic
        sig = [synthetic.schedule(plan, fs, seed + 101 * c) for c in range(n_ch)]
        self._x = np.vstack(sig)
        self.fs, self.n_ch, self.chunk = fs, n_ch, int(chunk_s * fs)
        self.realtime, self._pos, self._t0 = realtime, 0, None
        self._drops = sorted(drop_at)
        self.drop_n = drop_n
        self._ctr = 0                                     # emulated 8-bit counter
        self.markers = []

    def start(self):
        self._t0 = time.time()

    def read(self):
        if self._pos >= self._x.shape[1]:
            return None                                   # end of data
        if self.realtime:
            avail = int((time.time() - self._t0) * self.fs) - self._pos
            if avail < 1:
                time.sleep(0.01)
                return Chunk(np.zeros((self.n_ch, 0)), np.zeros(0, int), np.zeros(0))
            n = min(avail, self._x.shape[1] - self._pos)
        else:
            n = min(self.chunk, self._x.shape[1] - self._pos)
        idx = np.arange(self._pos, self._pos + n)
        keep = np.ones(n, bool)
        for d in self._drops:                             # remove samples to emulate packet loss
            keep &= ~((idx > d) & (idx <= d + self.drop_n))
        pkt = (idx % 256)                                 # counter of every real sample
        self._pos += n
        t = idx / self.fs
        return Chunk(self._x[:, idx][:, keep], pkt[keep], t[keep])

    def mark(self, code):
        self.markers.append((self._pos / self.fs, code))

    def stop(self):
        pass


class VitalDBSource:
    """Plays a VitalDB case's recorded BIS-sensor EEG (128 Hz, uV; channels EEG1, EEG2) through
    the monitor, for demonstration and offline checks. Research use only.

    start_s/duration_s select a stretch of the case. Missing samples (NaN) are sent as flat
    zeros, which the pipeline's flat-chunk rule marks invalid. If realtime, read() paces to
    the wall clock multiplied by `speed`; otherwise `chunk_s` per call, as fast as possible.
    `reference` holds the case's recorded numerics (BIS/BIS, BIS/SQI, BIS/SR, Primus/MAC,
    Orchestra/PPF20_CE when present) with time re-based so that 0 = start_s, for overlay.
    VitalDB data: Lee HC et al., Sci Data 2022;9:279, CC BY 4.0 (see THIRD_PARTY.md)."""

    REF_TRACKS = ("BIS/BIS", "BIS/SQI", "BIS/SR", "Primus/MAC", "Orchestra/PPF20_CE")

    def __init__(self, caseid, start_s=0.0, duration_s=None, chunk_s=0.25, realtime=False,
                 speed=1.0, client=None):
        from .vitaldb_client import VitalDBClient
        cl = client or VitalDBClient()
        bc = cl.load_bis(int(caseid), numeric_tracks=self.REF_TRACKS)
        self.caseid, self.fs = int(caseid), int(round(bc.fs))
        chans = [bc.eeg[k] for k in ("BIS/EEG1_WAV", "BIS/EEG2_WAV") if k in bc.eeg]
        n = min(len(c) for c in chans)
        a = int(start_s * self.fs)
        b = n if duration_s is None else min(n, a + int(duration_s * self.fs))
        self._x = np.vstack([c[a:b] for c in chans]).astype(float)
        self.n_ch = self._x.shape[0]
        self.start_s = a / self.fs
        self.chunk = int(chunk_s * self.fs)
        self.realtime, self.speed, self._pos, self._t0 = realtime, speed, 0, None
        self.reference = {}
        for name, tr in bc.numeric.items():
            if tr is None:
                continue
            t = np.asarray(tr.t, float) - self.start_s
            keep = (t >= 0) & (t <= self._x.shape[1] / self.fs) & np.isfinite(np.asarray(tr.v, float))
            self.reference[name] = (t[keep], np.asarray(tr.v, float)[keep])
        self.markers = []

    def start(self):
        self._t0 = time.time()

    def read(self):
        if self._pos >= self._x.shape[1]:
            return None
        if self.realtime:
            avail = int((time.time() - self._t0) * self.fs * self.speed) - self._pos
            if avail < 1:
                time.sleep(0.01)
                return Chunk(np.zeros((self.n_ch, 0)), None, np.zeros(0))
            n = min(avail, self._x.shape[1] - self._pos)
        else:
            n = min(self.chunk, self._x.shape[1] - self._pos)
        x = self._x[:, self._pos:self._pos + n].copy()
        x[:, ~np.all(np.isfinite(x), axis=0)] = np.nan
        if np.isnan(x).any():
            x[:] = 0.0                    # flat chunk -> pipeline marks output invalid
        t = (self._pos + np.arange(n)) / self.fs
        self._pos += n
        return Chunk(x, None, t)

    def mark(self, code):
        self.markers.append((self._pos / self.fs, code))

    def stop(self):
        pass
