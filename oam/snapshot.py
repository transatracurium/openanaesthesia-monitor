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
import textwrap
import numpy as np
from .display import DisplayBuffer, colour_lut, DSA_DB_RANGE
from .kugler_research import RESEARCH_NOTICE, STAGES, WITHHELD, ALERT_TEXT


def render(snap, path, title="OpenAnaesthesia Monitor - RESEARCH USE ONLY"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    names = list(snap["raw"])
    cmap = ListedColormap(colour_lut() / 255.0)
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(5, len(names), height_ratios=[1.0, 1.4, 2, 1.4, 1.4], hspace=0.7)
    fig.suptitle(title, color="darkred", fontweight="bold")
    for j, n in enumerate(names):
        r = snap["latest"].get(n)
        mk = snap.get("metrics", {}).get(n)
        mm, kk = (mk[0], mk[1]) if mk else (None, None)
        ax = fig.add_subplot(gs[0, j]); ax.axis("off")
        if kk is not None and kk.valid:
            st_txt = "depth withheld" if kk.stage == WITHHELD else kk.stage
            ax.text(0, 0.72, f"{n}   Kugler-type stage {st_txt}", fontsize=18, fontweight="bold")
            if getattr(kk, "alert", False):
                ax.text(0.62, 0.72, ALERT_TEXT, fontsize=11, fontweight="bold", color="darkred")
        else:
            ax.text(0, 0.72, f"{n}   Kugler-type stage --  (INVALID)", fontsize=18, fontweight="bold", color="grey")
        oi = f"OpenIBIS-R {r.depth:5.1f}" if r is not None and r.valid else "OpenIBIS-R -- (invalid)"
        bsr = mm.bsr if mm is not None and mm.bsr == mm.bsr else float("nan")
        sef = mm.sef95 if mm is not None else float("nan")
        sqi = mm.sqi if mm is not None else float("nan")
        ax.text(0, 0.42, f"{oi}   BSR (OpenBSR) {bsr:.0f}%   SEF95 {sef:.1f} Hz   OAM SQI {sqi:.0f}", fontsize=11)
        if r is not None:
            ax.text(0, 0.12, f"index BSR {r.bsr:.0f}%   sed {r.c_sedation_db:.1f} dB  gen {r.c_general_db:.1f} dB  "
                             f"low/mid {r.c_lowmid_db:.1f} dB   w_gen {r.general_weight:.2f}  w_bsr {r.bsr_weight:.2f}"
                             f"{'   K-complex' if r.sawtooth else ''}", fontsize=8)
        ax = fig.add_subplot(gs[1, j])
        kt = snap.get("kugler_trend", {}).get(n)
        if kt is not None and kt.size:
            ax.step(kt[:, 0] / 60, np.where(kt[:, 2] > 0, kt[:, 1], np.nan), where="post", color="tab:blue", lw=1.2)
        ax.set_ylim(len(STAGES) - 0.5, -0.5)
        ax.set_yticks(range(len(STAGES))); ax.set_yticklabels(STAGES, fontsize=6)
        ax.set_xlabel("minutes"); ax.set_title("OAM Kugler-type stage (invalid values not drawn)\n" + "\n".join(textwrap.wrap(RESEARCH_NOTICE, 70)),
                                                  fontsize=7, color="darkred")
        ax = fig.add_subplot(gs[2, j])
        m = snap["dsa"][n]; f = snap["freqs"]; t_end = snap["dsa_t"][n]; span = m.shape[1]
        ax.imshow(m, origin="lower", aspect="auto", cmap=cmap, vmin=DSA_DB_RANGE[0], vmax=DSA_DB_RANGE[1],
                  extent=[(t_end - span) / 60, t_end / 60, f[0], f[-1]])
        for fl in (30, 47):
            ax.axhline(fl, color="white", lw=0.6, ls="--")      # 30-47 Hz band (PHIL-006)
        ax.set_ylabel("Hz"); ax.set_title(f"DSA {n} (dashed: 30-47 Hz band)", fontsize=9)
        ax = fig.add_subplot(gs[3, j])
        tr = snap["trend"][n]
        if tr.size:
            ok = tr[:, 3] > 0
            ax.plot(tr[:, 0] / 60, np.where(ok, tr[:, 1], np.nan), "k", lw=1, label="OpenIBIS-R (open BIS-type index)")
            ax.plot(tr[:, 0] / 60, tr[:, 2], color="tab:red", lw=0.8, label="BSR %")
            ax.legend(fontsize=7, loc="upper right")
        ax.set_ylim(0, 100); ax.set_xlabel("minutes"); ax.set_title("trend (invalid values not drawn)", fontsize=9)
        ax = fig.add_subplot(gs[4, j])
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
