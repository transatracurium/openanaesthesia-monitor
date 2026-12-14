# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Development-only check of the ocular flag on VitalDB BIS-sensor EEG.

Plan: plans/depth-stage-vitaldb-dev-plan.md (committed before this was run). Cases: only those
in analysis/vitaldb_dev_cases.json, which the project had already used. In sample throughout.

    python analysis/vitaldb_dev.py cache              # read case files into ~/.cache/oam/vitaldb_dev
    python analysis/vitaldb_dev.py run NAME           # score one named configuration
    python analysis/vitaldb_dev.py bound              # upper bound on D0-E with no guards and no flag
    python analysis/vitaldb_dev.py describe           # amplitudes and two-channel wave relationship

VitalDB: Lee HC et al., Sci Data 2022;9:279 (CC BY 4.0). Outputs go to results/vitaldb_dev/ and
are not committed.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oam import slowwave as sw                       # noqa: E402
from oam.beta import cortical_beta                   # noqa: E402
from oam.vitaldb_client import VitalDBClient         # noqa: E402

FS = 128
SEED = 20261214
CASES = json.loads((ROOT / "analysis" / "vitaldb_dev_cases.json").read_text())
ALL = sorted(CASES["brief_46"] + CASES["rng2028_60"])
CACHE = Path.home() / ".cache" / "oam" / "vitaldb_dev"
OUT = ROOT / "results" / "vitaldb_dev"
RATES = ("Orchestra/PPF20_RATE", "Orchestra/RFTN20_RATE", "Orchestra/RFTN50_RATE")
NUM = RATES + ("Orchestra/PPF20_CE", "Primus/EXP_SEVO", "Primus/EXP_DES", "BIS/BIS", "BIS/SR")
# plan: state definitions
AWAKE_MARGIN_S, MAINT_DELAY_S, HOLD_S = 60, 600, 30
CE_FLOOR, MAC_FLOOR, MAC_LOW, SR_MAX = 2.0, 0.7, 0.2, 5.0
MAC40 = {"sevo": 1.80, "des": 6.6}
FLAT_UV = 1.0            # post hoc: a 20 s window with standard deviation below this is "flat"


def cache_case(cid):
    import vitaldb
    f = CACHE / f"{cid}.npz"
    if f.exists():
        return cid
    cl = VitalDBClient(offline=True)
    vf = vitaldb.VitalFile(str(cl.case_path(cid)), ["BIS/EEG1_WAV", "BIS/EEG2_WAV", *NUM])
    have = set(vf.get_track_names())
    eeg = vf.to_numpy(["BIS/EEG1_WAV", "BIS/EEG2_WAV"], 1 / FS).astype(np.float32)
    num = vf.to_numpy(list(NUM), 1).astype(np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, eeg=eeg, num=num, have=np.array([n in have for n in NUM]))
    return cid


def _hold(v, limit):
    """Carry the last reading forward for up to `limit` seconds (1 Hz series)."""
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    idx = np.where(ok, np.arange(len(v)), -1)
    last = np.maximum.accumulate(idx)
    out = np.where(last >= 0, v[np.maximum(last, 0)], np.nan)
    out[(np.arange(len(v)) - last > limit) | (last < 0)] = np.nan
    return out


def clinical():
    c = pd.DataFrame(VitalDBClient(offline=True).cases())
    c["caseid"] = c.caseid.astype(int)
    c = c.set_index("caseid").loc[ALL]
    for k in ("age", "opend", "opstart", "intraop_mdz", "intraop_ppf"):
        c[k] = pd.to_numeric(c[k], errors="coerce")
    return c


