# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Gate G1: ocular activity versus slow waves on one frontal channel, HMC sleep staging database.

Pre-registration: plans/depth-stage-g1-plan.md. Write-up: docs/validation/depth_stage_g1_hmc.md.

    python analysis/hmc_g1.py fetch dev          # download + SHA-256 check, development nights
    python analysis/hmc_g1.py score dev          # results/hmc_g1/dev/  (never committed)
    python analysis/hmc_g1.py freeze             # write analysis/hmc_g1_frozen.json from the defaults
    python analysis/hmc_g1.py fetch test         # refused until the freeze file exists
    python analysis/hmc_g1.py score test

The detector reads EEG F4-M1 only. The EOG channels build the reference labels and the stress
channel; they are never passed to oam.slowwave as evidence.
Files come from PhysioNet's open-data bucket and are checked against its SHA256SUMS.txt.
"""
import argparse
import dataclasses
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from oam import slowwave as sw                     # noqa: E402

BASE = "https://physionet-open.s3.amazonaws.com/hmc-sleep-staging/1.1/"
DATA = Path.home() / ".cache/oam/hmc"
SPLIT = HERE / "hmc_g1_split.json"
FROZEN = HERE / "hmc_g1_frozen.json"
OUT = Path("results/hmc_g1")
FS = 128
STAGES = ["W", "N1", "N2", "N3", "R"]
EOG_MIN_UV, EOG_MIN_SEP_S, EOG_SHARE = 100.0, 0.3, (0.25, 0.75)      # plan section 5
STRESS_GAIN = 0.5                                                    # plan section 6, S4
SEED = 20261214
# Declared at the freeze, before the test set was opened: scored on the test nights for description
# only. The gate is decided by the frozen defaults alone.
SECONDARY = {"strict_run": dict(run_min_waves=5, run_member_min_pp=75.0),
             "polarity": dict(polarity_max=0.2)}


def nights(which):
    s = json.loads(SPLIT.read_text())
    if which == "dev":
        return s["development_examined"] + s["development_drawn"]
    if not FROZEN.exists():
        sys.exit("Refused: the test set is locked until analysis/hmc_g1_frozen.json is committed.")
    return s["test"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def fetch(which):
    DATA.mkdir(parents=True, exist_ok=True)
    sums_path = DATA / "SHA256SUMS.txt"
    if not sums_path.exists():
        urllib.request.urlretrieve(BASE + "SHA256SUMS.txt", sums_path)
    want = json.loads(SPLIT.read_text())["sha256sums_sha256"]
    if sha256(sums_path) != want:
        sys.exit("SHA256SUMS.txt does not match the hash recorded in the split file")
    sums = dict(reversed(line.split()) for line in sums_path.read_text().splitlines() if line.strip())
    log = []
    for rec in nights(which):
        for suffix in (".edf", "_sleepscoring.txt"):
            p = DATA / (rec + suffix)
            if not p.exists():
                urllib.request.urlretrieve(BASE + "recordings/" + rec + suffix, p)
            ok = sha256(p) == sums["recordings/" + rec + suffix]
            log.append((rec + suffix, ok))
            if not ok:
                p.rename(p.with_suffix(p.suffix + ".BAD"))
        print(rec, "ok" if all(o for n, o in log[-2:]) else "CHECKSUM MISMATCH", flush=True)
    bad = [n for n, o in log if not o]
    print(f"{which}: {len(log)} files checked, {len(bad)} mismatches", bad)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"checksums_{which}.txt").write_text("".join(f"{n}\t{'ok' if o else 'MISMATCH'}\n" for n, o in log))
    return not bad


def load(rec):
    """F4-M1, E1-M2, E2-M2 at 128 Hz and the scored epochs [(onset_s, stage)]. Cached as .npz."""
    cache = DATA / "npz" / f"{rec}.npz"
    if cache.exists():
        z = np.load(cache, allow_pickle=False)
        return z["f4"], z["e1"], z["e2"], list(zip(z["t"].tolist(), z["stage"].tolist()))
    import pyedflib
    f = pyedflib.EdfReader(str(DATA / f"{rec}.edf"))
    lab = f.getSignalLabels()
    out = []
    for k in ("EEG F4-M1", "EOG E1-M2", "EOG E2-M2"):
        i = lab.index(k)
        assert f.getSampleFrequency(i) == 256 and f.getPhysicalDimension(i).strip().lower() == "uv", (rec, k)
        out.append(signal.resample_poly(f.readSignal(i), 1, 2).astype(np.float32))
    f.close()
    sc = pd.read_csv(DATA / f"{rec}_sleepscoring.txt", skipinitialspace=True)
    sc.columns = [c.strip() for c in sc.columns]
    ann = sc.Annotation.astype(str).str.strip()
    keep = ann.isin(["Sleep stage " + s for s in STAGES])
    t = sc.loc[keep, "Recording onset"].astype(float).to_numpy()
    st = ann[keep].str.split().str[-1].to_numpy().astype(str)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, f4=out[0], e1=out[1], e2=out[2], t=t, stage=st)
    return out[0], out[1], out[2], list(zip(t.tolist(), st.tolist()))


def ocular_events(e1, e2):
    """Sample indices of EOG-defined ocular events (plan section 5)."""
    a, b = sw.bandpass(e1, 0.5, 10, FS), sw.bandpass(e2, 0.5, 10, FS)
    d = b - a
    pk, _ = signal.find_peaks(np.abs(d), height=EOG_MIN_UV, distance=int(EOG_MIN_SEP_S * FS))
    share = -a[pk] / d[pk]
    return pk[(share >= EOG_SHARE[0]) & (share <= EOG_SHARE[1])]


def score_channel(x, events, epochs, p, tag):
    an = sw.analyse(x, FS, p)
    n = len(x)
    wave_at = np.full(n, -1, np.int32)
    for i, w in enumerate(an.waves):
        wave_at[w.start:w.end] = i
    stage_at = {}
    ep_rows = []
    for t, st in epochs:
        a = int(round(t * FS))
        if a + 30 * FS > n:
            continue
        stage_at[a // (30 * FS)] = st
        deepest, valid = -1, 0
        for off in (0, 5, 10):
            f = sw.window_features(an, a + off * FS, a + (off + 20) * FS, p)
            if f is None:
                continue
            valid += 1
            deepest = max(deepest, sw.SLOW_ORDER.index(sw.raw_slow_stage(f)))
        b = a + 30 * FS
        f30 = sw.window_features(an, a, b, p)
        invalid_w = np.zeros(30 * FS, bool)          # samples lying only in INVALID windows
        if valid < 3:
            cover = np.zeros(30 * FS, bool)
            for off in (0, 5, 10):
                if sw.window_features(an, a + off * FS, a + (off + 20) * FS, p) is not None:
                    cover[off * FS:(off + 20) * FS] = True
            invalid_w = ~cover
        kept = an.high[a:b] & ~invalid_w
        ep_rows.append(dict(t=t, stage=st, valid=valid, deepest=deepest,
                            guarded_high_s=kept.sum() / FS, unguarded_high_s=an.unguarded_high[a:b].sum() / FS,
                            c_high30=np.nan if f30 is None else f30["c_high"],
                            c_high30_unguarded=an.unguarded_high[a:b].mean(), bad=an.bad[a:b].mean()))
    ev_rows = []
    for k in events:
        st = None
        for t, s in epochs:                           # epochs are few thousand; events few thousand
            if t * FS <= k < (t + 30) * FS:
                st = s
                break
        if st is None:
            continue
        i = wave_at[k]
        ev_rows.append(dict(sample=int(k), stage=st, visible=i >= 0,
                            accepted=bool(i >= 0 and an.waves[i].cortical and not an.bad[k]),
                            label=an.waves[i].label if i >= 0 else "", pp=an.waves[i].pp if i >= 0 else 0.0))
    lab_rows = []
    ep_idx = np.array([t for t, s in epochs])
    ep_st = np.array([s for t, s in epochs])
    for w in an.waves:
        j = np.searchsorted(ep_idx, w.start / FS, side="right") - 1
        if j >= 0 and w.start / FS < ep_idx[j] + 30:
            lab_rows.append((ep_st[j], "cortical" if w.cortical else w.label))
    labels = pd.DataFrame(lab_rows, columns=["stage", "label"]).value_counts().reset_index(name="n")
    for d in (ep_rows, ev_rows):
        for r in d:
            r["channel"] = tag
    labels["channel"] = tag
    return pd.DataFrame(ep_rows), pd.DataFrame(ev_rows), labels


def score_night(args):
    rec, pdict = args
    p = sw.SlowWaveParams(**pdict)
    try:
        f4, e1, e2, epochs = load(rec)
    except Exception as exc:                          # missing channel / unreadable scoring: excluded and listed
        return rec, None, repr(exc)
    f4, e1, e2 = (np.asarray(v, float) for v in (f4, e1, e2))
    ev = ocular_events(e1, e2)
    parts = [score_channel(f4, ev, epochs, p, "F4"),
             score_channel(f4 + STRESS_GAIN * (e2 - e1), ev, epochs, p, "stress")]
    out = []
    for i in range(3):
        d = pd.concat([q[i] for q in parts], ignore_index=True)
        d["rec"] = rec
        out.append(d)
    return rec, out, None


def endpoints(ep, ev):
    """The plan's endpoints for one channel, from per-epoch and per-event tables."""
    w = ep[ep.stage == "W"]
    wv = w[w.valid > 0]
    by = wv.groupby("rec").agg(n=("deepest", "size"), deep=("deepest", lambda s: (s >= 1).mean()))
    elig = by[by.n >= 10]
    n3 = ep[ep.stage == "N3"]
    evw = ev[(ev.stage == "W")] if len(ev) else ev
    vis = evw[evw.visible] if len(evw) else evw
    r = dict(
        P1=float(vis.accepted.mean()) if len(vis) else float("nan"),
        P2a=float((wv.deepest >= 1).mean()) if len(wv) else float("nan"),
        P2b=float((elig.deep > 0.10).mean()) if len(elig) else float("nan"),
        P3=float(n3.guarded_high_s.sum() / n3.unguarded_high_s.sum()) if n3.unguarded_high_s.sum() > 0 else float("nan"),
        S1_all_W=float(evw.accepted.mean()) if len(evw) else float("nan"),
        S2_invalid_W=float((w.valid == 0).mean()) if len(w) else float("nan"),
        S2_invalid_N3=float((n3.valid == 0).mean()) if len(n3) else float("nan"),
        n_W_events=int(len(evw)), n_W_events_visible=int(len(vis)), n_W_epochs_valid=int(len(wv)),
        n_nights_eligible=int(len(elig)), n_N3_epochs=int(len(n3)))
    evr = ev[ev.stage == "R"] if len(ev) else ev
    r["S1_R_visible"] = float(evr[evr.visible].accepted.mean()) if len(evr) and evr.visible.any() else float("nan")
    r["n_R_events_visible"] = int(evr.visible.sum()) if len(evr) else 0
    for s in STAGES:
        e = ep[(ep.stage == s) & (ep.valid > 0)]
        r[f"S3_D0plus_{s}"] = float((e.deepest >= 1).mean()) if len(e) else float("nan")
    v = n3[n3.c_high30.notna()]
    r["S3_N3_c_high_ge20_guarded"] = float((n3.c_high30.fillna(0) >= 0.20).mean()) if len(n3) else float("nan")
    r["S3_N3_c_high_ge20_unguarded"] = float((n3.c_high30_unguarded >= 0.20).mean()) if len(n3) else float("nan")
    r["N3_median_c_high_guarded"] = float(v.c_high30.median()) if len(v) else float("nan")
    return r


