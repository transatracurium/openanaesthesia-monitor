# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Score the Narcotrend-equivalent test, ONCE, as pre-registered in
docs/validation/kugler_narcotrend_equivalent_prereg.md (plan 5e506ce, draw bfa7d1b).

Candidate (frozen): revision 3 (oam/kugler.py at 7dd67e7, loaded from git) with variant_stage()
and the >= 50 % EMG alert of analysis/kugler_rev3_alert_explore.py (b512bde, unchanged).
Comparators: recorded BIS/BIS and OAM's OpenIBIS-R (oam/vitaldb_compare.openibis_on_segments).
Periods from analysis/ne_draw.periods() (drug and pump records); volatile awake from
analysis/kugler_awake_eval.induction_time() (BIS-defined; circular for BIS and OpenIBIS-R).

Implementation details fixed here, before scoring (the plan is silent on them):
  * usable result: SQI >= 50, recorded BIS present, revision 3 result valid (as run_case()).
  * "last 120 s": usable results with t >= (last usable t in the period) - 120 s.
  * a case value is the median over non-missing ranks; no non-missing rank -> missing value.
  * E1: a constant stage over an evaluable window gives rho = 0 (no tracking).
  * BIS and OpenIBIS-R enter Pk and rho with sign reversed (higher = deeper).

    python analysis/ne_eval.py            # computes per-case files, then the summary
Writes results/narcotrend_eq/ (git-ignored): one CSV per case, summary.json, summary.md.
VitalDB data (CC BY 4.0).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
from oam import vitaldb_compare as cmp                       # noqa: E402
from oam.vitaldb_client import VitalDBClient                 # noqa: E402
from kugler_rev3_alert_explore import load_rev3, variant_stage  # noqa: E402
from kugler_awake_eval import induction_time                 # noqa: E402
from vitaldb_offset_explore import DRUG_TOL_S                # noqa: E402
from ne_draw import periods, DRUGS                           # noqa: E402

OUT = ROOT / "results" / "narcotrend_eq"
STAGE_ORDER = ("A0", "A1", "A2", "B0", "B1", "B2", "C0", "C1", "C2", "D0", "D1", "D2", "E", "F")
RANK = {s: i for i, s in enumerate(STAGE_ORDER)}
ALERT_FRAC = 0.5
DANGEROUS = ("D1", "D2", "E")
N_BOOT, SEED = 2000, 0


# ---------------------------------------------------------------- per case
def stage_rows(kg, bc):
    """Candidate results every 2 s, computed as run_case() in kugler_rev3_alert_explore."""
    x = bc.eeg["BIS/EEG1_WAV"]
    sr = bc.numeric.get("BIS/SR")
    rows = []
    for a, bb in cmp.contiguous_runs(x, int(60 * kg.FS)):
        st = kg.KuglerStager()
        chunk = 16 * kg.FS
        for i in range(a, bb, chunk):
            t_now = (i + chunk) / kg.FS
            bsr = 0.0
            if sr is not None:
                v = cmp._sample_hold(sr.t, sr.v, np.array([t_now]), 5)[0]
                bsr = v if np.isfinite(v) else 0.0
            st.set_bsr(bsr)
            for r in st.push(x[i:min(i + chunk, bb)]):
                if int(r.t_data_end_s * 2) % 4 == 0 and r.t_data_end_s >= st.th["window_s"]:
                    labs = list(st._labels)
                    n = len(labs)
                    rows.append((a / kg.FS + r.t_data_end_s, variant_stage(st, bsr),
                                 labs.count("beta") / n, r.valid))
    return pd.DataFrame(rows, columns=["t", "stage", "emg_frac", "valid"])


