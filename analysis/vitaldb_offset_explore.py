# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
EXPLORATORY: what goes with the OpenIBIS-R minus recorded BIS difference on VitalDB?

For each case: run the same pairing as oam.vitaldb_compare, then attach, at each paired
time, the BIS monitor's suppression ratio (BIS/SR) and EMG (BIS/EMG), OpenIBIS-R's own
burst suppression ratio, and the anaesthetic: end-tidal sevoflurane/desflurane and MAC
(Primus), and propofol effect-site concentration (Orchestra PPF20_CE).

Maintenance is classed per case from the drug tracks: "TIVA" if propofol Ce > 1 ug/ml
for most of the paired time and MAC < 0.3; "volatile" if MAC >= 0.3 for most of it;
otherwise "mixed/unclear". These thresholds are OAM choices, set before looking.

Usage:
  python analysis/vitaldb_offset_explore.py --cases 169 517 ... --out results/offset_explore
Writes per_case.csv and pairs.csv.gz (git-ignored; derived from VitalDB, CC BY 4.0).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oam import vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402

DRUG_TRACKS = ("Primus/EXP_SEVO", "Primus/EXP_DES", "Primus/MAC", "Orchestra/PPF20_CE",
               "Orchestra/RFTN20_CE")
EXTRA = vc.BIS_NUMERIC_TRACKS + DRUG_TRACKS
DRUG_TOL_S = 15.0


def classify(mac, ppf):
    m = np.nan_to_num(mac, nan=0.0)
    p = np.nan_to_num(ppf, nan=0.0)
    if np.mean(m >= 0.3) > 0.5:
        return "volatile"
    if np.mean(p > 1.0) > 0.5 and np.mean(m < 0.3) > 0.5:
        return "TIVA"
    return "mixed/unclear"


