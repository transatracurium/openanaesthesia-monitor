# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
vitaldb_compare.py - EXPLORATORY comparison of OpenIBIS-R with recorded BIS on VitalDB.

STATUS
    A worked example of strategy Design A (same signal, offline replay; see
    docs/validation/OAM_alpha_test_strategy_0.1_draft.md section 7.2) on open data.
    It is NOT the formal validation: no pre-registered protocol, no statistician review,
    acceptance criteria not set, parameters below chosen by the developer. Never tune
    OpenIBIS-R on the cases used here and then describe them as test data (strategy 8).

WHAT IT DOES, PER CASE
    1. Reads BIS/EEG1_WAV (128 Hz, uV) and the monitor's BIS, SQI and SR tracks from the
       case's .vital file (oam.vitaldb_client).
    2. Splits the EEG at missing samples into contiguous segments. Each segment of at
       least MIN_SEGMENT_S is run through the streaming OpenIBIS engine from a fresh state
       with its 120 s warm-up, so no output depends on data across a gap. No gap filling.
    3. Pairs each recorded BIS value at time t with the latest valid OpenIBIS-R epoch whose
       data end at or before t (within PAIR_TOLERANCE_S). Same clock: both come from one
       .vital file.
    4. Excludes pairs where SQI < SQI_MIN, the recorded BIS is outside 0-100, or the
       OpenIBIS-R epoch is invalid; counts each exclusion.
    5. Estimates the lag of BIS relative to OpenIBIS-R by cross-correlation on a 1 s grid
       (reported separately from agreement, strategy 7.3). Agreement is at zero lag.

POOLED
    Bland-Altman for repeated measures (case as the unit) with cluster-bootstrap CIs,
    per-case and pooled Pearson r, clinical-band confusion matrix and weighted kappa, and
    Pk for OpenIBIS-R predicting the recorded BIS band (strategy 7.4a (b)), with Pk for
    the recorded BIS itself as the trivial reference (1 by construction, so not reported).

COMMAND LINE
    python -m oam.vitaldb_compare --n 15 --seed 2026 --out results/vitaldb_explore
    python -m oam.vitaldb_compare --cases 1 2 3 --out results/x
    python -m oam.vitaldb_compare --vital-files a.vital b.vital --out results/x   # local files
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import agreement as ag
from . import openibis as oi
from . import vitaldb_client as vc

EEG_TRACK = "BIS/EEG1_WAV"
MIN_SEGMENT_S = 180.0
PAIR_TOLERANCE_S = 1.0
SQI_MIN = 50.0
MAX_LAG_S = 60
PARAMS = dict(eeg_track=EEG_TRACK, min_segment_s=MIN_SEGMENT_S, warmup_s=oi.WARMUP_S,
              pair_tolerance_s=PAIR_TOLERANCE_S, sqi_min=SQI_MIN, max_lag_s=MAX_LAG_S,
              band_edges=list(ag.BAND_EDGES))


def contiguous_runs(x, min_len: int):
    """(start, stop) index pairs of finite runs of at least min_len samples."""
    ok = np.isfinite(np.asarray(x, float))
    if not ok.any():
        return []
    edges = np.diff(np.concatenate(([0], ok.astype(np.int8), [0])))
    starts, stops = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    return [(int(a), int(b)) for a, b in zip(starts, stops) if b - a >= min_len]


def openibis_on_segments(eeg, fs=128.0, min_segment_s=MIN_SEGMENT_S):
    """Run OpenIBIS on each contiguous segment. Returns arrays t (s, data end, case clock),
    depth, valid, bsr, and the number of segments used."""
    if abs(fs - oi.FS) > 1e-6:
        raise ValueError(f"OpenIBIS needs {oi.FS} Hz EEG; got {fs}")
    t, depth, valid, bsr, nseg = [], [], [], [], 0
    for a, b in contiguous_runs(eeg, int(min_segment_s * fs)):
        nseg += 1
        rows = oi.OpenIBIS().push(eeg[a:b])
        t += [a / fs + r.t_data_end_s for r in rows]
        depth += [r.depth for r in rows]
        valid += [r.valid for r in rows]
        bsr += [r.bsr for r in rows]
    return (np.array(t, float), np.array(depth, float), np.array(valid, bool),
            np.array(bsr, float), nseg)


