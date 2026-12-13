# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
snapshot.py - render the dashboard layout to a PNG with matplotlib (no Qt needed).

Used to check the data that feeds the live dashboard and to produce figures for reports.
    python -m oam.snapshot --out demo.png        # runs the synthetic source and draws the result
Research use only.
"""
from __future__ import annotations
import argparse
import numpy as np
from .display import DisplayBuffer, colour_lut, DSA_DB_RANGE


def render(snap, path, title="OpenAnaesthesia Monitor - RESEARCH USE ONLY"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    names = list(snap["raw"])
    cmap = ListedColormap(colour_lut() / 255.0)
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(4, len(names), height_ratios=[0.8, 2, 1.4, 1.4], hspace=0.7)
    fig.suptitle(title, color="darkred", fontweight="bold")
    for j, n in enumerate(names):
        r = snap["latest"].get(n)
        ax = fig.add_subplot(gs[0, j]); ax.axis("off")
        if r is None:
            ax.text(0, 0.5, f"{n}: no result yet")
        else:
            txt = f"{n}   OpenIBIS-R {r.depth:5.1f}" if r.valid else f"{n}   OpenIBIS-R --  (INVALID)"
            ax.text(0, 0.62, txt, fontsize=16, fontweight="bold", color="black" if r.valid else "grey")
            mk = snap.get("metrics", {}).get(n)
            mm = mk[0] if mk else None
            bsr = mm.bsr if mm is not None and mm.bsr == mm.bsr else float("nan")
            sef = mm.sef95 if mm is not None else float("nan")
            sqi = mm.sqi if mm is not None else float("nan")
            ax.text(0, 0.35, f"BSR (OpenBSR) {bsr:.0f}%   SEF95 {sef:.1f} Hz   OAM SQI {sqi:.0f}", fontsize=9)
            ax.text(0, 0.1, f"index BSR {r.bsr:.0f}%   sed {r.c_sedation_db:.1f} dB  gen {r.c_general_db:.1f} dB  "
                            f"low/mid {r.c_lowmid_db:.1f} dB   w_gen {r.general_weight:.2f}  w_bsr {r.bsr_weight:.2f}"
                            f"{'   K-complex' if r.sawtooth else ''}", fontsize=8)
        ax = fig.add_subplot(gs[1, j])
        m = snap["dsa"][n]; f = snap["freqs"]; t_end = snap["dsa_t"][n]; span = m.shape[1]
        ax.imshow(m, origin="lower", aspect="auto", cmap=cmap, vmin=DSA_DB_RANGE[0], vmax=DSA_DB_RANGE[1],
                  extent=[(t_end - span) / 60, t_end / 60, f[0], f[-1]])
        for fl in (30, 47):
            ax.axhline(fl, color="white", lw=0.6, ls="--")      # 30-47 Hz band (PHIL-006)
        ax.set_ylabel("Hz"); ax.set_title(f"DSA {n} (dashed: 30-47 Hz band)", fontsize=9)
        ax = fig.add_subplot(gs[2, j])
        tr = snap["trend"][n]
        if tr.size:
            ok = tr[:, 3] > 0
            ax.plot(tr[:, 0] / 60, np.where(ok, tr[:, 1], np.nan), "k", lw=1, label="OpenIBIS-R")
            ax.plot(tr[:, 0] / 60, tr[:, 2], color="tab:red", lw=0.8, label="BSR %")
            ax.legend(fontsize=7, loc="upper right")
        ax.set_ylim(0, 100); ax.set_xlabel("minutes"); ax.set_title("trend (invalid values not drawn)", fontsize=9)
        ax = fig.add_subplot(gs[3, j])
        x = snap["raw"][n]
        ax.plot(np.arange(x.size) / 128.0, x, "k", lw=0.5); ax.set_xlabel("s"); ax.set_ylabel("uV")
        ax.set_title("raw EEG, last 10 s", fontsize=9)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main(argv=None):
    from .sources import SyntheticSource
    from .pipeline import Monitor, Derivation
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="oam_snapshot.png")
    a = ap.parse_args(argv)
    src = SyntheticSource([("awake", 150), ("sedated", 150), ("ga", 300)])
    names = ["L", "R"]
    buf = DisplayBuffer(names)
    mon = Monitor(src, [Derivation("L", 0), Derivation("R", 1)], on_result=buf.on_result, on_samples=buf.on_samples,
                  on_metrics=buf.on_metrics)
    mon.run(600)
    render(buf.snapshot(), a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