def load(cid, info):
    """EEG and the plan's state definitions for one case."""
    z = np.load(CACHE / f"{cid}.npz")
    eeg, num, have = z["eeg"].astype(float), z["num"].astype(float), z["have"]
    col = {n: num[:, i] for i, n in enumerate(NUM)}
    n_s = len(num)
    d = dict(cid=cid, eeg=eeg, pump=bool(have[:3].any()), age=float(info.age), n_s=n_s)
    fin = np.isfinite(eeg[:, 0])
    d["eeg_start"] = float(np.argmax(fin)) / FS if fin.any() else np.nan
    if not d["pump"]:
        return d
    on = np.zeros(n_s, bool)
    for r in RATES:
        on |= np.nan_to_num(col[r]) > 0
    d["t_inf"] = float(np.argmax(on)) if on.any() else np.nan
    vol = (np.nan_to_num(col["Primus/EXP_SEVO"]) > 0) | (np.nan_to_num(col["Primus/EXP_DES"]) > 0)
    d["t_vol"] = float(np.argmax(vol)) if vol.any() else np.inf
    k = 10 ** (-0.00269 * (d["age"] - 40))
    sevo, des = (np.nan_to_num(_hold(col[n], HOLD_S)) for n in ("Primus/EXP_SEVO", "Primus/EXP_DES"))
    d["mac"] = sevo / (MAC40["sevo"] * k) + des / (MAC40["des"] * k)
    d["ce"] = np.nan_to_num(_hold(col["Orchestra/PPF20_CE"], HOLD_S))
    d["sr"] = np.nan_to_num(_hold(col["BIS/SR"], HOLD_S))
    d["bis"] = _hold(col["BIS/BIS"], HOLD_S)
    d["opend"] = float(info.opend)
    return d


def tick_states(d, n_tick):
    """Per 5 s tick (window [5k - 20, 5k) s): awake / maintenance membership and labels."""
    t = np.arange(n_tick + 1) * 5.0
    s = np.minimum(t.astype(int), d["n_s"] - 1)
    out = pd.DataFrame(dict(t=t))
    end_lit = d["t_inf"] - AWAKE_MARGIN_S
    end = min(end_lit, d["t_vol"] - AWAKE_MARGIN_S)
    first = d["eeg_start"] + 20.0
    out["awake"] = (t >= first) & (t <= end)
    out["awake_literal"] = (t >= first) & (t <= end_lit)
    floor_p, floor_v = d["ce"][s] >= CE_FLOOR, d["mac"][s] >= MAC_FLOOR
    in_maint = (t >= d["t_inf"] + MAINT_DELAY_S) & (t <= d["opend"]) & (floor_p | floor_v)
    out["maint_sr"] = in_maint & (d["sr"][s] >= SR_MAX)
    out["maint"] = in_maint & ~out["maint_sr"]
    out["route_v"] = floor_v
    out["route_p_clean"] = floor_p & ~floor_v & (d["mac"][s] < MAC_LOW)
    out["bis"] = d["bis"][s]
    return out


# ---------------------------------------------------------------------------------------------
# configurations
CONFIGS = {
    # the G1b freeze, unchanged, on channel 1: the plan's baseline
    "g1b_ch1": dict(channel="1", flag="g1b"),
    "g1b_ch2": dict(channel="2", flag="g1b"),
}


def channel(eeg, which):
    x = dict([("1", eeg[:, 0]), ("2", eeg[:, 1])]).get(which)
    if x is None and which == "diff":
        x = eeg[:, 0] - eeg[:, 1]
    return x


def analyse_clean(x, p):
    """sw.analyse on a signal with gaps: gaps become zeros and are removed as data."""
    gap = ~np.isfinite(x)
    an = sw.analyse(np.where(gap, 0.0, x), FS, p)
    if gap.any():
        gap = sw._dilate(gap, int(p.fault_pad_s * FS))
        an.bad |= gap
        for m in (an.any_, an.high, an.e):
            m &= ~gap
        for w in an.waves:
            if gap[w.start:w.end].any():
                w.label, w.cortical = "FAULT", False
    return an


