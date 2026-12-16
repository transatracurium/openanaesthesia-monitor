# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Acquisition -> montage -> 128 Hz -> OpenIBIS + EEG metrics -> storage. One set of engines per derivation.

Per derivation: OpenIBIS-R (depth; uses its own simplified BSR internally, as Connor's
published code does), OpenBSR (the reported BSR; Connor 2025), EegMetrics (band powers, SEF90/95, alpha/delta ratio,
OAM SQI), EmgMeter (70-110 Hz, from the board-rate signal when fs >= 250 Hz) and the OAM
Kugler-type stage for the RESEARCH display (16 Dec 2026: revision 3 with EMG and eye epochs set aside,
plus a separate "EMG present: possible responsiveness" alert; oam.kugler_research). Currently
non-functional: not a measure of depth of anaesthesia or conscious state; it failed its pre-registered
test. Still enabled by default so recordings can be inspected. If EOG channels are given, each derivation is
first cleaned of ocular artefact by regression (oam.eog); EOG is never used as evidence of state.

PROVISIONAL OAM POLICIES (not from the paper - for the Algorithm Governance Board to review):
  * Packet loss: interpolate to keep timing; mark output invalid for 5 s (loss <= 0.1 s) or 65 s.
  * Artefact: any sample with |x| > max_abs_uv, or a completely flat chunk, marks output
    invalid for `artefact_hold_s` (default 6 s). openibis itself performs no artefact rejection.
  * Warm-up: output invalid for the first 120 s (the paper's run-in exclusion).
"""
from __future__ import annotations
import time, logging, queue
from dataclasses import dataclass
import numpy as np
from . import __version__
from .gaps import fill_gaps, detect_step
from .openibis import OpenIBIS, FS as FS_ALG
from .eegmetrics import EegMetrics, EmgMeter
from .kugler_research import ResearchKuglerStager as KuglerStager  # research display (16 Dec 2026)
from .eog import EogRegressor, bipolar_eog
from .openbsr import OpenBSR
from .resample import StreamResampler

log = logging.getLogger("oam")
EVENT_CODES = {"IND": 1, "INT": 2, "INC": 3, "PIN": 4, "STIM": 5, "CLOS": 6, "EXT": 7}


@dataclass
class Derivation:
    name: str
    pos: int
    neg: int | None = None        # None = referenced to the board's own reference


class Monitor:
    def __init__(self, source, derivations, store=None, recorder=None, channel_names=None,
                 max_abs_uv=500.0, artefact_hold_s=6.0, on_result=None, on_samples=None,
                 on_metrics=None, kugler_enabled=True, eog=None):
        self.src, self.der, self.store, self.rec = source, list(derivations), store, recorder
        self.fs = int(source.fs)
        self.names = channel_names or [f"ch{i + 1}" for i in range(source.n_ch)]
        self.engines = {d.name: OpenIBIS() for d in self.der}
        self.rs = {d.name: StreamResampler(self.fs, FS_ALG) for d in self.der}
        self.metrics = {d.name: EegMetrics() for d in self.der}
        self.openbsr = {d.name: OpenBSR() for d in self.der}
        self.latest_bsr = {}
        self.emg = {d.name: EmgMeter(self.fs) for d in self.der}
        self.kugler = {d.name: KuglerStager(enabled=kugler_enabled) for d in self.der}
        # optional ocular-artefact removal: eog = (loc, roc, io, so) board channel indices; so is a
        # dedicated supraorbital electrode (not Fp1 - see oam.eog). Used only
        # to clean the EEG (bipolar HEOG/VEOG regression, oam.eog); never evidence of state.
        self.eog = tuple(eog) if eog is not None else None
        self.eog_reg = ({d.name: EogRegressor(self.fs, 1, 2) for d in self.der} if self.eog else {})
        self.on_metrics = on_metrics          # optional: on_metrics(name, MetricsResult, KuglerResult|None)
        self.latest_metrics, self.latest_kugler = {}, {}
        self.max_abs, self.hold, self.on_result = max_abs_uv, artefact_hold_s, on_result
        self.on_samples = on_samples          # optional: on_samples(name, x_128hz) for displays
        self._events = queue.Queue()          # events requested from other threads (e.g. a GUI)
        self.t_samples, self._last_pkt, self._gapfill = 0, None, True
        self._step_checked = False
        if not getattr(source, "supports_gapfill", True):
            self._gapfill = False
            log.warning("%s: packet-loss detection by counter is not available for this board; "
                        "lost samples would NOT be detected", type(source).__name__)
        self.stats = dict(lost=0, artefact_chunks=0, epochs=0)
        self.latest = {}

    def stream_time(self):
        return self.t_samples / self.fs

    def mark_event(self, code, text=""):
        t = self.stream_time()
        if self.store: self.store.add_event(t, code, text)
        if self.rec: self.rec.annotate(t, f"{code} {text}".strip())
        try: self.src.mark(EVENT_CODES.get(code, 0))
        except Exception: pass

    def request_event(self, code, text=""):
        """Thread-safe: ask the acquisition thread to record an event at the next opportunity."""
        self._events.put((code, text))

    def _drain_events(self):
        while True:
            try:
                code, text = self._events.get_nowait()
            except queue.Empty:
                return
            self.mark_event(code, text)

    def _quality(self, name, x):
        bad = False
        if x.size and np.max(np.abs(x)) > self.max_abs:
            bad, kind = True, "amplitude"
        elif x.size > 4 and np.ptp(x) == 0:
            bad, kind = True, "flat"
        if bad:
            self.stats["artefact_chunks"] += 1
            self.engines[name].invalidate(self.hold + 1.0)
            self.kugler[name].invalidate(self.hold + 1.0)
            if self.store: self.store.add_quality(self.stream_time(), kind, name)

    def process_chunk(self, ch):
        data = ch.data
        if data.shape[1] == 0:
            return []
        if ch.pkt is not None and self._gapfill:
            if not self._step_checked and len(ch.pkt) >= 16:
                self._step_checked = True
                if detect_step(ch.pkt) != 1:
                    self._gapfill = False
                    log.warning("packet counter does not step by 1 (Daisy?): gap filling disabled")
            if self._gapfill:
                data, lost, self._last_pkt = fill_gaps(data, ch.pkt, self._last_pkt)
                if lost:
                    self.stats["lost"] += lost
                    hold = 5.0 if lost <= 0.1 * self.fs else 65.0
                    for e in self.engines.values(): e.invalidate(hold + 1.0)
                    for k in self.kugler.values(): k.invalidate(hold + 1.0)
                    for m in self.metrics.values(): m.mark_gap(lost / self.fs + 1.0)
                    if self.store: self.store.add_quality(self.stream_time(), "packet_loss", str(lost))
                    log.warning("lost %d samples", lost)
        self.t_samples += data.shape[1]
        if self.rec: self.rec.write(data)
        results = []
        heog_veog = bipolar_eog(*(data[i] for i in self.eog)) if self.eog else None
        for d in self.der:
            x = data[d.pos] - (data[d.neg] if d.neg is not None else 0.0)
            self._quality(d.name, x)                 # artefact check on the uncleaned signal
            if self.eog:
                x = self.eog_reg[d.name].push(x[None, :], heog_veog)[0]
            for _, e_db in self.emg[d.name].push(x):
                self.metrics[d.name].set_emg(e_db)
            y = self.rs[d.name].push(x)
            if self.on_samples and y.size:
                self.on_samples(d.name, y)
            for r in self.engines[d.name].push(y):
                self.stats["epochs"] += 1
                self.latest[d.name] = r
                if self.store: self.store.add_epoch(d.name, r)
                if self.on_result: self.on_result(d.name, r)
                results.append((d.name, r))
            for b in self.openbsr[d.name].push(y):
                self.latest_bsr[d.name] = b
                self.kugler[d.name].set_bsr(b.bsr)
            ks = self.kugler[d.name].push(y)
            kmap = {round(k.t_data_end_s, 3): k for k in ks}
            for m in self.metrics[d.name].push(y):
                k = kmap.get(round(m.t_data_end_s, 3), self.latest_kugler.get(d.name))
                b = self.latest_bsr.get(d.name)
                if b is not None:
                    m.bsr, m.bsr_suppressed = b.bsr, float(b.suppressed)
                self.latest_metrics[d.name] = m
                if k is not None:
                    self.latest_kugler[d.name] = k
                if self.store and hasattr(self.store, "add_metrics"): self.store.add_metrics(d.name, m, k)
                if self.on_metrics: self.on_metrics(d.name, m, k)
        return results

    def run(self, duration_s=None, stop=None, status_every_s=10.0):
        if self.store:
            self.store.set_meta(oam_version=__version__, board_fs=self.fs, channels=self.names,
                                derivations=[d.__dict__ for d in self.der],
                                algorithm="openibis (Connor 2022, Anesth Analg 135:855) port",
                                policies=dict(max_abs_uv=self.max_abs, artefact_hold_s=self.hold),
                                intended_use="RESEARCH USE ONLY - not a medical device")
        self.src.start()
        t_last = time.time()
        try:
            while True:
                if stop is not None and stop.is_set(): break
                if duration_s is not None and self.stream_time() >= duration_s: break
                self._drain_events()
                ch = self.src.read()
                if ch is None: break
                if ch.data.shape[1] == 0:
                    time.sleep(0.005); continue
                self.process_chunk(ch)
                if time.time() - t_last >= status_every_s:
                    t_last = time.time()
                    for n, r in self.latest.items():
                        log.info("%s t=%.0fs depth=%.1f BSR=%.1f valid=%s", n, self.stream_time(), r.depth, r.bsr, r.valid)
        finally:
            self.src.stop()
            if self.rec: self.rec.close()
            if self.store: self.store.close()
        return self.stats