def _sample_hold(t_src, v_src, t_query, tol):
    """Latest source value at or before each query time, if within tol seconds; else NaN."""
    t_src, v_src = np.asarray(t_src, float), np.asarray(v_src, float)
    i = np.searchsorted(t_src, t_query, side="right") - 1
    out = np.full(len(t_query), np.nan)
    ok = i >= 0
    ok[ok] &= (t_query[ok] - t_src[i[ok]]) <= tol
    out[ok] = v_src[i[ok]]
    return out


def estimate_lag(t_a, a, t_b, b, max_lag_s=MAX_LAG_S):
    """Lag (s) of series b relative to a that maximises Pearson r on a 1 s grid.
    Positive: b follows a (b responds later). Returns (lag_s, r_at_lag)."""
    lo = max(np.nanmin(t_a), np.nanmin(t_b))
    hi = min(np.nanmax(t_a), np.nanmax(t_b))
    if not np.isfinite(lo) or hi - lo < 4 * max_lag_s:
        return float("nan"), float("nan")
    g = np.arange(np.ceil(lo), np.floor(hi) + 1)
    A = _sample_hold(t_a, a, g, 1.0)
    B = _sample_hold(t_b, b, g, 1.5)
    best = (float("nan"), -np.inf)
    for L in range(-max_lag_s, max_lag_s + 1):
        x = A[max(0, -L):len(A) - max(0, L)]
        y = B[max(0, L):len(B) - max(0, -L)]
        m = np.isfinite(x) & np.isfinite(y)
        if m.sum() < 60 or np.std(x[m]) == 0 or np.std(y[m]) == 0:
            continue
        r = float(np.corrcoef(x[m], y[m])[0, 1])
        if r > best[1]:
            best = (float(L), r)
    return best if np.isfinite(best[1]) else (float("nan"), float("nan"))


@dataclass
class CaseResult:
    case: str
    duration_s: float
    eeg_unit: str
    eeg_missing_fraction: float
    n_segments: int
    n_bis_records: int
    n_pairs: int
    excl_no_openibis: int
    excl_sqi: int
    excl_bis_range: int
    bias: float
    sd_diff: float
    pearson_r: float
    pk_band: float
    lag_s: float
    r_at_lag: float
    mean_bis: float
    mean_openibis: float
    sha256: str


def compare_case(bc: vc.BisCase, label: str):
    """Returns (CaseResult, pairs dict) for one case."""
    eeg = bc.eeg.get(EEG_TRACK)
    if eeg is None:
        raise ValueError(f"{label}: no {EEG_TRACK}")
    t_o, d_o, v_o, bsr_o, nseg = openibis_on_segments(eeg, bc.fs)
    bis = bc.numeric.get("BIS/BIS")
    if bis is None:
        raise ValueError(f"{label}: no BIS/BIS")
    sqi = bc.numeric.get("BIS/SQI")
    tb, vb = bis.t, bis.v

    tv, dv = t_o[v_o], d_o[v_o]
    o_at = _sample_hold(tv, dv, tb, PAIR_TOLERANCE_S)
    sqi_at = _sample_hold(sqi.t, sqi.v, tb, 5.0) if sqi is not None else np.full(tb.size, np.nan)

    no_o = ~np.isfinite(o_at)
    bad_range = ~no_o & ~((vb >= 0) & (vb <= 100))
    bad_sqi = ~no_o & ~bad_range & ~(sqi_at >= SQI_MIN)
    keep = ~(no_o | bad_range | bad_sqi)

    x, y = o_at[keep], vb[keep]
    n = int(keep.sum())
    r = float(np.corrcoef(x, y)[0, 1]) if n > 2 and np.std(x) > 0 and np.std(y) > 0 else float("nan")
    pk = ag.prediction_probability(x, ag.bands(y))["pk"] if n > 1 else float("nan")
    ok_b = np.isfinite(vb) & (vb >= 0) & (vb <= 100)
    lag, r_lag = estimate_lag(tv, dv, tb[ok_b], vb[ok_b])
    res = CaseResult(
        case=label, duration_s=round(bc.duration_s, 1), eeg_unit=bc.eeg_unit.get(EEG_TRACK, ""),
        eeg_missing_fraction=float(np.mean(~np.isfinite(eeg))) if eeg.size else 1.0,
        n_segments=nseg, n_bis_records=int(tb.size), n_pairs=n,
        excl_no_openibis=int(no_o.sum()), excl_sqi=int(bad_sqi.sum()), excl_bis_range=int(bad_range.sum()),
        bias=float(np.mean(x - y)) if n else float("nan"),
        sd_diff=float(np.std(x - y, ddof=1)) if n > 1 else float("nan"),
        pearson_r=r, pk_band=pk, lag_s=lag, r_at_lag=r_lag,
        mean_bis=float(np.mean(y)) if n else float("nan"),
        mean_openibis=float(np.mean(x)) if n else float("nan"), sha256=bc.sha256)
    return res, dict(t=tb[keep], openibis=x, bis=y,
                     oi_series=dict(t=t_o, depth=d_o, valid=v_o, bsr=bsr_o))


