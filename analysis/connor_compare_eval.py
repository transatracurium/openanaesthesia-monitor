# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Score the Connor comparison as pre-registered in docs/validation/openibis_connor_comparison_prereg.md.

Inputs (git-ignored, results/connor/):
  oam_openibis.csv    OAM's frozen OpenIBIS-R (SHA-256 1b522005... in the pre-registration)
  r2a/manifest.csv    segment start times on the case clock
  r2a/caseNNN_bis.csv recorded BIS and SQI
  ibisVariants.mat    Connor's outputs (29 Dec 2026): per segment, struct with t (s from segment
                      start, 0.5 s steps), ibis, ezibis, openibis. No mode-selection state.

Implementation details fixed here, before running (the plan is silent on them):
  * Connor's series carry no validity flag. Every algorithm is paired only at recorded-BIS times
    where OAM's OpenIBIS-R is valid (as vitaldb_compare.compare_case pairs OpenIBIS-R), so all
    algorithms use the same time points. Connor's times are segment start + t.
  * Pairing: sample-and-hold within PAIR_TOLERANCE_S (1 s); SQI >= 50 (held within 5 s); BIS 0-100.
  * Q0: OAM OpenIBIS-R vs Connor's openibis at OAM's valid 0.5 s output times, |diff| <= 1.
  * Q2 limits of agreement: per-case mean differences, bias = mean of case means, LoA =
    bias +/- 1.96 x SD of case means (case as unit).
  * Q3 cannot be run: no mode-selection state supplied (Connor: no ibis variant implements it).

    python analysis/connor_compare_eval.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oam.vitaldb_compare import _sample_hold, PAIR_TOLERANCE_S, SQI_MIN  # noqa: E402

C = ROOT / "results" / "connor"
FROZEN = "1b522005518fbca4ad3dbf482fd440b323a7328a9ae44538dd2d3172b13ee183"
TIVA = [13, 2103, 2551, 2591, 2621, 3089]
VOL = [739, 851, 1907, 3465, 4425, 5157]
ALGS = ("oam", "openibis", "ezibis", "ibis")


