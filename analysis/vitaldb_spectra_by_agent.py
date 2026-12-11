# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
EXPLORATORY (mechanism): why does OpenIBIS-R read higher than BIS under propofol TIVA?

Compares, at matched RECORDED BIS, the EEG spectrum and OpenIBIS-R's internal quantities
between TIVA and volatile cases (classes from analysis/vitaldb_offset_explore.classify).
Uses the 44 cases already analysed (15 hypothesis-generating + 29 confirmation), so this
is description, not a test.

For each paired time (as oam.vitaldb_compare: SQI >= 50, latest valid OpenIBIS-R epoch
within 1 s) we keep OpenIBIS-R's components (c1 = high 30-47 minus mid 11-20 Hz power, dB;
c2 = very-high power concentration, dB; c3 = low 0.5-4 minus mid, dB), the sedation and
general scores, the general weight, and the latest 2 s spectrum OpenIBIS-R computed.
Per case and recorded-BIS bin we average these (spectra in dB), so each case counts once.

Usage:
  python analysis/vitaldb_spectra_by_agent.py --cases ... --out results/spectra_by_agent
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oam import openibis as oi, vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402
from vitaldb_offset_explore import EXTRA, DRUG_TOL_S, classify  # noqa: E402

BINS = [(20, 30), (30, 40), (40, 50), (50, 60), (60, 70)]
COMP = ("depth", "c_sedation_db", "c_general_db", "c_lowmid_db", "sedation_score",
        "general_score", "general_weight", "bsr")
FREQ = np.arange(oi.N_BINS) * 0.5


def run_rows(eeg, fs):
    """Streaming OpenIBIS per contiguous segment, keeping components and log spectra."""
    out = {k: [] for k in ("t", "valid") + COMP}
    psd = []
    for a, b in cmp.contiguous_runs(eeg, int(cmp.MIN_SEGMENT_S * fs)):
        for r in oi.OpenIBIS().push(eeg[a:b]):
            out["t"].append(a / fs + r.t_data_end_s)
            out["valid"].append(r.valid)
            for k in COMP:
                out[k].append(getattr(r, k))
            with np.errstate(divide="ignore", invalid="ignore"):
                psd.append(10 * np.log10(r.psd).astype(np.float32))
    o = {k: np.asarray(v) for k, v in out.items()}
    P = np.array(psd) if psd else np.zeros((0, oi.N_BINS), np.float32)
    # carry the last available spectrum forward over burst-suppressed epochs (NaN rows)
    ok = np.isfinite(P[:, 0]) if P.size else np.zeros(0, bool)
    idx = np.where(ok, np.arange(len(P)), -1)
    idx = np.maximum.accumulate(idx) if idx.size else idx
    P = np.where((idx >= 0)[:, None], P[np.clip(idx, 0, None)], np.nan)
    return o, P


def analyse_case(cl, caseid):
    bc = cl.load_bis(caseid, numeric_tracks=EXTRA)
    eeg = bc.eeg.get(cmp.EEG_TRACK)
    if eeg is None:
        raise ValueError("no EEG")
    o, P = run_rows(eeg, bc.fs)
    bis, sqi = bc.numeric["BIS/BIS"], bc.numeric["BIS/SQI"]
    tb, vb = bis.t, bis.v
    v = o["valid"]
    tv = o["t"][v]
    i = np.searchsorted(tv, tb, side="right") - 1
    ok = (i >= 0)
    ok[ok] &= (tb[ok] - tv[i[ok]]) <= cmp.PAIR_TOLERANCE_S
    sq = cmp._sample_hold(sqi.t, sqi.v, tb, 5.0)
    ok &= (sq >= cmp.SQI_MIN) & (vb >= 0) & (vb <= 100)
    rows = np.flatnonzero(v)[i[ok]]
    tb_k, bis_k = tb[ok], vb[ok]

    def at(name):
        tr = bc.numeric.get(name)
        return cmp._sample_hold(tr.t, tr.v, tb_k, DRUG_TOL_S) if tr is not None else np.full(tb_k.size, np.nan)

    agent = classify(at("Primus/MAC"), at("Orchestra/PPF20_CE"))
    res = dict(caseid=caseid, agent=agent, bins={})
    for lo, hi in BINS:
        m = (bis_k >= lo) & (bis_k < hi)
        if m.sum() < 120:                     # at least ~2 min of paired values in the bin
            continue
        rr = rows[m]
        d = {k: float(np.nanmean(o[k][rr])) for k in COMP}
        d["bis"] = float(np.mean(bis_k[m]))
        d["n"] = int(m.sum())
        with np.errstate(all="ignore"):
            d["psd_db"] = np.nanmean(P[rr], axis=0).tolist()
        res["bins"][f"{lo}-{hi}"] = d
    return res


