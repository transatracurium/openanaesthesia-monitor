# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Storage: SQLite for algorithm outputs/events/quality (stdlib, batched commits) and raw EEG
recorders (EDF+ via pyEDFlib when installed, else numpy chunk files).

Raw EEG is what makes every OpenIBIS value reproducible offline, so it is always written."""
from __future__ import annotations
import json, sqlite3, time
from pathlib import Path
import numpy as np

_EPOCH_COLS = ["epoch", "t_data_end_s", "depth", "bsr", "c_sedation_db", "c_general_db", "c_lowmid_db",
               "sedation_score", "general_score", "bsr_score", "general_weight", "bsr_weight",
               "mixed_score", "epoch_suppressed", "psd_available", "sawtooth", "n_window_epochs", "valid"]


from .eegmetrics import ROW_COLS as _METRIC_COLS


class SQLiteStore:
    def __init__(self, path, commit_every_s=2.0):
        self.path = str(path)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(f"""
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS openibis(
            derivation TEXT, t_wall REAL, {', '.join(c + ' REAL' for c in _EPOCH_COLS)});
        CREATE INDEX IF NOT EXISTS ix_openibis ON openibis(derivation, epoch);
        CREATE TABLE IF NOT EXISTS metrics(
            derivation TEXT, t_wall REAL, {', '.join(c + ' REAL' for c in _METRIC_COLS)},
            kugler_stage TEXT, kugler_valid REAL, kugler_alert REAL);
        CREATE TABLE IF NOT EXISTS events(t_stream_s REAL, t_wall REAL, code TEXT, text TEXT);
        CREATE TABLE IF NOT EXISTS quality(t_stream_s REAL, t_wall REAL, kind TEXT, detail TEXT);
        """)
        self._pend = {"openibis": [], "metrics": [], "events": [], "quality": []}
        self._every, self._last = commit_every_s, time.time()

    def set_meta(self, **kv):
        self.db.executemany("INSERT OR REPLACE INTO meta VALUES(?,?)",
                            [(k, v if isinstance(v, str) else json.dumps(v, default=str)) for k, v in kv.items()])
        self.db.commit()

    def add_epoch(self, derivation, res):
        r = res.row()
        self._pend["openibis"].append((derivation, time.time(), *[float(r[c]) for c in _EPOCH_COLS]))
        self._maybe()

    def add_metrics(self, derivation, m, k=None):
        r = m.row()
        self._pend["metrics"].append((derivation, time.time(), *[float(r[c]) for c in _METRIC_COLS],
                                      k.stage if k is not None else None,
                                      float(k.valid) if k is not None else 0.0,
                                      float(getattr(k, "alert", False)) if k is not None else 0.0))
        self._maybe()

    def add_event(self, t_stream_s, code, text=""):
        self._pend["events"].append((t_stream_s, time.time(), code, text)); self._maybe(force=True)

    def add_quality(self, t_stream_s, kind, detail=""):
        self._pend["quality"].append((t_stream_s, time.time(), kind, detail)); self._maybe()

    def _maybe(self, force=False):
        if force or time.time() - self._last >= self._every:
            self.flush()

    def flush(self):
        q = {"openibis": f"INSERT INTO openibis VALUES({','.join('?' * (2 + len(_EPOCH_COLS)))})",
             "metrics": f"INSERT INTO metrics VALUES({','.join('?' * (5 + len(_METRIC_COLS)))})",
             "events": "INSERT INTO events VALUES(?,?,?,?)", "quality": "INSERT INTO quality VALUES(?,?,?,?)"}
        for t, rows in self._pend.items():
            if rows:
                self.db.executemany(q[t], rows)
                rows.clear()
        self.db.commit()
        self._last = time.time()

    def close(self):
        self.flush()
        self.db.close()


class NpyChunkRecorder:
    """Fallback raw recorder: float32 (n_ch, n) .npy chunk per `chunk_s`, plus meta.json."""

    def __init__(self, folder, channel_names, fs, chunk_s=60):
        self.dir = Path(folder); self.dir.mkdir(parents=True, exist_ok=True)
        self.names, self.fs, self.chunk = list(channel_names), fs, int(chunk_s * fs)
        self._buf, self._i, self._n = [], 0, 0
        self.annotations = []
        (self.dir / "meta.json").write_text(json.dumps(dict(channels=self.names, fs=fs, units="uV",
                                                           chunk_samples=self.chunk, dtype="float32")))

    def write(self, data):
        self._buf.append(np.asarray(data, np.float32)); self._n += data.shape[1]
        while self._n >= self.chunk:
            a = np.concatenate(self._buf, axis=1)
            np.save(self.dir / f"raw_{self._i:06d}.npy", a[:, :self.chunk])
            self._i += 1; self._buf = [a[:, self.chunk:]]; self._n = a.shape[1] - self.chunk

    def annotate(self, onset_s, text, duration_s=0.0):
        self.annotations.append((onset_s, duration_s, text))

    def close(self):
        if self._n:
            np.save(self.dir / f"raw_{self._i:06d}.npy", np.concatenate(self._buf, axis=1))
        (self.dir / "annotations.json").write_text(json.dumps(self.annotations))


class EdfRecorder:
    """EDF+ raw recorder using pyEDFlib (pip install pyedflib). 16-bit EDF+; physical range is
    limited to +/-3276.7 uV (0.1 uV resolution) because EDF+ is 16-bit - larger excursions
    (artefact) are clipped in the file. For the full ADS1299 range use BDF+ instead.
    Round trip tested in tests/test_acquisition.py with pyEDFlib 0.1.42."""

    PMAX = 3276.7

    def __init__(self, path, channel_names, fs, patient="anon", equipment="OAM Alpha-1"):
        import pyedflib
        self.fs, self.n = int(fs), len(channel_names)
        self.w = pyedflib.EdfWriter(str(path), self.n, file_type=pyedflib.FILETYPE_EDFPLUS)
        self.w.setSignalHeaders([dict(label=nm, dimension="uV", sample_frequency=self.fs,
                                      physical_min=-self.PMAX - 0.1, physical_max=self.PMAX,
                                      digital_min=-32768, digital_max=32767, transducer="", prefilter="")
                                 for nm in channel_names])
        # Individual setters: setHeader() needs every header key in recent pyEDFlib
        # (0.1.42 raises KeyError: 'technician' for a partial dict).
        self.w.setPatientCode(patient)
        self.w.setEquipment(equipment)
        self._buf = np.zeros((self.n, 0))

    def write(self, data):
        self._buf = np.concatenate((self._buf, np.clip(data, -self.PMAX, self.PMAX)), axis=1)
        k = self._buf.shape[1] // self.fs
        for i in range(k):                               # whole 1 s data records
            rec = self._buf[:, i * self.fs:(i + 1) * self.fs]
            self.w.writeSamples([np.ascontiguousarray(rec[c]) for c in range(self.n)])
        self._buf = self._buf[:, k * self.fs:]

    def annotate(self, onset_s, text, duration_s=0.0):
        self.w.writeAnnotation(float(onset_s), float(duration_s), str(text))

    def close(self):
        if self._buf.shape[1]:                           # pad final partial record by edge-hold
            pad = self.fs - self._buf.shape[1]
            self._buf = np.concatenate((self._buf, np.repeat(self._buf[:, -1:], pad, axis=1)), axis=1)
            self.write(np.zeros((self.n, 0)))
        self.w.close()


def make_recorder(folder, channel_names, fs, prefer_edf=True):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    if prefer_edf:
        try:
            import pyedflib  # noqa: F401
            return EdfRecorder(folder / "raw.edf", channel_names, fs), "edf+"
        except ImportError:
            pass
    return NpyChunkRecorder(folder / "raw_chunks", channel_names, fs), "npy"