def pooled_summary(results, pairs, n_boot=2000, seed=0):
    used = [(r, p) for r, p in zip(results, pairs) if r.n_pairs > 1]
    if not used:
        return dict(n_cases_used=0)
    x = np.concatenate([p["openibis"] for _, p in used])
    y = np.concatenate([p["bis"] for _, p in used])
    s = np.concatenate([np.full(p["openibis"].size, i) for i, (_, p) in enumerate(used)])
    ba = ag.ba_repeated(x - y, s)
    bias_ci = ag.cluster_bootstrap_ci(lambda a, b, lab: ag.ba_repeated(a - b, lab)["bias"],
                                      x, y, subject=s, n_boot=n_boot, seed=seed)
    lo_ci = ag.cluster_bootstrap_ci(lambda a, b, lab: ag.ba_repeated(a - b, lab)["loa_lower"],
                                    x, y, subject=s, n_boot=n_boot, seed=seed + 1)
    hi_ci = ag.cluster_bootstrap_ci(lambda a, b, lab: ag.ba_repeated(a - b, lab)["loa_upper"],
                                    x, y, subject=s, n_boot=n_boot, seed=seed + 2)
    cm = ag.confusion(ag.bands(x), ag.bands(y))
    per_r = np.array([r.pearson_r for r, _ in used])
    per_pk = np.array([r.pk_band for r, _ in used])
    lags = np.array([r.lag_s for r, _ in used])
    return dict(
        n_cases_used=len(used), n_pairs=int(x.size),
        bland_altman=ba, bias_ci95=bias_ci, loa_lower_ci95=lo_ci, loa_upper_ci95=hi_ci,
        pearson_r_pooled=float(np.corrcoef(x, y)[0, 1]),
        pearson_r_per_case_median=float(np.nanmedian(per_r)),
        pearson_r_per_case_range=[float(np.nanmin(per_r)), float(np.nanmax(per_r))],
        pk_per_case_median=float(np.nanmedian(per_pk)),
        pk_per_case_range=[float(np.nanmin(per_pk)), float(np.nanmax(per_pk))],
        pk_pooled=ag.prediction_probability(x, ag.bands(y))["pk"],
        band_labels=list(ag.BAND_LABELS), band_confusion_rows_openibis_cols_bis=cm.tolist(),
        band_exact_agreement=float(np.trace(cm) / cm.sum()),
        weighted_kappa_linear=ag.weighted_kappa(cm, "linear"),
        lag_s_per_case_median=float(np.nanmedian(lags)) if np.isfinite(lags).any() else float("nan"),
    )


def _provenance():
    root = Path(__file__).resolve().parent.parent
    try:
        commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                         text=True, stderr=subprocess.DEVNULL).strip()
        dirty = bool(subprocess.check_output(["git", "-C", str(root), "status", "--porcelain", "oam"],
                                             text=True, stderr=subprocess.DEVNULL).strip())
    except Exception:
        commit, dirty = "unknown", None
    vers = {"python": platform.python_version(), "numpy": np.__version__}
    for mod in ("scipy", "vitaldb", "matplotlib"):
        try:
            from importlib.metadata import version
            vers[mod] = version(mod)
        except Exception:
            vers[mod] = "not installed"
    return dict(commit=commit, oam_dirty=dirty, versions=vers,
                run_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def _plots(out: Path, results, pairs, summary):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    files = []
    used = [(r, p) for r, p in zip(results, pairs) if r.n_pairs > 1]
    if used:
        fig, ax = plt.subplots(figsize=(7, 5))
        for r, p in used:
            m = (p["openibis"] + p["bis"]) / 2
            ax.scatter(m[::10], (p["openibis"] - p["bis"])[::10], s=3, alpha=0.4, label=r.case)
        ba = summary["bland_altman"]
        for v, ls in ((ba["bias"], "-"), (ba["loa_lower"], "--"), (ba["loa_upper"], "--")):
            ax.axhline(v, color="k", ls=ls, lw=1)
        ax.set_xlabel("mean of OpenIBIS-R and recorded BIS")
        ax.set_ylabel("OpenIBIS-R minus recorded BIS")
        ax.set_title("EXPLORATORY - VitalDB, repeated-measures limits (every 10th pair shown)", fontsize=9)
        if len(used) <= 20:
            ax.legend(fontsize=6, markerscale=3, ncol=2)
        fig.tight_layout()
        fig.savefig(out / "bland_altman.png", dpi=130)
        plt.close(fig)
        files.append("bland_altman.png")
        k = min(4, len(used))
        fig, axs = plt.subplots(k, 1, figsize=(9, 2.2 * k), squeeze=False)
        for ax, (r, p) in zip(axs[:, 0], used[:k]):
            t = p["t"].astype(float)
            brk = np.flatnonzero(np.diff(t) > 5) + 1          # don't draw across excluded spans
            tt, b, o = (np.insert(a, brk, np.nan) for a in (t, p["bis"], p["openibis"]))
            ax.plot(tt / 60, b, lw=0.8, label="recorded BIS")
            ax.plot(tt / 60, o, lw=0.8, label="OpenIBIS-R")
            ax.set_ylim(0, 100)
            ax.set_ylabel(r.case, fontsize=8)
        axs[0, 0].legend(fontsize=7, loc="upper right")
        axs[-1, 0].set_xlabel("minutes from start of case file (excluded pairs not drawn)")
        fig.tight_layout()
        fig.savefig(out / "traces.png", dpi=130)
        plt.close(fig)
        files.append("traces.png")
    return files


def _fmt(v, nd=2):
    return "n/a" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.{nd}f}"