def summarise(results, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    groups = ("TIVA", "volatile")
    colours = {"TIVA": "tab:red", "volatile": "tab:blue"}
    lines = ["# Spectra and OpenIBIS-R components by agent at matched recorded BIS", "",
             "Exploratory. Each value: median across cases of the per-case mean in that BIS bin "
             "(n cases in brackets).", ""]
    fig, axs = plt.subplots(2, len(BINS) - 1, figsize=(16, 6.5), sharex=True, squeeze=False)
    for j, (lo, hi) in enumerate(BINS[:-1]):
        key = f"{lo}-{hi}"
        med = {}
        for g in groups:
            S = np.array([r["bins"][key]["psd_db"] for r in results if r["agent"] == g and key in r["bins"]])
            if len(S) < 3:
                continue
            med[g] = np.nanmedian(S, axis=0)
            q1, q3 = np.nanpercentile(S, [25, 75], axis=0)
            axs[0, j].plot(FREQ, med[g], color=colours[g], label=f"{g} (n={len(S)})")
            axs[0, j].fill_between(FREQ, q1, q3, color=colours[g], alpha=0.15)
        if len(med) == 2:
            axs[1, j].plot(FREQ, med["TIVA"] - med["volatile"], color="k")
        axs[1, j].axhline(0, color="grey", lw=0.5)
        for band, c in (((11, 20), "green"), ((30, 47), "orange"), ((0.5, 4), "purple")):
            axs[1, j].axvspan(*band, color=c, alpha=0.08)
        axs[0, j].set_title(f"recorded BIS {lo}-{hi}", fontsize=9)
        axs[0, j].legend(fontsize=7)
        axs[1, j].set_xlabel("Hz")
    axs[0, 0].set_ylabel("power, dB re 1 uV^2 (median, IQR)")
    axs[1, 0].set_ylabel("TIVA minus volatile, dB")
    axs[1, 0].text(0.5, 0.02, "shading: low 0.5-4 (purple), mid 11-20 (green), high 30-47 (orange)",
                   transform=axs[1, 0].transAxes, fontsize=6)
    fig.suptitle("EXPLORATORY - VitalDB frontal EEG spectra (OpenIBIS-R 2 s epochs), TIVA vs volatile at matched recorded BIS", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "spectra_by_agent.png", dpi=120)
    plt.close(fig)

    lines.append("| quantity | " + " | ".join(f"BIS {lo}-{hi} TIVA / volatile" for lo, hi in BINS) + " |")
    lines.append("|---|" + "---|" * len(BINS))
    table = {}
    for k in ("bis",) + COMP:
        cells = []
        for lo, hi in BINS:
            key = f"{lo}-{hi}"
            vals = {}
            for g in groups:
                xs = [r["bins"][key][k] for r in results if r["agent"] == g and key in r["bins"]]
                vals[g] = (float(np.nanmedian(xs)) if xs else np.nan, len(xs))
            table.setdefault(k, {})[key] = vals
            cells.append(f"{vals['TIVA'][0]:.1f} ({vals['TIVA'][1]}) / {vals['volatile'][0]:.1f} ({vals['volatile'][1]})")
        lines.append(f"| {k} | " + " | ".join(cells) + " |")
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    (out / "summary.json").write_text(json.dumps(table, indent=1))

    # components vs recorded BIS
    fig, axs = plt.subplots(1, 4, figsize=(16, 3.6))
    for ax, k in zip(axs, ("c_sedation_db", "c_general_db", "c_lowmid_db", "general_weight")):
        for g in groups:
            xs, ys = [], []
            for lo, hi in BINS:
                key = f"{lo}-{hi}"
                v = [r["bins"][key][k] for r in results if r["agent"] == g and key in r["bins"]]
                if len(v) >= 3:
                    xs.append((lo + hi) / 2)
                    ys.append(np.nanmedian(v))
            ax.plot(xs, ys, "o-", color=colours[g], label=g)
        ax.set_title(k, fontsize=9)
        ax.set_xlabel("recorded BIS (bin centre)")
    axs[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "components_by_agent.png", dpi=120)
    plt.close(fig)
    print("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cl = vc.VitalDBClient()
    results = []
    for c in a.cases:
        try:
            r = analyse_case(cl, c)
        except Exception as e:
            print(f"[skip] {c}: {e}", file=sys.stderr)
            continue
        print(f"[ok] {c} {r['agent']} bins={list(r['bins'])}", file=sys.stderr, flush=True)
        results.append(r)
        (out / "per_case.json").write_text(json.dumps(results))
    summarise([r for r in results if r["agent"] in ("TIVA", "volatile")], out)
    print(vc.ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()