def score_case(args):
    cid, info, cfg, with_beta = args
    d = load(cid, info)
    if not d["pump"] or not np.isfinite(d.get("t_inf", np.nan)):
        return cid, None, "no pump records" if not d["pump"] else "pump never ran"
    p = sw.SlowWaveParams(**cfg.get("detector", {}))
    fp = sw.OcularFlagParams(**cfg.get("light", {}))
    eeg = d["eeg"]
    x = channel(eeg, cfg["channel"])
    an = analyse_clean(x, p)
    xz = np.where(np.isfinite(x), x, 0.0)
    flagger = make_flagger(cfg, an, eeg, p)
    good = ~an.bad
    cs = {k: np.concatenate(([0], np.cumsum(v))) for k, v in
          dict(good=good, any=an.any_, high=an.high, e=an.e, theta=sw.theta_mask(xz, FS, fp) & good).items()}
    hop, win = 5 * FS, 20 * FS
    n_tick = len(x) // hop
    st = tick_states(d, n_tick)
    raw = np.full(n_tick + 1, sw.INVALID, object)
    slow_st = np.full(n_tick + 1, sw.INVALID, object)
    flag_at = np.zeros(n_tick + 1, bool)
    theta_r, delta_r, beta_r = (np.zeros(n_tick + 1, bool) for _ in range(3))
    for k in range(4, n_tick + 1):
        b = k * hop
        a = b - win
        usable = cs["good"][b] - cs["good"][a]
        if usable < p.usable_min * win:
            continue
        f = dict(c_any=(cs["any"][b] - cs["any"][a]) / usable, c_high=(cs["high"][b] - cs["high"][a]) / usable,
                 c_E=(cs["e"][b] - cs["e"][a]) / usable)
        slow = sw.raw_slow_stage(f)
        flag = bool(flagger(a, b))
        theta_cov = (cs["theta"][b] - cs["theta"][a]) / usable
        slow_st[k], flag_at[k] = slow, flag
        theta_r[k], delta_r[k] = theta_cov >= fp.theta_cov_min, f["c_any"] >= fp.c_any_min
        raw[k] = sw.raw_state(slow, sw.light_stage(f["c_any"], theta_cov, None, fp), flag)
        if with_beta and st.awake_literal[k] and slow not in sw.DEEP:
            fr, pxx = signal.welch(xz[a:b], FS, nperseg=2 * FS)
            try:
                r = cortical_beta(fr, pxx, FS)
                beta_r[k] = bool(r.assessable and r.excess_db >= fp.beta_min_db)
            except Exception:
                pass
    disp = np.full(n_tick + 1, sw.INVALID, object)
    for k in range(4, n_tick + 1):
        disp[k] = sw.displayed_state(raw[max(4, k - 12):k + 1])
    st["raw"], st["disp"], st["slow"], st["flag"] = raw, disp, slow_st, flag_at
    st["theta"], st["delta"], st["beta"] = theta_r, delta_r, beta_r
    # post hoc label (not in the plan): windows where the signal is flat, i.e. the sensor is not yet live
    c1, c2 = np.concatenate(([0], np.cumsum(xz))), np.concatenate(([0], np.cumsum(xz ** 2)))
    kk = np.arange(4, n_tick + 1)
    var = (c2[kk * hop] - c2[kk * hop - win]) / win - ((c1[kk * hop] - c1[kk * hop - win]) / win) ** 2
    flat = np.ones(n_tick + 1, bool)
    flat[4:] = np.sqrt(np.maximum(var, 0)) < FLAT_UV
    st["flat"] = flat
    st["cid"], st["age"] = cid, d["age"]
    keep = st[st.awake | st.awake_literal | st.maint | st.maint_sr].copy()
    return cid, keep, None


def make_flagger(cfg, an, eeg, p):
    kind = cfg["flag"]
    if kind == "g1b":
        idx, fp = sw.FlagIndex(an), sw.OcularFlagParams(**cfg.get("flag_params", {}))
        return lambda a, b: sw.ocular_flag(idx, a, b, FS, fp)
    if kind == "none":
        return lambda a, b: False
    raise ValueError(kind)


# ---------------------------------------------------------------------------------------------
def case_class(g):
    m = g[g.maint]
    if not len(m):
        return "none"
    if m.route_v.mean() >= 0.9:
        return "volatile"
    if m.route_p_clean.mean() >= 0.9:
        return "TIVA"
    return "mixed"


def shares(x, col):
    n = len(x)
    if not n:
        return dict(n=0)
    s = x[col]
    return dict(n=n, minutes=n * 5 / 60, deep=float(s.isin(sw.DEEP).mean()), withheld=float((s == sw.WITHHELD).mean()),
                invalid=float((s == sw.INVALID).mean()), ab1=float((s == "A-B1").mean()), b2c=float((s == "B2-C").mean()))