def run_case(kg, cl, cid, agent):
    bc = cl.load_bis(cid, numeric_tracks=("BIS/BIS", "BIS/SQI", "BIS/SR") + DRUGS)
    d = stage_rows(kg, bc)
    if d.empty:
        return None
    t = d.t.values
    for name, col in (("BIS/BIS", "bis"), ("BIS/SQI", "sqi")):
        q = bc.numeric.get(name)
        d[col] = cmp._sample_hold(q.t, q.v, t, 5) if q is not None else np.nan
    t_o, d_o, v_o, _, _ = cmp.openibis_on_segments(bc.eeg["BIS/EEG1_WAV"], bc.fs)
    d["oibis"] = cmp._sample_hold(t_o[v_o], d_o[v_o], t, cmp.PAIR_TOLERANCE_S)
    ce = bc.numeric.get("Orchestra/PPF20_CE")
    d["ce"] = cmp._sample_hold(ce.t, ce.v, t, DRUG_TOL_S) if ce is not None else np.nan
    d["usable"] = (d.sqi >= 50) & d.bis.notna() & d.valid.astype(bool)
    d["alert"] = d.emg_frac >= ALERT_FRAC
    d["rank_stage"] = d.stage.map(RANK).astype(float)
    d["rank_comb"] = np.where(d.alert, -1.0, d.rank_stage)
    info = cl.case_info(cid) or {}
    try:
        aneend = float(info.get("aneend"))
    except (TypeError, ValueError):
        aneend = None
    masks, why = periods(t, {n: bc.numeric.get(n) for n in DRUGS}, aneend, agent)
    if masks is None:
        raise RuntimeError(f"case {cid}: periods failed after draw: {why}")
    if agent == "volatile":
        b = bc.numeric.get("BIS/BIS")
        t_ind = induction_time(b.t, b.v)
        masks["awake"] = (t < t_ind) & (d.bis.values >= 80) if t_ind is not None else np.zeros(t.size, bool)
    for k in ("awake", "induction", "maintenance", "emergence"):
        d[k] = masks.get(k, np.zeros(t.size, bool))
    if agent == "TIVA":
        rate = bc.numeric["Orchestra/PPF20_RATE"]
        d["t_p"] = rate.t[np.flatnonzero(np.nan_to_num(rate.v) > 0)[0]]
    d["case"], d["agent"] = cid, agent
    return d