def analyse_case(cl, caseid):
    bc = cl.load_bis(caseid, numeric_tracks=EXTRA)
    r, p = cmp.compare_case(bc, f"case{caseid}")
    o = p["oi_series"]
    t_o, v_o, bsr_o = o["t"], o["valid"], o["bsr"]
    t = p["t"]

    def at(name, tol):
        tr = bc.numeric.get(name)
        return cmp._sample_hold(tr.t, tr.v, t, tol) if tr is not None else np.full(t.size, np.nan)

    cols = dict(t=t, openibis=p["openibis"], bis=p["bis"], diff=p["openibis"] - p["bis"],
                bis_sr=at("BIS/SR", 5), bis_emg=at("BIS/EMG", 5),
                oi_bsr=cmp._sample_hold(t_o[v_o], bsr_o[v_o], t, cmp.PAIR_TOLERANCE_S),
                sevo=at("Primus/EXP_SEVO", DRUG_TOL_S), des=at("Primus/EXP_DES", DRUG_TOL_S),
                mac=at("Primus/MAC", DRUG_TOL_S), ppf_ce=at("Orchestra/PPF20_CE", DRUG_TOL_S),
                rftn_ce=at("Orchestra/RFTN20_CE", DRUG_TOL_S))
    info = cl.case_info(caseid) or {}
    agent = classify(cols["mac"], cols["ppf_ce"])
    deep = cols["bis"] < 40
    summ = dict(caseid=caseid, agent=agent, age=info.get("age"), sex=info.get("sex"),
                optype=info.get("optype"), n=r.n_pairs, bias=r.bias, r=r.pearson_r,
                bias_bis_lt40=float(np.mean(cols["diff"][deep])) if deep.any() else np.nan,
                frac_bis_lt40=float(np.mean(deep)),
                mean_mac=float(np.nanmean(cols["mac"])) if np.isfinite(cols["mac"]).any() else np.nan,
                mean_ppf_ce=float(np.nanmean(cols["ppf_ce"])) if np.isfinite(cols["ppf_ce"]).any() else np.nan,
                mean_bis_sr=float(np.nanmean(cols["bis_sr"])), mean_oi_bsr=float(np.nanmean(cols["oi_bsr"])),
                mean_bis_emg=float(np.nanmean(cols["bis_emg"])))
    return summ, cols


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cl = vc.VitalDBClient(a.cache)
    rows, allp = [], []
    for c in a.cases:
        try:
            s, cols = analyse_case(cl, c)
        except Exception as e:
            print(f"[skip] {c}: {e}", file=sys.stderr)
            continue
        print(f"[ok] {c} {s['agent']} bias={s['bias']:.1f}", file=sys.stderr)
        rows.append(s)
        cols["caseid"] = np.full(cols["t"].size, c)
        allp.append(cols)
    with open(out / "per_case.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    keys = list(allp[0])
    with gzip.open(out / "pairs.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for cols in allp:
            w.writerows(zip(*[cols[k] for k in keys]))
    print(vc.ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()


def confirm(per_case_csv, out_md=None):
    """H1/H2 of docs/validation/vitaldb_prereg_agent_offset.md, on a per_case.csv and pairs.csv.gz."""
    import pandas as pd
    from scipy import stats
    pc = pd.read_csv(per_case_csv)
    pairs = pd.read_csv(Path(per_case_csv).with_name("pairs.csv.gz"))
    L = [f"Cases processed: {len(pc)}; classes: {pc.agent.value_counts().to_dict()}"]
    tiva = pc.loc[pc.agent == "TIVA", "bias"].to_numpy()
    vol = pc.loc[pc.agent == "volatile", "bias"].to_numpy()
    if min(len(tiva), len(vol)) < 5:
        L.append("H1: untestable (fewer than 5 cases in a group).")
    else:
        u = stats.mannwhitneyu(tiva, vol, alternative="greater")
        rng = np.random.default_rng(0)
        boots = [np.median(rng.choice(tiva, tiva.size)) - np.median(rng.choice(vol, vol.size)) for _ in range(5000)]
        L.append(f"H1: TIVA median {np.median(tiva):.1f} (n={tiva.size}), volatile median {np.median(vol):.1f} "
                 f"(n={vol.size}); difference {np.median(tiva) - np.median(vol):.1f} "
                 f"(95% CI {np.quantile(boots, .025):.1f} to {np.quantile(boots, .975):.1f}); "
                 f"Mann-Whitney U={u.statistic:.0f}, one-sided p={u.pvalue:.2g}")
    pairs["band"] = pd.cut(pairs.bis, [0, 40, 60, 80, 101], right=False)
    ag = dict(zip(pc.caseid, pc.agent))
    pairs["agent"] = pairs.caseid.map(ag)
    by = pairs.groupby(["caseid", "band"], observed=True)["diff"].agg(["mean", "count"]).reset_index()
    t = by[by.caseid.map(ag) == "TIVA"]
    w = t.pivot(index="caseid", columns="band", values="mean")
    n = t.pivot(index="caseid", columns="band", values="count")
    b0, b1 = w.columns[0], w.columns[1]
    ok = (n[b0] >= 300) & (n[b1] >= 300)
    if ok.sum() >= 5:
        s = stats.wilcoxon(w.loc[ok, b0], w.loc[ok, b1], alternative="greater")
        L.append(f"H2: TIVA cases with both bands (n={int(ok.sum())}): median diff BIS<40 {w.loc[ok, b0].median():.1f}, "
                 f"BIS 40-60 {w.loc[ok, b1].median():.1f}; Wilcoxon one-sided p={s.pvalue:.2g}")
    else:
        L.append(f"H2: untestable (only {int(ok.sum())} TIVA cases with >=300 pairs in both bands).")
    L.append("Descriptive, mean difference by agent and BIS band (pairs):")
    L.append(pairs.groupby(["agent", "band"], observed=True)["diff"].agg(["mean", "count"]).round(1).to_string())
    for grp, col in (("TIVA", "mean_ppf_ce"), ("volatile", "mean_mac")):
        g = pc[pc.agent == grp]
        if len(g) >= 4:
            L.append(f"Spearman, per-case bias vs {col} ({grp}): rho={stats.spearmanr(g[col], g.bias).statistic:.2f}")
    txt = "\n".join(L)
    print(txt)
    if out_md:
        Path(out_md).write_text(txt + "\n")
    return txt