def boot(x, col, n_boot=2000):
    by = x.groupby("cid")[col].agg(n="size", k=lambda s: s.isin(sw.DEEP).sum()).to_numpy(float)
    if not len(by):
        return [np.nan, np.nan]
    rng = np.random.default_rng(SEED)
    i = rng.integers(0, len(by), (n_boot, len(by)))
    r = by[i, 1].sum(1) / by[i, 0].sum(1)
    return [float(q) for q in np.percentile(r, [2.5, 97.5])]


def summarise(T, clin):
    cls = T.groupby("cid").apply(case_class, include_groups=False)
    T = T.assign(cls=T.cid.map(cls))
    aw, mt = T[T.awake], T[T.maint]
    out = dict(n_cases_scored=int(T.cid.nunique()))
    for mode in ("disp", "raw"):
        a, m = shares(aw, mode), shares(mt, mode)
        per_a = aw.groupby("cid")[mode].apply(lambda s: s.isin(sw.DEEP).any())
        per_m = mt.groupby("cid")[mode].apply(lambda s: s.isin(sw.DEEP).mean())
        o = dict(awake=a, awake_ci=boot(aw, mode), awake_cases=int(len(per_a)), awake_cases_any_deep=int(per_a.sum()),
                 awake_cases_any_deep_share=float(per_a.mean()) if len(per_a) else np.nan,
                 maint=m, maint_ci=boot(mt, mode), maint_cases=int(len(per_m)),
                 maint_case_quartiles=[float(q) for q in per_m.quantile([.25, .5, .75])] if len(per_m) else [],
                 maint_cases_below_half=int((per_m < 0.5).sum()))
        sub = {}
        for name, sel in (("TIVA", mt.cls == "TIVA"), ("volatile", mt.cls == "volatile"), ("mixed", mt.cls == "mixed"),
                          ("age<70", mt.age < 70), ("age>=70", mt.age >= 70)):
            g = mt[sel]
            sub[name] = dict(cases=int(g.cid.nunique()), **shares(g, mode), ci=boot(g, mode))
        o["maint_subgroups"] = sub
        # sensitivity definitions of awake
        mdz = set(clin.index[clin.intraop_mdz.fillna(0) > 0])
        has_ppf_pump = set(int(c) for c in T.cid.unique() if c in PPF_PUMP)
        bolus = set(clin.index[clin.intraop_ppf.fillna(0) > 0]) - has_ppf_pump
        sens = {"literal": T[T.awake_literal], "no_midazolam": aw[~aw.cid.isin(mdz)],
                "no_hand_propofol_bolus": aw[~aw.cid.isin(bolus)], "bis>=80": aw[aw.bis >= 80],
                "posthoc_not_flat": aw[~aw.flat], "posthoc_not_flat_bis>=80": aw[~aw.flat & (aw.bis >= 80)]}
        o["awake_sensitivity"] = {k: dict(cases=int(v.cid.nunique()), **shares(v, mode),
                                          cases_any_deep=int(v.groupby("cid")[mode].apply(lambda s: s.isin(sw.DEEP).any()).sum()))
                                  for k, v in sens.items()}
        out[mode] = o
    d = out["disp"]
    out["stop_condition"] = dict(
        awake_deep_le_2pct=bool(d["awake"].get("deep", 1) <= 0.02),
        awake_cases_le_10pct=bool(d["awake_cases_any_deep_share"] <= 0.10),
        maint_deep_ge_50pct=bool(d["maint"].get("deep", 0) >= 0.50))
    out["stop_condition"]["met"] = all(out["stop_condition"].values())
    # routes to B2-C in awake time (raw windows), and before/after the flag
    lightw = aw[~aw.slow.isin(sw.DEEP) & (aw.raw != sw.INVALID)]
    out["awake_routes_raw"] = dict(
        b2c=float((aw.raw == "B2-C").mean()) if len(aw) else np.nan,
        theta=float((lightw.theta).sum() / max(len(aw), 1)), low_delta=float((lightw.delta).sum() / max(len(aw), 1)),
        beta=float((lightw.beta).sum() / max(len(aw), 1)),
        b2c_with_beta=float((lightw.theta | lightw.delta | lightw.beta).sum() / max(len(aw), 1)))
    out["before_flag_raw"] = dict(awake_deep=float(aw.slow.isin(sw.DEEP).mean()) if len(aw) else np.nan,
                                  maint_deep=float(mt.slow.isin(sw.DEEP).mean()) if len(mt) else np.nan,
                                  awake_flag=float(aw.flag[aw.raw != sw.INVALID].mean()) if len(aw) else np.nan,
                                  maint_flag=float(mt.flag[mt.raw != sw.INVALID].mean()) if len(mt) else np.nan)
    out["maint_sr_excluded_share"] = float(T.maint_sr.sum() / max((T.maint | T.maint_sr).sum(), 1))
    out["awake_bis_lt80_share"] = float((aw.bis < 80).mean()) if len(aw) else np.nan
    out["awake_flat_share"] = float(aw.flat.mean()) if len(aw) else np.nan
    out["awake_bis"] = dict(missing=float(aw.bis.isna().mean()), zero=float((aw.bis <= 0).mean()),
                            lt80=float(((aw.bis > 0) & (aw.bis < 80)).mean()), ge80=float((aw.bis >= 80).mean())) if len(aw) else {}
    live = aw[~aw.flat]
    ll = live[~live.slow.isin(sw.DEEP) & (live.raw != sw.INVALID)]
    out["awake_routes_raw_not_flat"] = dict(
        n=int(len(live)), b2c=float((live.raw == "B2-C").mean()), theta=float(ll.theta.sum() / max(len(live), 1)),
        low_delta=float(ll.delta.sum() / max(len(live), 1)), beta=float(ll.beta.sum() / max(len(live), 1)),
        b2c_with_beta=float((ll.theta | ll.delta | ll.beta).sum() / max(len(live), 1)),
        deep_before_flag=float(live.slow.isin(sw.DEEP).mean()), withheld=float((live.raw == sw.WITHHELD).mean()),
        invalid=float((live.raw == sw.INVALID).mean()), ab1=float((live.raw == "A-B1").mean()))
    out["class_counts"] = cls.value_counts().to_dict()
    return out, T