def write_report(out: Path, results, summary, meta, figs):
    ba = summary.get("bland_altman", {})
    L = [
        "# OpenIBIS-R vs recorded BIS on VitalDB: exploratory worked example",
        "",
        "> **Exploratory, not validation.** Developer-chosen parameters, no pre-registered protocol, "
        "no statistician review, no acceptance criteria. Do not tune OpenIBIS-R on these cases. "
        "Research use only; not a medical device.",
        "",
        f"- Run: {meta['run_at_utc']}, commit `{meta['commit']}`"
        + (" (with uncommitted changes in oam/)" if meta.get("oam_dirty") else ""),
        f"- Cases: {', '.join(r.case for r in results)}"
        + (f" (random sample, seed {meta['seed']}, from {meta['n_eligible']} eligible)" if meta.get("n_eligible") else ""),
        f"- Parameters: `{json.dumps(PARAMS)}`",
        f"- Versions: `{json.dumps(meta['versions'])}`",
        "",
        "## Pooled results",
        "",
    ]
    if summary.get("n_cases_used", 0):
        L += [
            f"- Cases with paired data: {summary['n_cases_used']}; pairs: {summary['n_pairs']} (one per recorded BIS value)",
            f"- Bias (OpenIBIS-R minus BIS): {_fmt(ba['bias'])} (95% CI {_fmt(summary['bias_ci95'][0])} to {_fmt(summary['bias_ci95'][1])}, cluster bootstrap over cases)",
            f"- 95% limits of agreement (repeated measures, case as unit): {_fmt(ba['loa_lower'])} to {_fmt(ba['loa_upper'])}; "
            f"SD within cases {_fmt(ba['sd_within'])}, between cases {_fmt(ba['sd_between'])}",
            f"- Pearson r: pooled {_fmt(summary['pearson_r_pooled'])}; per case median {_fmt(summary['pearson_r_per_case_median'])} "
            f"(range {_fmt(summary['pearson_r_per_case_range'][0])} to {_fmt(summary['pearson_r_per_case_range'][1])})",
            f"- Pk, OpenIBIS-R predicting recorded BIS band: per case median {_fmt(summary['pk_per_case_median'])} "
            f"(range {_fmt(summary['pk_per_case_range'][0])} to {_fmt(summary['pk_per_case_range'][1])}); pooled {_fmt(summary['pk_pooled'])}",
            f"- Band agreement ({', '.join(summary['band_labels'])}): exact {_fmt(100 * summary['band_exact_agreement'], 1)}%, "
            f"linear weighted kappa {_fmt(summary['weighted_kappa_linear'])}",
            f"- Lag of recorded BIS behind OpenIBIS-R (cross-correlation, per case median): {_fmt(summary['lag_s_per_case_median'], 0)} s",
            "",
            "Band confusion (rows OpenIBIS-R, columns recorded BIS):",
            "",
            "| | " + " | ".join(summary["band_labels"]) + " |",
            "|---|" + "---|" * len(summary["band_labels"]),
        ]
        for lab, row in zip(summary["band_labels"], summary["band_confusion_rows_openibis_cols_bis"]):
            L.append(f"| {lab} | " + " | ".join(map(str, row)) + " |")
    else:
        L.append("No case produced paired data.")
    L += ["", "## Per case", "",
          "| case | min | EEG missing | segments | pairs | excl: no OpenIBIS / SQI / BIS range | bias | SD | r | Pk | lag s |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r.case} | {r.duration_s / 60:.0f} | {100 * r.eeg_missing_fraction:.0f}% | {r.n_segments} | {r.n_pairs} | "
                 f"{r.excl_no_openibis} / {r.excl_sqi} / {r.excl_bis_range} | {_fmt(r.bias, 1)} | {_fmt(r.sd_diff, 1)} | "
                 f"{_fmt(r.pearson_r)} | {_fmt(r.pk_band)} | {_fmt(r.lag_s, 0)} |")
    if meta.get("failed"):
        L += ["", "Cases that could not be processed: " + "; ".join(meta["failed"])]
    L += ["", *[f"![{f}]({f})" for f in figs], "",
          "## Caveats", "",
          "- The recorded BIS comes from the monitor in VitalDB (model and BIS engine version not recorded here), "
          "with its own smoothing and artefact rejection that OpenIBIS-R does not have.",
          "- VitalDB is one centre and one population; results may not transfer (Lee et al. 2022).",
          "- SQI threshold, pairing tolerance, segment length and band edges are provisional OAM choices.",
          "- Pk here measures ranking of the recorded BIS band, not of clinical state.",
          "",
          f"_{vc.ATTRIBUTION}_", ""]
    (out / "report.md").write_text("\n".join(L))


