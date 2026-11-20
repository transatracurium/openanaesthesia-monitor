# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
replay.py - review a recorded OAM session (oam.db plus raw EEG) with the same displays as the
live dashboard, and a time slider.

    python -m oam.replay SESSION_DIR                    # interactive window (needs a display)
    python -m oam.replay SESSION_DIR --png out.png --t 600   # one picture at t = 600 s, no display

What it shows, at the time you choose (t):
  * OpenIBIS-R values exactly as stored in oam.db at the time (they are NOT recalculated);
  * the DSA of the whole session, computed from the recorded raw EEG (a display, not part of
    the index), with the 30-47 Hz band marked and events drawn as vertical lines;
  * the index/BSR trend with invalid periods shaded and quality events ticked;
  * the 10 s of raw EEG ending at t.

Reads raw EEG from raw.edf (EDF/EDF+, 16-bit, by a small built-in reader - no pyEDFlib needed)
or from raw_chunks/*.npy. Research use only; not a medical device.
"""
from __future__ import annotations
import argparse, json, sqlite3
from pathlib import Path
import numpy as np

from .dsa import DsaEngine
from .resample import StreamResampler
from .display import colour_lut, DSA_DB_RANGE

FS_ALG = 128


# ---------------------------------------------------------------------------------- loading
def read_edf(path):
    """Minimal EDF/EDF+ reader. Returns (data[n_sig, n] in physical units, fs, labels).
    Skips 'EDF Annotations' signals. All data signals must share one sampling rate."""
    raw = Path(path).read_bytes()
    ns = int(raw[252:256])
    hdr_bytes = int(raw[184:192])
    dur = float(raw[244:252])
    pos = 256

    def field(width):
        nonlocal pos
        out = [raw[pos + i * width: pos + (i + 1) * width].decode("ascii", "replace").strip() for i in range(ns)]
        pos += ns * width
        return out
    labels = field(16); field(80); field(8)
    pmin = np.array([float(x) for x in field(8)]); pmax = np.array([float(x) for x in field(8)])
    dmin = np.array([float(x) for x in field(8)]); dmax = np.array([float(x) for x in field(8)])
    field(80)
    nsamp = np.array([int(x) for x in field(8)])
    field(32)
    per_rec = int(nsamp.sum())
    body = np.frombuffer(raw, dtype="<i2", offset=hdr_bytes)
    nrec = len(body) // per_rec if per_rec else 0
    body = body[: nrec * per_rec].reshape(nrec, per_rec)
    keep = [i for i, l in enumerate(labels) if "annotation" not in l.lower()]
    if len({int(nsamp[i]) for i in keep}) != 1:
        raise ValueError("signals with different sampling rates are not supported")
    fs = nsamp[keep[0]] / dur
    starts = np.concatenate(([0], np.cumsum(nsamp)))
    out = []
    for i in keep:
        d = body[:, starts[i]:starts[i + 1]].reshape(-1).astype(np.float64)
        gain = (pmax[i] - pmin[i]) / (dmax[i] - dmin[i])
        out.append((d - dmin[i]) * gain + pmin[i])
    return np.vstack(out), float(fs), [labels[i] for i in keep]


def read_raw(folder):
    folder = Path(folder)
    if (folder / "raw.edf").exists():
        data, fs, _ = read_edf(folder / "raw.edf")
        return data, fs
    chunks = sorted((folder / "raw_chunks").glob("raw_*.npy"))
    if not chunks:
        raise FileNotFoundError(f"no raw.edf or raw_chunks in {folder}")
    meta = json.loads((folder / "raw_chunks" / "meta.json").read_text())
    return np.concatenate([np.load(c) for c in chunks], axis=1).astype(np.float64), float(meta["fs"])


class Session:
    """Everything stored for one recording."""

    def __init__(self, folder):
        self.folder = Path(folder)
        db = sqlite3.connect(str(self.folder / "oam.db"))
        db.row_factory = sqlite3.Row
        self.meta = {k: v for k, v in db.execute("SELECT key, value FROM meta")}
        self.derivations = json.loads(self.meta.get("derivations", "[]"))
        self.epochs = {}
        for d in self.derivations:
            rows = db.execute("SELECT * FROM openibis WHERE derivation=? ORDER BY epoch", (d["name"],)).fetchall()
            self.epochs[d["name"]] = {k: np.array([r[k] for r in rows], float) for k in rows[0].keys() if k != "derivation"} if rows else {}
        self.events = [(r["t_stream_s"], r["code"], r["text"]) for r in
                       db.execute("SELECT * FROM events ORDER BY t_stream_s")]
        self.quality = [(r["t_stream_s"], r["kind"], r["detail"]) for r in
                        db.execute("SELECT * FROM quality ORDER BY t_stream_s")]
        db.close()
        self.raw, self.fs = read_raw(self.folder)
        self.duration = self.raw.shape[1] / self.fs

    def signal(self, name):
        d = next(d for d in self.derivations if d["name"] == name)
        x = self.raw[d["pos"]].copy()
        if d.get("neg") is not None:
            x = x - self.raw[d["neg"]]
        return x

    def dsa(self, name):
        """(freqs, t_end_s, matrix[n_freq, n_time]) from the recorded raw EEG."""
        y = StreamResampler(int(round(self.fs)), FS_ALG).push(self.signal(name))
        eng = DsaEngine(FS_ALG)
        rows = eng.push(y)
        if not rows:
            return eng.freqs, np.zeros(0), np.zeros((len(eng.freqs), 0))
        return eng.freqs, np.array([r[0] for r in rows]), np.array([r[1] for r in rows]).T

    def epoch_at(self, name, t):
        e = self.epochs.get(name) or {}
        if not e:
            return None
        i = int(np.searchsorted(e["t_data_end_s"], t, side="right")) - 1
        return None if i < 0 else {k: v[i] for k, v in e.items()}


# ---------------------------------------------------------------------------------- viewer
class Replay:
    def __init__(self, session: Session, derivation=None, figsize=(14, 9)):
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap
        self.s = session
        self.name = derivation or session.derivations[0]["name"]
        self.t = 0.0
        self.fig = plt.figure(figsize=figsize)
        gs = self.fig.add_gridspec(4, 1, height_ratios=[0.9, 2.2, 1.3, 1.3], hspace=0.75)
        self.fig.suptitle("OpenAnaesthesia Monitor - REPLAY - RESEARCH USE ONLY", color="darkred",
                          fontweight="bold")
        self.ax_tile = self.fig.add_subplot(gs[0]); self.ax_tile.axis("off")
        self.ax_dsa = self.fig.add_subplot(gs[1])
        self.ax_trend = self.fig.add_subplot(gs[2], sharex=self.ax_dsa)
        self.ax_raw = self.fig.add_subplot(gs[3])
        self._cmap = ListedColormap(colour_lut() / 255.0)
        self._tile = self.ax_tile.text(0, 0.9, "", va="top", family="monospace", fontsize=11)
        self.draw_static()

    def draw_static(self):
        s, n = self.s, self.name
        f, te, m = s.dsa(n)
        a = self.ax_dsa; a.clear()
        if m.shape[1]:
            a.imshow(m, origin="lower", aspect="auto", cmap=self._cmap, vmin=DSA_DB_RANGE[0],
                     vmax=DSA_DB_RANGE[1], extent=[te[0] / 60 - 1 / 60, te[-1] / 60, f[0], f[-1]],
                     interpolation="nearest")
        for fl in (30, 47):
            a.axhline(fl, color="white", lw=0.6, ls="--")
        a.set_ylabel("Hz"); a.set_title(f"DSA {n} (dashed: 30-47 Hz band); lines: events", fontsize=9)
        for t, code, _ in s.events:
            a.axvline(t / 60, color="cyan", lw=0.8)
            a.text(t / 60, f[-1] * 0.97, code, color="cyan", fontsize=7, rotation=90, va="top", ha="right")
        a.set_xlim(0, max(s.duration / 60, 1e-3))
        self._cur_dsa = a.axvline(0, color="white", lw=1.5)
        b = self.ax_trend; b.clear()
        e = s.epochs.get(n) or {}
        if e:
            tm = e["t_data_end_s"] / 60
            ok = e["valid"] > 0
            b.fill_between(tm, 0, 100, where=~ok, color="0.85", step="mid", label="invalid")
            b.plot(tm, np.where(ok, e["depth"], np.nan), "k", lw=1, label="OpenIBIS-R")
            b.plot(tm, e["bsr"], color="tab:red", lw=0.8, label="BSR %")
        for t, kind, _ in s.quality:
            b.plot([t / 60], [2], marker="|", color="tab:blue", ms=8)
        b.set_ylim(0, 100); b.set_xlabel("minutes"); b.legend(fontsize=7, loc="upper right")
        b.set_title("trend as stored (grey: invalid; blue ticks: quality events)", fontsize=9)
        self._cur_trend = b.axvline(0, color="tab:green", lw=1.5)
        self.set_time(self.t)

    def set_derivation(self, name):
        self.name = name
        self.draw_static()

    def set_time(self, t):
        s = self.s
        t = float(np.clip(t, 0, s.duration))
        self.t = t
        self._cur_dsa.set_xdata([t / 60, t / 60]); self._cur_trend.set_xdata([t / 60, t / 60])
        e = s.epoch_at(self.name, t)
        if e is None:
            head = f"{self.name}   t = {t:7.1f} s   no result yet"
        elif e["valid"] > 0:
            head = (f"{self.name}   t = {t:7.1f} s   OpenIBIS-R {e['depth']:5.1f}   BSR {e['bsr']:.0f}%\n"
                    f"sed {e['c_sedation_db']:.1f} dB  gen {e['c_general_db']:.1f} dB  "
                    f"low/mid {e['c_lowmid_db']:.1f} dB  w_gen {e['general_weight']:.2f}  "
                    f"w_bsr {e['bsr_weight']:.2f}{'  K-complex' if e['sawtooth'] else ''}")
        else:
            head = f"{self.name}   t = {t:7.1f} s   OpenIBIS-R --  (INVALID at this time)"
        prev = [ev for ev in s.events if ev[0] <= t]
        last = f"last event: {prev[-1][1]} at {prev[-1][0]:.0f} s" if prev else "last event: none"
        recent = [q for q in s.quality if t - 70 <= q[0] <= t]
        qual = "quality (last 70 s): " + (", ".join(f"{q[1]} {q[2]}".strip() for q in recent) if recent else "none")
        self._tile.set_text(f"{head}\n{last}\n{qual}")
        x = s.signal(self.name)
        i1 = int(t * s.fs); i0 = max(0, i1 - int(10 * s.fs))
        a = self.ax_raw; a.clear()
        seg = x[i0:i1]
        a.plot(np.arange(seg.size) / s.fs + i0 / s.fs, seg, "k", lw=0.5)
        a.set_xlim(max(0, t - 10), max(10, t)); a.set_xlabel("s"); a.set_ylabel("uV")
        a.set_title("raw EEG, 10 s ending at the cursor", fontsize=9)
        self.fig.canvas.draw_idle()

    def save(self, path):
        self.fig.savefig(path, dpi=110, bbox_inches="tight")

    def interactive(self):
        import matplotlib.pyplot as plt
        from matplotlib.widgets import Slider, RadioButtons
        self.fig.subplots_adjust(bottom=0.1)
        ax = self.fig.add_axes([0.15, 0.02, 0.7, 0.025])
        sl = Slider(ax, "t (s)", 0, self.s.duration, valinit=0, valstep=1.0)
        sl.on_changed(self.set_time)
        names = [d["name"] for d in self.s.derivations]
        if len(names) > 1:
            rax = self.fig.add_axes([0.01, 0.4, 0.07, 0.12])
            rb = RadioButtons(rax, names, active=names.index(self.name))
            rb.on_clicked(self.set_derivation)
            self._rb = rb
        def key(ev):
            step = {"left": -10, "right": 10, "shift+left": -60, "shift+right": 60}.get(ev.key)
            if step:
                sl.set_val(float(np.clip(self.t + step, 0, self.s.duration)))
        self.fig.canvas.mpl_connect("key_press_event", key)
        self._slider = sl
        plt.show()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Replay a recorded OAM session (research use only)")
    ap.add_argument("session", help="session folder containing oam.db and raw.edf or raw_chunks/")
    ap.add_argument("--derivation", default=None)
    ap.add_argument("--png", default=None, help="write one picture instead of opening a window")
    ap.add_argument("--t", type=float, default=None, help="time in seconds for --png (default: end)")
    a = ap.parse_args(argv)
    sess = Session(a.session)
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
    r = Replay(sess, a.derivation)
    if a.png:
        r.set_time(sess.duration if a.t is None else a.t)
        r.save(a.png)
        print("wrote", a.png)
    else:
        r.interactive()


if __name__ == "__main__":
    main()