PPF_PUMP = set()


def run(name, cfg=None, with_beta=False, workers=4, quiet=False):
    cfg = cfg or CONFIGS[name]
    clin = clinical()
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(score_case, [(c, clin.loc[c], cfg, with_beta) for c in ALL]))
    excluded = {int(c): e for c, t, e in res if t is None}
    T = pd.concat([t for _, t, _ in res if t is not None], ignore_index=True)
    cl = VitalDBClient(offline=True)
    PPF_PUMP.update(int(r["caseid"]) for r in cl.tracks() if r["tname"] == "Orchestra/PPF20_RATE" and int(r["caseid"]) in set(ALL))
    out, T = summarise(T, clin)
    out["config"], out["name"], out["excluded"] = cfg, name, excluded
    out["n_excluded_no_pump"] = sum(v == "no pump records" for v in excluded.values())
    (OUT / name).mkdir(parents=True, exist_ok=True)
    (OUT / name / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    if not quiet:
        T.to_pickle(OUT / name / "ticks.pkl")
    log = OUT / "configs_tried.jsonl"
    with open(log, "a") as f:
        d = out["disp"]
        f.write(json.dumps(dict(name=name, config=cfg, awake_deep=d["awake"].get("deep"), awake_cases=d["awake_cases_any_deep_share"],
                                maint_deep=d["maint"].get("deep"), met=out["stop_condition"]["met"]), default=str) + "\n")
    return out


def brief(o):
    d = o["disp"]
    s = d["maint_subgroups"]
    return (f"{o['name']}: awake deep {100*d['awake'].get('deep', float('nan')):.2f}% ({d['awake'].get('minutes', 0):.0f} min, "
            f"{d['awake_cases_any_deep']}/{d['awake_cases']} cases) wh {100*d['awake'].get('withheld', 0):.1f}% inv {100*d['awake'].get('invalid', 0):.1f}% | "
            f"maint deep {100*d['maint'].get('deep', float('nan')):.1f}% wh {100*d['maint'].get('withheld', 0):.1f}% inv {100*d['maint'].get('invalid', 0):.1f}% "
            f"ab1 {100*d['maint'].get('ab1', 0):.1f}% b2c {100*d['maint'].get('b2c', 0):.1f}% | "
            + " ".join(f"{k} {100*v.get('deep', float('nan')):.0f}%({v['cases']})" for k, v in s.items())
            + f" | pre-flag awake {100*o['before_flag_raw']['awake_deep']:.1f}% maint {100*o['before_flag_raw']['maint_deep']:.1f}%"
            + f" | met={o['stop_condition']['met']}")


# ---------------------------------------------------------------------------------------------
def bound_case(args):
    """Upper bound on D0-E with the stage definitions fixed: no shape, run, isolation or movement
    guard and no flag. A window counts as D0 or deeper if waves of at least a_high (0.5-2 Hz) cover
    at least `need` of its samples outside gaps and hard faults. With need = 0.05 this bounds every
    guarded variant: a window needs half its time usable and 10% of the usable time in such waves."""
    cid, info = args
    d = load(cid, info)
    if not d["pump"] or not np.isfinite(d.get("t_inf", np.nan)):
        return None
    p = sw.SlowWaveParams()
    hop, win = 5 * FS, 20 * FS
    n_tick = len(d["eeg"]) // hop
    st = tick_states(d, n_tick)
    cov = {}
    for ch in ("1", "2", "diff"):
        x = channel(d["eeg"], ch)
        gap = ~np.isfinite(x)
        xz = np.where(gap, 0.0, x)
        fault = sw.hard_fault_mask(xz, FS, p) | sw._dilate(gap, int(p.fault_pad_s * FS))
        slow = sw.bandpass(xz, *p.slow_band, FS)
        hi = np.zeros(len(x), bool)
        for w in sw.detect_waves(slow, FS, p):
            if w.pp >= p.a_high and w.freq <= p.high_fmax and not fault[w.start:w.end].any():
                hi[w.start:w.end] = True
        ch_, cf = np.concatenate(([0], np.cumsum(hi))), np.concatenate(([0], np.cumsum(~fault)))
        k = np.arange(4, n_tick + 1)
        h, g = ch_[k * hop] - ch_[k * hop - win], cf[k * hop] - cf[k * hop - win]
        c10 = np.zeros(n_tick + 1)
        c05 = np.zeros(n_tick + 1)
        c10[4:] = np.where(g >= p.usable_min * win, h / np.maximum(g, 1), 0.0)
        c05[4:] = h / win
        cov[ch] = (c10, c05)
    st["cid"], st["age"] = cid, d["age"]
    for ch, (c10, c05) in cov.items():
        st[f"noguard_{ch}"], st[f"strict_{ch}"] = c10 >= 0.10, c05 >= 0.05
    st["noguard_best"] = st[[f"noguard_{c}" for c in cov]].any(axis=1)
    st["strict_best"] = st[[f"strict_{c}" for c in cov]].any(axis=1)
    for c in [c for c in st.columns if c.startswith(("noguard", "strict"))]:
        v = st[c].to_numpy()
        st[c + "_60s"] = np.array([v[max(4, k - 12):k + 1].all() if k >= 4 else False for k in range(len(v))])
    st["raw"] = "x"
    return st[st.awake | st.maint].copy()


def bound(workers=4):
    clin = clinical()
    with ProcessPoolExecutor(workers) as ex:
        T = pd.concat([t for t in ex.map(bound_case, [(c, clin.loc[c]) for c in ALL]) if t is not None], ignore_index=True)
    cls = T.assign(route_v=T.route_v, route_p_clean=T.route_p_clean).groupby("cid").apply(case_class, include_groups=False)
    T["cls"] = T.cid.map(cls)
    cols = [c for c in T.columns if c.startswith(("noguard", "strict"))]
    aw, mt = T[T.awake], T[T.maint]
    rows = {"awake": aw[cols].mean(), "maintenance": mt[cols].mean(), "TIVA": mt[mt.cls == "TIVA"][cols].mean(),
            "volatile": mt[mt.cls == "volatile"][cols].mean(), "age<70": mt[mt.age < 70][cols].mean(),
            "age>=70": mt[mt.age >= 70][cols].mean()}
    tab = (100 * pd.DataFrame(rows)).round(1)
    per = mt.groupby("cid")[cols].mean()
    extra = dict(cases_maint=int(len(per)), cases_ge_half={c: int((per[c] >= 0.5).sum()) for c in cols},
                 case_median={c: float(per[c].median()) for c in cols})
    (OUT / "bound").mkdir(parents=True, exist_ok=True)
    tab.to_csv(OUT / "bound" / "table.csv")
    (OUT / "bound" / "extra.json").write_text(json.dumps(extra, indent=1))
    T.to_pickle(OUT / "bound" / "ticks.pkl")
    return tab, extra


# ---------------------------------------------------------------------------------------------
def describe_case(args):
    """Descriptive only: slow-wave amplitudes on channel 1 and how each wave of at least a_any
    appears on channel 2 (regression slope and correlation over the wave), by state."""
    cid, info = args
    d = load(cid, info)
    if not d["pump"] or not np.isfinite(d.get("t_inf", np.nan)):
        return []
    hop = 5 * FS
    st = tick_states(d, len(d["eeg"]) // hop)
    p = sw.SlowWaveParams()
    e = d["eeg"]
    gap = ~np.isfinite(e).all(1)
    x1, x2 = np.where(gap, 0, e[:, 0]), np.where(gap, 0, e[:, 1])
    fault = sw.hard_fault_mask(x1, FS, p) | sw.hard_fault_mask(x2, FS, p) | sw._dilate(gap, int(p.fault_pad_s * FS))
    s1, s2 = sw.bandpass(x1, *p.slow_band, FS), sw.bandpass(x2, *p.slow_band, FS)
    waves = sw.detect_waves(s1, FS, p)
    out = []
    for state in ("awake", "maint"):
        m = np.zeros(len(x1), bool)
        for k in np.where(st[state].to_numpy())[0]:
            m[k * hop - hop:k * hop] = True
        ws = [w for w in waves if m[w.start] and not fault[w.start:w.end].any()]
        if len(ws) < 20:
            continue
        pp, dur = np.array([w.pp for w in ws]), np.array([w.end - w.start for w in ws], float)
        o = np.argsort(pp)
        cw = np.cumsum(dur[o]) / dur.sum()
        big = [w for w in ws if w.pp >= p.a_any]
        sl = [float(s1[w.start:w.end] @ s2[w.start:w.end] / (s1[w.start:w.end] @ s1[w.start:w.end])) for w in big]
        out.append(dict(cid=cid, state=state, age=d["age"], rms_slow=float(s1[m & ~fault].std()),
                        **{f"pp{int(100 * q)}": float(pp[o][np.searchsorted(cw, q)]) for q in (.5, .75, .9)},
                        bis=float(np.nanmedian(st.bis[st[state]])), slopes=sl))
    return out


def describe(workers=4):
    clin = clinical()
    with ProcessPoolExecutor(workers) as ex:
        D = pd.DataFrame([r for rr in ex.map(describe_case, [(c, clin.loc[c]) for c in ALL]) for r in rr])
    (OUT / "describe").mkdir(parents=True, exist_ok=True)
    D.to_pickle(OUT / "describe" / "cases.pkl")
    tab = D.groupby("state")[["rms_slow", "pp50", "pp75", "pp90", "bis"]].quantile([.25, .5, .75]).round(1)
    sl = {s: np.concatenate([np.array(v) for v in D[D.state == s].slopes]) for s in ("awake", "maint")}
    from scipy.stats import mannwhitneyu
    auc = float(mannwhitneyu(sl["maint"], sl["awake"]).statistic / (len(sl["maint"]) * len(sl["awake"])))
    extra = dict(slope_quartiles={s: [float(q) for q in np.percentile(v, [25, 50, 75])] for s, v in sl.items()},
                 n_waves={s: int(len(v)) for s, v in sl.items()}, auc_slope_maint_above_awake=auc,
                 maint_by_age=D[D.state == "maint"].groupby(D.age >= 70)[["rms_slow", "pp90"]].median().round(1).to_dict())
    (OUT / "describe" / "extra.json").write_text(json.dumps(extra, indent=1, default=str))
    return tab, extra


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "cache":
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(cache_case, ALL))
        print("cached", len(ALL))
    elif cmd == "run":
        for nm in [a for a in sys.argv[2:] if not a.startswith("--")]:
            print(brief(run(nm, with_beta="--beta" in sys.argv)), flush=True)
    elif cmd == "bound":
        tab, extra = bound()
        pd.set_option("display.width", 200)
        print(tab.to_string())
        print(json.dumps(extra))
    elif cmd == "describe":
        tab, extra = describe()
        print(tab.to_string())
        print(json.dumps(extra, default=str))