# ---------------------------------------------------------------- endpoints
def pk(light, deep):
    """Smith et al. 1996 Pk for two groups, indicator ties count half (higher = deeper)."""
    a, b = np.asarray(light, float), np.asarray(deep, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if not a.size or not b.size:
        return float("nan")
    diff = b[None, :] - a[:, None]
    return float(((diff > 0).sum() + 0.5 * (diff == 0).sum()) / diff.size)


def case_values(d, measure):
    """Per-case value per state for one measure (column; BIS-type columns sign-reversed)."""
    col = {"comb": "rank_comb", "stage": "rank_stage", "bis": "bis", "oibis": "oibis"}[measure]
    sign = -1.0 if measure in ("bis", "oibis") else 1.0
    out = {}
    for state, last120 in (("awake", True), ("maintenance", False), ("emergence", True)):
        u = d[d[state] & d.usable]
        if u.empty:
            out[state] = np.nan
            continue
        if last120:
            u = u[u.t >= u.t.max() - 120]
        v = u[col].dropna()
        out[state] = float(sign * np.median(v)) if len(v) else np.nan
    return out


def pk_endpoint(vals, cases, light, deep, rng):
    """vals[measure][case][state]; returns point, CI, n, and paired comparison with BIS."""
    res = {}
    for m in vals:
        cs = [c for c in cases if np.isfinite(vals[m][c][light]) and np.isfinite(vals[m][c][deep])]
        p = pk([vals[m][c][light] for c in cs], [vals[m][c][deep] for c in cs])
        boots = []
        for _ in range(N_BOOT):
            s = rng.choice(cs, len(cs), replace=True) if cs else []
            boots.append(pk([vals[m][c][light] for c in s], [vals[m][c][deep] for c in s]))
        res[m] = dict(pk=p, ci=[float(np.nanpercentile(boots, 2.5)), float(np.nanpercentile(boots, 97.5))]
                      if cs else None, n=len(cs))
    for m in ("comb", "stage"):
        cs = [c for c in cases if all(np.isfinite(vals[k][c][s]) for k in (m, "bis") for s in (light, deep))]
        f = lambda s: (pk([vals[m][c][light] for c in s], [vals[m][c][deep] for c in s])     # noqa: E731
                       - pk([vals["bis"][c][light] for c in s], [vals["bis"][c][deep] for c in s]))
        boots = [f(rng.choice(cs, len(cs), replace=True)) for _ in range(N_BOOT)] if cs else []
        res[f"{m}_vs_bis_same_cases"] = dict(
            n=len(cs), pk=pk([vals[m][c][light] for c in cs], [vals[m][c][deep] for c in cs]),
            pk_bis=pk([vals["bis"][c][light] for c in cs], [vals["bis"][c][deep] for c in cs]),
            diff=f(cs) if cs else float("nan"),
            diff_ci=[float(np.nanpercentile(boots, 2.5)), float(np.nanpercentile(boots, 97.5))] if cs else None)
    return res


def within_case(vals, cases, light, deep):
    out = {}
    for m in vals:
        s = [(vals[m][c][deep] > vals[m][c][light]) + 0.5 * (vals[m][c][deep] == vals[m][c][light])
             for c in cases if np.isfinite(vals[m][c][light]) and np.isfinite(vals[m][c][deep])]
        out[m] = dict(prop=float(np.mean(s)) if s else float("nan"), n=len(s))
    return out


def e1(ds, window_s):
    per = {}
    for c, d in ds.items():
        w = d[d.usable & (d.t >= d.t_p.iloc[0]) & (d.t <= d.t_p.iloc[0] + window_s)]
        r = {"n_results": int(len(w)),
             "frac_withheld_or_missing_stage": float(w.rank_stage.isna().mean()) if len(w) else np.nan,
             "frac_alert": float(w.alert.mean()) if len(w) else np.nan}
        ws = w[w.rank_stage.notna() & w.ce.notna()]
        r["evaluable"] = bool(len(ws) >= 30 and (ws.ce.max() - ws.ce.min()) >= 1.0)
        for name, col, sign in (("stage", "rank_stage", 1), ("comb", "rank_comb", 1),
                                ("bis", "bis", -1), ("oibis", "oibis", -1)):
            ww = w[w[col].notna() & w.ce.notna()]
            if len(ww) < 3:
                r[f"rho_{name}"] = np.nan
                continue
            x = sign * ww[col].values
            r[f"rho_{name}"] = 0.0 if np.ptp(x) == 0 or np.ptp(ww.ce.values) == 0 else float(spearmanr(x, ww.ce).statistic)
        per[c] = r
    ev = [c for c in per if per[c]["evaluable"]]
    rho = np.array([per[c]["rho_stage"] for c in ev])
    summ = dict(n_cases=len(per), n_evaluable=len(ev),
                median_rho_stage=float(np.median(rho)) if len(ev) else np.nan,
                prop_rho_ge_060=float(np.mean(rho >= 0.60)) if len(ev) else np.nan)
    for name in ("comb", "bis", "oibis"):
        x = np.array([per[c][f"rho_{name}"] for c in ev], float)
        summ[f"median_rho_{name}_evaluable_cases"] = float(np.nanmedian(x)) if np.isfinite(x).any() else np.nan
    summ["met"] = (None if len(ev) < 15 else bool(summ["median_rho_stage"] >= 0.80 and summ["prop_rho_ge_060"] >= 0.75))
    return summ, per


def safety(ds, exclude_bis_lt80=False):
    per, num, den = {}, 0, 0
    for c, d in ds.items():
        a = d[d.awake & d.usable]
        if exclude_bis_lt80:
            a = a[a.bis >= 80]
        if a.empty:
            continue
        bad = a.stage.isin(DANGEROUS) & ~a.alert
        per[c] = float(bad.mean())
        num += int(bad.sum())
        den += len(a)
    if not per:
        return dict(pooled=float("nan"), ci=None, n_cases=0, cases_gt25=0, prop_cases_gt25=float("nan"),
                    met=None, per_case={})
    pooled = num / den if den else float("nan")
    n_gt25 = sum(v > 0.25 for v in per.values())
    rng = np.random.default_rng(SEED)
    cs = list(per)
    boots = []
    for _ in range(N_BOOT):
        s = rng.choice(cs, len(cs), replace=True)
        nn = dd = 0
        for c in s:
            a = ds[c][ds[c].awake & ds[c].usable]
            if exclude_bis_lt80:
                a = a[a.bis >= 80]
            nn += int((a.stage.isin(DANGEROUS) & ~a.alert).sum())
            dd += len(a)
        boots.append(nn / dd if dd else np.nan)
    return dict(pooled=pooled, ci=[float(np.nanpercentile(boots, 2.5)), float(np.nanpercentile(boots, 97.5))],
                n_cases=len(per), cases_gt25=int(n_gt25), prop_cases_gt25=n_gt25 / len(per) if per else np.nan,
                met=bool(pooled <= 0.05 and (n_gt25 / len(per)) <= 0.10) if per else None,
                per_case=per)


def coverage(ds):
    out = {}
    for state in ("awake", "induction", "maintenance", "emergence"):
        frames = [d[d[state] & d.usable] for d in ds.values()]
        a = pd.concat(frames) if frames else pd.DataFrame()
        if a.empty:
            continue
        out[state] = dict(n=int(len(a)), alert=float(a.alert.mean()),
                          withheld_no_alert=float(((a.stage == "WITHHELD") & ~a.alert).mean()),
                          unknown_no_alert=float(((a.stage == "?") & ~a.alert).mean()),
                          stage_shown_no_alert=float((a.stage.isin(STAGE_ORDER) & ~a.alert).mean()),
                          stage_counts=a.stage.value_counts().to_dict())
    return out


def summarise(ds, agent):
    rng = np.random.default_rng(SEED)
    cases = sorted(ds)
    vals = {m: {c: case_values(ds[c], m) for c in cases} for m in ("comb", "stage", "bis", "oibis")}
    r = dict(agent=agent, n_cases=len(cases))
    r["E2a_awake_vs_maintenance"] = pk_endpoint(vals, cases, "awake", "maintenance", rng)
    r["E2b_maintenance_vs_emergence"] = pk_endpoint(vals, cases, "emergence", "maintenance", rng)
    for k, thr in (("E2a_awake_vs_maintenance", 0.90), ("E2b_maintenance_vs_emergence", 0.85)):
        e = r[k]
        same = e["comb_vs_bis_same_cases"]
        e["met"] = (bool(e["comb"]["pk"] >= thr and same["diff"] >= -0.05)
                    if np.isfinite(e["comb"]["pk"]) and np.isfinite(same["diff"]) else None)
        e["stage_only_would_meet"] = (bool(e["stage"]["pk"] >= thr and e["stage_vs_bis_same_cases"]["diff"] >= -0.05)
                                      if np.isfinite(e["stage"]["pk"]) and np.isfinite(e["stage_vs_bis_same_cases"]["diff"]) else None)
    r["within_case_awake_vs_maintenance"] = within_case(vals, cases, "awake", "maintenance")
    r["within_case_emergence_vs_maintenance"] = within_case(vals, cases, "emergence", "maintenance")
    r["S_safety"] = safety(ds)
    r["S_sensitivity_excluding_bis_lt80"] = {k: v for k, v in safety(ds, True).items() if k != "per_case"}
    r["coverage"] = coverage(ds)
    em = [ds[c][ds[c].emergence & ds[c].usable] for c in cases]
    em = [e[e.t >= e.t.max() - 120] for e in em if not e.empty]
    r["emergence_last120_stage_counts"] = pd.concat(em).stage.value_counts().to_dict() if em else {}
    r["emergence_last120_alert_frac"] = float(pd.concat(em).alert.mean()) if em else None
    if agent == "TIVA":
        r["E1_drug_tracking_420s"], per = e1(ds, 420)
        r["E1_per_case"] = per
        r["E1_sensitivity_900s"], _ = e1(ds, 900)
        r["milestone"] = _milestone(r)
    r["case_values"] = {m: {str(c): vals[m][c] for c in cases} for m in vals}
    return r


def _milestone(r):
    parts = dict(E1=r["E1_drug_tracking_420s"]["met"], E2a=r["E2a_awake_vs_maintenance"]["met"],
                 E2b=r["E2b_maintenance_vs_emergence"]["met"], S=r["S_safety"]["met"])
    if any(v is None for v in parts.values()):
        verdict = "not established"
    else:
        verdict = "met" if all(parts.values()) else "not met"
    return dict(parts=parts, verdict=verdict, failed=[k for k, v in parts.items() if v is False],
                uninformative=[k for k, v in parts.items() if v is None])


# ---------------------------------------------------------------- main
def main():
    draw = json.loads((OUT / "draw.json").read_text())
    kg = load_rev3()
    cl = VitalDBClient()
    (OUT / "cases").mkdir(parents=True, exist_ok=True)
    ds = {"TIVA": {}, "volatile": {}}
    for agent, cids in draw["accepted"].items():
        for cid in cids:
            f = OUT / "cases" / f"{cid}.csv"
            if f.exists():
                d = pd.read_csv(f)
                for k in ("usable", "alert", "awake", "induction", "maintenance", "emergence", "valid"):
                    d[k] = d[k].astype(bool)
            else:
                d = run_case(kg, cl, cid, agent)
                if d is None:
                    print(cid, "no stage output", flush=True)
                    continue
                d.to_csv(f, index=False)
            ds[agent][cid] = d
            print(cid, agent, len(d), flush=True)
    summ = {a: summarise(ds[a], a) for a in ds}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=float))
    m = summ["TIVA"]["milestone"]
    print(f"\nMILESTONE (TIVA): {m['verdict']}  parts={m['parts']}")
    for a in ds:
        s = summ[a]
        print(f"\n== {a} ({s['n_cases']} cases)")
        if a == "TIVA":
            print("E1:", {k: v for k, v in s["E1_drug_tracking_420s"].items()})
            print("E1 900 s:", s["E1_sensitivity_900s"])
        for k in ("E2a_awake_vs_maintenance", "E2b_maintenance_vs_emergence"):
            e = s[k]
            print(k, "met:", e.get("met"), "| stage-only would meet:", e.get("stage_only_would_meet"))
            for mm in ("comb", "stage", "bis", "oibis"):
                print(f"   {mm:6s} Pk {e[mm]['pk']:.3f} CI {e[mm]['ci']} n {e[mm]['n']}")
            for mm in ("comb", "stage"):
                q = e[f"{mm}_vs_bis_same_cases"]
                print(f"   {mm} vs BIS same cases n {q['n']}: {q['pk']:.3f} vs {q['pk_bis']:.3f}, diff {q['diff']:.3f} CI {q['diff_ci']}")
        print("S:", {k: v for k, v in s["S_safety"].items() if k != "per_case"})
        print("S sens:", s["S_sensitivity_excluding_bis_lt80"])
        print("within-case:", s["within_case_awake_vs_maintenance"], s["within_case_emergence_vs_maintenance"])
        for st, c in s["coverage"].items():
            print(f"coverage {st}:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()})
        print("emergence last 120 s stages:", s["emergence_last120_stage_counts"], "alert", s["emergence_last120_alert_frac"])


if __name__ == "__main__":
    main()