def run(bis_cases, out: str | Path, meta_extra=None, n_boot=2000):
    """bis_cases: iterable of (label, loader) where loader() returns a BisCase."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    results, pairs, failed, sources = [], [], [], {}
    for label, load in bis_cases:
        try:
            bc = load()
            r, p = compare_case(bc, label)
        except Exception as e:
            failed.append(f"{label}: {e}")
            print(f"[skip] {label}: {e}", file=sys.stderr)
            continue
        print(f"[ok] {label}: {r.n_pairs} pairs, r={_fmt(r.pearson_r)}, bias={_fmt(r.bias, 1)}", file=sys.stderr)
        results.append(r)
        pairs.append(p)
        sources[label] = dict(source=bc.source, sha256=bc.sha256)
    summary = pooled_summary(results, pairs, n_boot=n_boot)
    meta = dict(_provenance(), params=PARAMS, failed=failed, sources=sources,
                attribution=vc.ATTRIBUTION, status="EXPLORATORY - not validation", **(meta_extra or {}))
    with open(out / "per_case.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(CaseResult.__dataclass_fields__))
        w.writeheader()
        for r in results:
            w.writerow(asdict(r))
    (out / "summary.json").write_text(json.dumps(dict(meta=meta, pooled=summary), indent=1, default=float))
    figs = _plots(out, results, pairs, summary) if results else []
    write_report(out, results, summary, meta, figs)
    return results, summary


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m oam.vitaldb_compare",
                                 description="EXPLORATORY OpenIBIS-R vs recorded BIS on VitalDB cases.")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--cases", nargs="+", type=int, help="explicit VitalDB case IDs")
    src.add_argument("--vital-files", nargs="+", help="local .vital files instead of downloads")
    ap.add_argument("--n", type=int, default=15, help="random sample size from eligible cases")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="results/vitaldb_explore")
    ap.add_argument("--cache", help="VitalDB cache directory")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--n-boot", type=int, default=2000)
    a = ap.parse_args(argv)

    meta = {}
    if a.vital_files:
        jobs = [(Path(p).stem, (lambda p=p: vc.load_bis_file(p))) for p in a.vital_files]
    else:
        cl = vc.VitalDBClient(a.cache, offline=a.offline)
        if a.cases:
            ids = a.cases
        else:
            eligible = cl.find_cases(vc.BIS_REQUIRED)
            rng = np.random.default_rng(a.seed)
            ids = sorted(int(i) for i in rng.choice(eligible, size=min(a.n, len(eligible)), replace=False))
            meta.update(seed=a.seed, n_eligible=len(eligible))
        meta["caseids"] = list(ids)
        jobs = [(f"case{c}", (lambda c=c: cl.load_bis(c))) for c in ids]
    run(jobs, a.out, meta, n_boot=a.n_boot)
    print(f"wrote {a.out}/report.md", file=sys.stderr)
    print(vc.ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()