def main():
    sha = hashlib.sha256((C / "oam_openibis.csv").read_bytes()).hexdigest()
    print("OAM OpenIBIS-R SHA-256", sha, "matches frozen:", sha == FROZEN)
    oam = pd.read_csv(C / "oam_openibis.csv")
    man = pd.read_csv(C / "r2a" / "manifest.csv")
    mat = sio.loadmat(C / "ibisVariants.mat", squeeze_me=True, struct_as_record=False)

    q0 = []
    per_case = {}
    for cid in TIVA + VOL:
        o = oam[oam.case == cid].sort_values("t_s")
        ov = o[o.valid == 1]
        segs = man[man.case == cid]
        # Connor's series on the case clock
        ser = {a: ([], []) for a in ("openibis", "ezibis", "ibis")}
        for _, s in segs.iterrows():
            key = Path(s.file).stem
            st = mat[key]
            for a in ser:
                ser[a][0].append(np.asarray(st.t, float) + float(s.start_s))
                ser[a][1].append(np.asarray(getattr(st, a), float))
        ser = {a: (np.concatenate(t), np.concatenate(v)) for a, (t, v) in ser.items()}
        for a in ser:
            i = np.argsort(ser[a][0]); ser[a] = (ser[a][0][i], ser[a][1][i])
        # Q0 at OAM valid output times
        c_at = _sample_hold(*ser["openibis"], ov.t_s.values, 0.5)
        ok = np.isfinite(c_at)
        d = ov.openibis.values[ok] - c_at[ok]
        q0.append((cid, int(ok.sum()), float(np.mean(np.abs(d) <= 1.0)), float(np.median(d))))
        # Pair with recorded BIS
        b = pd.read_csv(C / "r2a" / f"case{cid}_bis.csv")
        bis = b[b.track == "BIS"].sort_values("t_s")
        sqi = b[b.track == "SQI"].sort_values("t_s")
        tb, vb = bis.t_s.values, bis.value.values
        o_at = _sample_hold(ov.t_s.values, ov.openibis.values, tb, PAIR_TOLERANCE_S)
        sqi_at = _sample_hold(sqi.t_s.values, sqi.value.values, tb, 5.0)
        keep = np.isfinite(o_at) & (vb >= 0) & (vb <= 100) & (sqi_at >= SQI_MIN)
        row = {"agent": "TIVA" if cid in TIVA else "volatile", "n": int(keep.sum()),
               "mean_bis": float(np.mean(vb[keep]))}
        vals = {"oam": o_at}
        for a in ser:
            vals[a] = _sample_hold(*ser[a], tb, PAIR_TOLERANCE_S)
        for a in ALGS:
            k = keep & np.isfinite(vals[a])
            row[f"{a}_minus_bis"] = float(np.mean(vals[a][k] - vb[k]))
            row[f"{a}_n"] = int(k.sum())
        per_case[cid] = row

    print("\nQ0 (OAM OpenIBIS-R vs Connor openibis; criterion >= 95% within +/-1):")
    q0d = pd.DataFrame(q0, columns=["case", "n", "frac_within_1", "median_diff"])
    print(q0d.to_string(index=False))
    pooled = sum(r[1] * r[2] for r in q0) / sum(r[1] for r in q0)
    print(f"pooled fraction within +/-1: {pooled:.4f} -> {'PASS' if pooled >= 0.95 else 'FAIL'}")

    pc = pd.DataFrame(per_case).T
    print("\nPer case mean (X - recorded BIS):")
    print(pc[["agent", "n", "mean_bis"] + [f"{a}_minus_bis" for a in ALGS]].to_string())

    rng = np.random.default_rng(0)
    res = {}
    print("\nQ1 agent offset = median(TIVA) - median(volatile), 95% bootstrap CI (5,000, seed 0):")
    for a in ALGS:
        t = pc.loc[TIVA, f"{a}_minus_bis"].astype(float).values
        v = pc.loc[VOL, f"{a}_minus_bis"].astype(float).values
        est = np.median(t) - np.median(v)
        bs = [np.median(rng.choice(t, t.size)) - np.median(rng.choice(v, v.size)) for _ in range(5000)]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        res[a] = dict(offset=float(est), ci=[float(lo), float(hi)],
                      median_tiva=float(np.median(t)), median_vol=float(np.median(v)))
        print(f"  {a:9s} {est:6.2f}  CI {lo:6.2f} to {hi:6.2f}   (TIVA median {np.median(t):6.2f}, volatile {np.median(v):6.2f})")

    oo = res["oam"]["offset"]
    ib = res["ibis"]["offset"]
    if oo < 3:
        verdict = "uninformative (OpenIBIS-R offset < 3 on these cases)"
    elif ib < 2.5 and (oo - ib) >= 4:
        verdict = "offset SPECIFIC to openibis"
    elif ib >= 5:
        verdict = "offset SHARED (ibis offset >= 5)"
    else:
        verdict = "inconclusive"
    print("\nQ1 verdict:", verdict)

    print("\nQ2 bias and 95% LoA (case as unit):")
    for agent, cs in (("TIVA", TIVA), ("volatile", VOL)):
        for a in ALGS:
            m = pc.loc[cs, f"{a}_minus_bis"].astype(float).values
            bias, sd = m.mean(), m.std(ddof=1)
            res.setdefault("q2", {})[f"{agent}_{a}"] = dict(bias=float(bias), loa=[float(bias - 1.96 * sd), float(bias + 1.96 * sd)])
            print(f"  {agent:8s} {a:9s} bias {bias:6.2f}  LoA {bias-1.96*sd:6.2f} to {bias+1.96*sd:6.2f}")
    print("\nQ3: not run (no mode-selection state; no ibis variant implements the 210 s switch).")

    out = dict(frozen_sha_ok=sha == FROZEN, q0=q0d.to_dict("records"), q0_pooled=pooled,
               per_case={int(k): v for k, v in per_case.items()}, q1=res, q1_verdict=verdict)
    (C / "comparison_results.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
