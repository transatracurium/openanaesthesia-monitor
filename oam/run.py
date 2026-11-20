# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""CLI:  python -m oam.run --board synthetic --duration 300 --out ./session1
         python -m oam.run --board cyton --port /dev/ttyUSB0 --out ./case001
Research use only."""
import argparse, logging, threading
from pathlib import Path
from .pipeline import Monitor, Derivation
from .sources import BrainFlowSource, SyntheticSource
from .storage import SQLiteStore, make_recorder


def main(argv=None):
    ap = argparse.ArgumentParser(description="OAM Alpha-1 acquisition + OpenIBIS (research use only)")
    ap.add_argument("--board", default="synthetic", help="cyton | cyton_daisy | ganglion | bf-synthetic | synthetic")
    ap.add_argument("--port", default=None, help="serial port of the Cyton dongle, e.g. /dev/ttyUSB0")
    ap.add_argument("--out", default="oam_session")
    ap.add_argument("--duration", type=float, default=None, help="seconds of stream time")
    ap.add_argument("--derivation", action="append", default=None,
                    help="NAME:POS[:NEG] channel indices (0-based); repeatable. default L:0 and R:1")
    ap.add_argument("--realtime", action="store_true", help="(synthetic) pace to the wall clock")
    ap.add_argument("--no-edf", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.board == "synthetic":
        src = SyntheticSource([("awake", 150), ("sedated", 150), ("ga", 300)], realtime=a.realtime)
    else:
        src = BrainFlowSource("synthetic" if a.board == "bf-synthetic" else a.board, a.port)
    ders = []
    for s in (a.derivation or ["L:0", "R:1"]):
        p = s.split(":")
        ders.append(Derivation(p[0], int(p[1]), int(p[2]) if len(p) > 2 else None))
    names = [f"ch{i + 1}" for i in range(src.n_ch)]
    rec, kind = make_recorder(out, names, src.fs, prefer_edf=not a.no_edf)
    logging.info("raw recorder: %s", kind)
    mon = Monitor(src, ders, SQLiteStore(out / "oam.db"), rec, names)
    stop = threading.Event()
    try:
        print(mon.run(a.duration, stop))
    except KeyboardInterrupt:
        stop.set()


if __name__ == "__main__":
    main()
