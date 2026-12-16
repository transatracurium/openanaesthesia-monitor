# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
dashboard.py - live display (PyQt6 + pyqtgraph). RESEARCH USE ONLY.

    python -m oam.dashboard --board synthetic --realtime            # no hardware needed
    python -m oam.dashboard --board cyton --port /dev/ttyUSB0 --out ./case001
    python -m oam.dashboard --vitaldb 4685 --start-min 20 --minutes 40 --realtime --speed 10
        # plays a VitalDB case's recorded EEG; the recorded BIS is drawn grey for comparison

Layout (OAM specification section 14, for the modules that exist so far): per derivation a
tile led by the OAM Kugler-type stage (intended primary output, currently non-functional; research display only; the notice in
oam.kugler.RESEARCH_NOTICE is drawn with it) with OpenIBIS-R, BSR,
SEF95 and SQI beneath it; a Kugler stage trend; a DSA with the 30-47 Hz band marked; an
OpenIBIS-R/BSR trend; and the raw EEG. Buttons mark events. Invalid values are shown greyed and
labelled INVALID, never hidden or replaced (PHIL-005).

STATUS: the data layer behind this window (oam.display, oam.dsa) is tested without a screen.
This window itself has NOT been run on a real display yet - expect first-run fixes.
EMG, open nociception index and cerebral oximetry tiles do not exist yet.
"""
from __future__ import annotations
import argparse
import sys
import threading
from pathlib import Path

import numpy as np

from .display import DisplayBuffer, colour_lut, DSA_DB_RANGE
from .kugler_research import RESEARCH_NOTICE, STAGES, WITHHELD, ALERT_TEXT
from .pipeline import Monitor, Derivation, EVENT_CODES
from .sources import BrainFlowSource, SyntheticSource, VitalDBSource
from .storage import SQLiteStore, make_recorder

REFRESH_MS = 200          # 5 frames per second is ample for a 0.5 s update rate


def build_monitor(args, buf):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.vitaldb is not None:
        src = VitalDBSource(args.vitaldb, start_s=args.start_min * 60,
                            duration_s=None if args.minutes is None else args.minutes * 60,
                            realtime=args.realtime, speed=args.speed)
        for name, (t, v) in src.reference.items():
            buf.set_reference(name, t, v)
    elif args.board == "synthetic":
        src = SyntheticSource([("awake", 150), ("sedated", 150), ("ga", 600)], realtime=args.realtime)
    else:
        src = BrainFlowSource("synthetic" if args.board == "bf-synthetic" else args.board, args.port)
    ders = []
    for s in (args.derivation or ["L:0", "R:1"]):
        p = s.split(":")
        ders.append(Derivation(p[0], int(p[1]), int(p[2]) if len(p) > 2 else None))
    names = [f"ch{i + 1}" for i in range(src.n_ch)]
    rec, _ = make_recorder(out, names, src.fs, prefer_edf=not args.no_edf)
    mon = Monitor(src, ders, SQLiteStore(out / "oam.db"), rec, names,
                  on_result=buf.on_result, on_samples=buf.on_samples,
                  on_metrics=buf.on_metrics)
    return mon, [d.name for d in ders]


def main(argv=None):
    ap = argparse.ArgumentParser(description="OAM live dashboard (research use only)")
    ap.add_argument("--board", default="synthetic", help="cyton | cyton_daisy | ganglion | bf-synthetic | synthetic")
    ap.add_argument("--port", default=None)
    ap.add_argument("--out", default="oam_session")
    ap.add_argument("--derivation", action="append", default=None)
    ap.add_argument("--realtime", action="store_true", help="(synthetic) run at real-time speed")
    ap.add_argument("--no-edf", action="store_true")
    ap.add_argument("--auto-quit", type=float, default=None, help="close the window after this many seconds (smoke test)")
    ap.add_argument("--vitaldb", type=int, default=None, help="play this VitalDB case's recorded EEG instead of a board")
    ap.add_argument("--start-min", type=float, default=0.0, help="(VitalDB) start this many minutes into the case")
    ap.add_argument("--minutes", type=float, default=None, help="(VitalDB) play this many minutes")
    ap.add_argument("--speed", type=float, default=1.0, help="(VitalDB, with --realtime) playback speed multiple")
    ap.add_argument("--screenshot", default=None, help="save a PNG of the window just before --auto-quit closes it")
    args = ap.parse_args(argv)

    try:
        import pyqtgraph as pg
        from pyqtgraph.Qt import QtCore, QtWidgets, QtGui
    except ImportError:
        sys.exit("The dashboard needs PyQt6 and pyqtgraph:  pip install PyQt6 pyqtgraph")

    pg.setConfigOptions(imageAxisOrder="row-major", antialias=False, background="w", foreground="k")

    # the buffer needs the derivation names before the monitor exists
    default_der = ["EEG1:0", "EEG2:1"] if args.vitaldb is not None else ["L:0", "R:1"]
    args.derivation = args.derivation or default_der
    names = [(s.split(":")[0]) for s in args.derivation]
    buf = DisplayBuffer(names)
    mon, names = build_monitor(args, buf)
    stop = threading.Event()
    worker = threading.Thread(target=lambda: mon.run(None, stop), daemon=True, name="oam-acquisition")

    app = QtWidgets.QApplication(sys.argv[:1])
    win = QtWidgets.QWidget()
    win.setWindowTitle("OpenAnaesthesia Monitor - RESEARCH USE ONLY")
    root = QtWidgets.QVBoxLayout(win)

    banner = QtWidgets.QLabel("RESEARCH USE ONLY - NOT A MEDICAL DEVICE - DO NOT USE TO GUIDE PATIENT CARE")
    banner.setStyleSheet("background:#8b0000;color:white;font-weight:bold;padding:4px;")
    banner.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
    root.addWidget(banner)
    if args.vitaldb is not None:
        src_lbl = QtWidgets.QLabel(
            f"PLAYBACK of VitalDB case {args.vitaldb} from {args.start_min:g} min (BIS sensor EEG1/EEG2, 128 Hz). "
            "Data: VitalDB, Lee HC et al., Sci Data 2022;9:279, CC BY 4.0.")
        src_lbl.setStyleSheet("background:#1f3a5f;color:white;padding:3px;")
        root.addWidget(src_lbl)

    lut = np.zeros((256, 4), np.uint8)
    lut[:, :3] = colour_lut()
    lut[:, 3] = 255

    cols = QtWidgets.QHBoxLayout()
    root.addLayout(cols, 1)
    parts = {}
    for n in names:
        col = QtWidgets.QVBoxLayout()
        cols.addLayout(col, 1)
        tile = QtWidgets.QLabel(f"{n}: waiting for data")
        tile.setStyleSheet("font-size:36px;font-weight:bold;")
        second = QtWidgets.QLabel("")
        second.setStyleSheet("font-size:20px;")
        detail = QtWidgets.QLabel("")
        detail.setStyleSheet("font-size:12px;")
        col.addWidget(tile)
        notice = QtWidgets.QLabel(RESEARCH_NOTICE)
        notice.setWordWrap(True)
        notice.setStyleSheet("font-size:12px;font-weight:bold;color:darkred;")
        col.addWidget(notice)
        col.addWidget(second)
        col.addWidget(detail)

        kplot = pg.PlotWidget(title="OAM Kugler-type stage; invalid values not drawn<br>" + RESEARCH_NOTICE)
        kplot.setYRange(-0.5, len(STAGES) - 0.5)
        kplot.invertY(True)                                   # A0 at the top, F at the bottom
        major = [(i, s_) for i, s_ in enumerate(STAGES) if s_ in ("A0", "B0", "C0", "D0", "F")]
        minor = [(i, s_) for i, s_ in enumerate(STAGES) if s_ not in dict(major).values()]
        kplot.getAxis("left").setTicks([major, minor])      # minor labels appear when there is room
        kplot.showGrid(y=True, alpha=0.15)
        kplot.setLabel("bottom", "minutes (0 = now)")
        c_k = kplot.plot(pen=pg.mkPen("b", width=2))
        col.addWidget(kplot, 2)

        dsa_plot = pg.PlotWidget(title=f"DSA {n}  (dashed lines: 30 and 47 Hz)")
        dsa_img = pg.ImageItem()
        dsa_img.setLookupTable(lut)
        dsa_img.setLevels(DSA_DB_RANGE)
        dsa_plot.addItem(dsa_img)
        for fl in (30, 47):
            dsa_plot.addItem(pg.InfiniteLine(pos=fl, angle=0, pen=pg.mkPen("w", style=QtCore.Qt.PenStyle.DashLine)))
        dsa_plot.setLabel("left", "Hz")
        dsa_plot.setLabel("bottom", "minutes (0 = now)")
        col.addWidget(dsa_plot, 3)

        ref_txt = "; recorded BIS grey" if "BIS/BIS" in buf.snapshot()["reference"] else ""
        trend = pg.PlotWidget(title=f"OpenIBIS-R (open BIS-type index, black) and BSR % (red){ref_txt}; invalid values not drawn")
        trend.setYRange(0, 100)
        c_ref = trend.plot(pen=pg.mkPen((150, 150, 150), width=2))
        c_idx = trend.plot(pen=pg.mkPen("k", width=2))
        c_bsr = trend.plot(pen=pg.mkPen("r"))
        col.addWidget(trend, 2)

        raw = pg.PlotWidget(title="raw EEG, last 10 s (uV)")
        c_raw = raw.plot(pen=pg.mkPen("k", width=1))
        col.addWidget(raw, 2)
        parts[n] = dict(tile=tile, second=second, detail=detail, dsa_img=dsa_img, dsa_plot=dsa_plot,
                        c_idx=c_idx, c_bsr=c_bsr, c_raw=c_raw, c_k=c_k, c_ref=c_ref)

    row = QtWidgets.QHBoxLayout()
    root.addLayout(row)
    row.addWidget(QtWidgets.QLabel("Mark event:"))
    last_event = QtWidgets.QLabel("")
    labels = dict(IND="Induction", INT="Intubation", INC="Incision", PIN="Pin / stimulus",
                  STIM="Stimulus", CLOS="Closure", EXT="Extubation")
    for code in EVENT_CODES:
        b = QtWidgets.QPushButton(labels.get(code, code))
        b.clicked.connect(lambda _=False, c=code: (mon.request_event(c), buf.add_event(mon.stream_time(), c),
                                                   last_event.setText(f"last event: {c} at {mon.stream_time():.0f} s")))
        row.addWidget(b)
    row.addWidget(last_event)
    row.addStretch(1)

    def refresh():
        s = buf.snapshot()
        for n in names:
            p = parts[n]
            r = s["latest"].get(n)
            mk = s.get("metrics", {}).get(n)
            mm, kk = (mk[0], mk[1]) if mk else (None, None)
            if kk is not None and kk.valid:
                st_txt = "depth withheld" if kk.stage == WITHHELD else kk.stage
                al = f"   [{ALERT_TEXT}]" if getattr(kk, "alert", False) else ""
                p["tile"].setText(f"{n}   Kugler-type stage {st_txt}{al}")
                p["tile"].setStyleSheet("font-size:36px;font-weight:bold;color:black;")
            else:
                p["tile"].setText(f"{n}   Kugler-type stage --   INVALID")
                p["tile"].setStyleSheet("font-size:36px;font-weight:bold;color:grey;")
            bsr_txt = f"BSR {mm.bsr:.0f}%" if mm is not None and mm.bsr == mm.bsr else "BSR --"
            extra = (f"   SEF95 {mm.sef95:4.1f} Hz   SQI {mm.sqi:3.0f}" if mm is not None else "")
            oi = (f"OpenIBIS-R {r.depth:5.1f}" if r is not None and r.valid else "OpenIBIS-R -- (invalid)")
            rb = ""
            ref = s["reference"].get("BIS/BIS")
            if ref is not None and r is not None:
                sel = ref[0] <= r.t_data_end_s
                if sel.any():
                    rb = f"   [recorded BIS {ref[1][sel][-1]:.0f}]"
            p["second"].setText(f"{oi}   {bsr_txt}{extra}{rb}")
            if r is not None:
                p["detail"].setText(
                    f"sedation {r.c_sedation_db:.1f} dB | general {r.c_general_db:.1f} dB | low/mid {r.c_lowmid_db:.1f} dB | "
                    f"weights gen {r.general_weight:.2f} bsr {r.bsr_weight:.2f} (index's own BSR {r.bsr:.0f}%) | window {r.n_window_epochs} epochs"
                    f"{' | K-complex detected' if r.sawtooth else ''}{'' if r.psd_available else ' | no spectrum (burst suppression)'}")
            kt = s.get("kugler_trend", {}).get(n)
            if kt is not None and kt.size:
                xk = (kt[:, 0] - kt[-1, 0]) / 60.0
                p["c_k"].setData(xk, np.where(kt[:, 2] > 0, kt[:, 1], np.nan), connect="finite")
            m = s["dsa"][n]
            span_min = m.shape[1] / 60.0
            p["dsa_img"].setImage(m, autoLevels=False)
            p["dsa_img"].setRect(QtCore.QRectF(-span_min, s["freqs"][0], span_min, s["freqs"][-1] - s["freqs"][0]))
            tr = s["trend"][n]
            if tr.size:
                t_now = tr[-1, 0]
                x = (tr[:, 0] - t_now) / 60.0
                p["c_idx"].setData(x, np.where(tr[:, 3] > 0, tr[:, 1], np.nan), connect="finite")
                p["c_bsr"].setData(x, tr[:, 2])
                ref = s["reference"].get("BIS/BIS")
                if ref is not None:
                    sel = ref[0] <= t_now
                    p["c_ref"].setData((ref[0][sel] - t_now) / 60.0, ref[1][sel])
            raw = s["raw"][n]
            p["c_raw"].setData(np.arange(raw.size) / 128.0, raw)

    timer = QtCore.QTimer()
    timer.timeout.connect(refresh)
    timer.start(REFRESH_MS)

    if args.auto_quit:
        if args.screenshot:
            QtCore.QTimer.singleShot(int(args.auto_quit * 1000) - 300, lambda: (refresh(), win.grab().save(args.screenshot)))
        QtCore.QTimer.singleShot(int(args.auto_quit * 1000), app.quit)
    worker.start()
    win.resize(1500, 950)
    win.show()
    code = app.exec()
    stop.set()
    worker.join(timeout=5)
    sys.exit(code)


if __name__ == "__main__":
    main()