def summarise(ep, ev, n_boot=2000):
    out = {}
    rng = np.random.default_rng(SEED)
    recs = sorted(ep.rec.unique())
    for ch in ("F4", "stress"):
        e, v = ep[ep.channel == ch], ev[ev.channel == ch]
        point = endpoints(e, v)
        eg = {r: g for r, g in e.groupby("rec")}
        vg = {r: g for r, g in v.groupby("rec")}
        empty_v = v.iloc[:0]
        boots = {k: [] for k in ("P1", "P2a", "P2b", "P3")}
        for _ in range(n_boot):
            pick = rng.choice(recs, len(recs))
            eb = pd.concat([eg[r].assign(rec=f"{r}_{i}") for i, r in enumerate(pick)], ignore_index=True)
            vb = pd.concat([vg.get(r, empty_v) for r in pick], ignore_index=True)
            pb = endpoints(eb, vb)
            for k in boots:
                boots[k].append(pb[k])
        for k, vals in boots.items():
            lo, hi = np.nanpercentile(vals, [2.5, 97.5])
            point[k + "_ci95"] = [float(lo), float(hi)]
        out[ch] = point
    return out


def score(which, pdict, workers, n_boot, tag=None, subset=None):
    recs = nights(which)
    if subset:
        recs = recs[:subset]
    out = OUT / (tag or which)
    out.mkdir(parents=True, exist_ok=True)
    eps, evs, labs, excluded = [], [], [], []
    with ProcessPoolExecutor(workers) as ex:
        for rec, res, err in ex.map(score_night, [(r, pdict) for r in recs]):
            if err:
                excluded.append((rec, err))
                continue
            eps.append(res[0]); evs.append(res[1]); labs.append(res[2])
    ep, ev, lab = (pd.concat(x, ignore_index=True) for x in (eps, evs, labs))
    ep.to_csv(out / "epochs.csv", index=False)
    ev.to_csv(out / "events.csv", index=False)
    lab = lab.groupby(["channel", "stage", "label"]).n.sum().reset_index()
    lab.to_csv(out / "labels.csv", index=False)
    summ = summarise(ep, ev, n_boot)
    summ["nights"], summ["excluded"], summ["params"] = len(recs) - len(excluded), excluded, pdict
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    for ch in ("F4", "stress"):
        s = summ[ch]
        print(f"[{ch}] P1 {s['P1']:.4f} (n={s['n_W_events_visible']} of {s['n_W_events']})  P2a {s['P2a']:.4f} (n={s['n_W_epochs_valid']})"
              f"  P2b {s['P2b']:.4f} (n={s['n_nights_eligible']})  P3 {s['P3']:.4f}  invalid W {s['S2_invalid_W']:.3f} N3 {s['S2_invalid_N3']:.3f}"
              f"  D0+ N1 {s['S3_D0plus_N1']:.3f} N2 {s['S3_D0plus_N2']:.3f} N3 {s['S3_D0plus_N3']:.3f} R {s['S3_D0plus_R']:.3f}")
    if excluded:
        print("excluded:", excluded)
    return summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "score", "freeze"])
    ap.add_argument("which", nargs="?", choices=["dev", "test"])
    ap.add_argument("--params", help="JSON of SlowWaveParams overrides (development only)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--tag")
    ap.add_argument("--subset", type=int)
    ap.add_argument("--secondary", action="store_true", help="also score the declared secondary configurations")
    a = ap.parse_args()
    defaults = dataclasses.asdict(sw.SlowWaveParams())
    if a.cmd == "freeze":
        FROZEN.write_text(json.dumps(dict(frozen=True, params=defaults, secondary=SECONDARY), indent=1) + "\n")
        print("wrote", FROZEN)
    elif a.cmd == "fetch":
        sys.exit(0 if fetch(a.which) else 1)
    else:
        pdict = dict(defaults)
        if a.which == "test":
            if a.params or a.subset:
                sys.exit("Refused: the test set is scored once, whole, with the frozen parameters.")
            frozen = json.loads(FROZEN.read_text())["params"] if FROZEN.exists() else None
            if frozen is not None and json.loads(json.dumps(defaults)) != frozen:
                sys.exit("Refused: oam.slowwave defaults differ from analysis/hmc_g1_frozen.json")
        elif a.params:
            pdict.update(json.loads(a.params))
        pdict = {k: tuple(v) if isinstance(v, list) else v for k, v in pdict.items()}
        score(a.which, pdict, a.workers, a.boot, a.tag, a.subset)
        if a.which == "test" or a.secondary:
            for name, over in SECONDARY.items():
                print("secondary configuration:", name, over)
                score(a.which, {**pdict, **over}, a.workers, a.boot, f"{a.tag or a.which}_{name}", a.subset)


if __name__ == "__main__":
    main()
