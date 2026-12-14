# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Gate G1b: a window-level ocular flag that withholds D0-E, tested on Sleep-EDF (Fpz-Cz, staging only).

Pre-registration: plans/depth-stage-g1b-plan.md. Write-up: docs/validation/depth_stage_g1b_sleepedf.md.

    python analysis/sleepedf_g1b.py score hmcdev     # development: the 67 HMC development nights, F4-M1
    python analysis/sleepedf_g1b.py freeze           # write analysis/sleepedf_g1b_frozen.json
    python analysis/sleepedf_g1b.py fetch test       # refused until the freeze file exists
    python analysis/sleepedf_g1b.py score test       # one pass

The detector and the flag read one EEG channel. No EOG channel is read from Sleep-EDF.
The 84 HMC test nights are closed and cannot be reached from this script.
"""
import argparse
import dataclasses
import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from oam import slowwave as sw                     # noqa: E402
from oam.beta import cortical_beta                 # noqa: E402

BASE = "https://physionet-open.s3.amazonaws.com/sleep-edfx/1.0.0/"
DATA = Path.home() / ".cache/oam/sleepedf"
SPLIT = HERE / "sleepedf_g1b_split.json"
FROZEN = HERE / "sleepedf_g1b_frozen.json"
OUT = Path("results/g1b")
FS = 128
SEED = 20261214
BETA_EVERY = 10
STAGES = ["W", "S1", "S2", "S3-S4", "R"]
SLEEPEDF_STAGE = {"Sleep stage W": "W", "Sleep stage 1": "S1", "Sleep stage 2": "S2", "Sleep stage 3": "S3-S4",
                  "Sleep stage 4": "S3-S4", "Sleep stage R": "R"}
HMC_STAGE = {"W": "W", "N1": "S1", "N2": "S2", "N3": "S3-S4", "R": "R"}


# ---- minimal EDF / EDF+ reading (no third-party reader, so a non-compliant header cannot stop the run) ----

def edf_header(path):
    with open(path, "rb") as f:
        h = f.read(256)
        ns = int(h[252:256])
        sh = f.read(256 * ns)

    def field(off, width, conv=str):
        return [conv(sh[off * ns + i * width: off * ns + (i + 1) * width].decode("latin-1").strip()) for i in range(ns)]
    return dict(header_bytes=int(h[184:192]), n_records=int(h[236:244]), record_s=float(h[244:252]), ns=ns,
                label=field(0, 16), dim=field(96, 8), pmin=field(104, 8, float), pmax=field(112, 8, float),
                dmin=field(120, 8, float), dmax=field(128, 8, float), spr=field(216, 8, int))


def edf_signal(path, label):
    """One signal in physical units, and its sampling rate."""
    h = edf_header(path)
    i = h["label"].index(label)
    raw = np.fromfile(path, dtype="<i2", offset=h["header_bytes"])
    per = sum(h["spr"])
    raw = raw[: (len(raw) // per) * per].reshape(-1, per)
    a = sum(h["spr"][:i])
    x = raw[:, a:a + h["spr"][i]].ravel().astype(float)
    gain = (h["pmax"][i] - h["pmin"][i]) / (h["dmax"][i] - h["dmin"][i])
    return (x - h["dmin"][i]) * gain + h["pmin"][i], h["spr"][i] / h["record_s"], h["dim"][i]


def edf_annotations(path):
    """[(onset_s, duration_s, text)] from an EDF+ annotations signal."""
    h = edf_header(path)
    i = h["label"].index("EDF Annotations")
    data = np.fromfile(path, dtype=np.uint8, offset=h["header_bytes"])
    per = 2 * sum(h["spr"])
    data = data[: (len(data) // per) * per].reshape(-1, per)
    a = 2 * sum(h["spr"][:i])
    blob = data[:, a:a + 2 * h["spr"][i]].tobytes()
    out = []
    for tal in blob.split(b"\x00"):
        m = re.match(rb"([+-]\d+\.?\d*)(?:\x15(\d+\.?\d*))?\x14(.*)", tal, re.S)
        if not m:
            continue
        for text in m.group(3).split(b"\x14"):
            if text:
                out.append((float(m.group(1)), float(m.group(2) or 0), text.decode("latin-1").strip()))
    return out


# ---- data access ----

def recordings(which):
    if which == "hmcdev":
        s = json.loads((HERE / "hmc_g1_split.json").read_text())
        return s["development_examined"] + s["development_drawn"]            # never s["test"]: closed
    if not FROZEN.exists():
        sys.exit("Refused: Sleep-EDF is locked until analysis/sleepedf_g1b_frozen.json is committed.")
    return json.loads(SPLIT.read_text())["test"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def fetch():
    recs = recordings("test")
    files = json.loads(SPLIT.read_text())["files"]
    DATA.mkdir(parents=True, exist_ok=True)
    sums_path = DATA / "SHA256SUMS.txt"
    if not sums_path.exists():
        urllib.request.urlretrieve(BASE + "SHA256SUMS.txt", sums_path)
    sums = dict(reversed(line.split()) for line in sums_path.read_text().splitlines() if line.strip())
    log = []
    for rec in recs:
        for name in files[rec]:
            p = DATA / name
            if not p.exists():
                urllib.request.urlretrieve(BASE + "sleep-cassette/" + name, p)
            ok = sha256(p) == sums["sleep-cassette/" + name]
            log.append((name, ok))
            if not ok:
                p.rename(p.with_suffix(".BAD"))
        print(rec, "ok" if all(o for n, o in log[-2:]) else "CHECKSUM MISMATCH", flush=True)
    bad = [n for n, o in log if not o]
    print(f"{len(log)} files checked, {len(bad)} mismatches; SHA256SUMS.txt sha256 {sha256(sums_path)}", bad)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "checksums_test.txt").write_text(f"SHA256SUMS.txt\t{sha256(sums_path)}\n" + "".join(
        f"{n}\t{'ok' if o else 'MISMATCH'}\n" for n, o in log))
    return not bad


def load(which, rec):
    """One frontal EEG channel at 128 Hz in uV, and [(onset_s, stage)] for 30 s epochs."""
    if which == "hmcdev":
        import hmc_g1
        f4, _, _, ep = hmc_g1.load(rec)
        return np.asarray(f4, float), [(t, HMC_STAGE[s]) for t, s in ep]
    psg, hyp = json.loads(SPLIT.read_text())["files"][rec]
    x, fs, dim = edf_signal(DATA / psg, "EEG Fpz-Cz")
    assert fs == 100 and dim.lower() == "uv", (rec, fs, dim)
    x = signal.resample_poly(x, 32, 25)
    epochs = []
    for onset, dur, text in edf_annotations(DATA / hyp):
        if text in SLEEPEDF_STAGE:
            epochs += [(onset + 30.0 * k, SLEEPEDF_STAGE[text]) for k in range(int(round(dur / 30.0)))]
    assert epochs, rec
    return x, epochs


# ---- scoring ----

def score_night(args):
    which, rec, gp, fpd = args
    p, fp = sw.SlowWaveParams(**gp), sw.OcularFlagParams(**fpd)
    try:
        x, epochs = load(which, rec)
    except Exception as exc:                          # missing channel / unreadable hypnogram: excluded and listed
        return rec, None, repr(exc)
    n = len(x)
    an = sw.analyse(x, FS, p)
    idx = sw.FlagIndex(an)
    good = ~an.bad
    cs = {k: np.concatenate(([0], np.cumsum(v))) for k, v in
          dict(good=good, any=an.any_, high=an.high, e=an.e, theta=sw.theta_mask(x, FS, fp) & good).items()}
    hop, win = 5 * FS, 20 * FS
    n_tick = n // hop
    # beta excess per 30 s block (None where not assessable)
    n_blk = n // (30 * FS)
    beta = np.full(n_blk + 1, np.nan)
    # The fit is slow, and the beta route is a reported figure only: it is computed for a fixed
    # one-in-ten sample of wake epochs (30 s block index divisible by 10).
    beta_blocks = {int(round(t / 30.0)) for t, st in epochs if st == "W" and int(round(t / 30.0)) % BETA_EVERY == 0}
    for k in sorted(b for b in beta_blocks if b < n_blk):
        seg = x[k * 30 * FS:(k + 1) * 30 * FS]
        f, pxx = signal.welch(seg, FS, nperseg=2 * FS)
        try:
            r = cortical_beta(f, pxx, FS)
            if r.assessable:
                beta[k] = r.excess_db
        except Exception:
            pass
    raw = np.empty((2, n_tick + 1), object)           # row 0 without the beta route, row 1 with it
    raw[:] = sw.INVALID
    deep_pre = np.zeros(n_tick + 1, bool)
    flag_at = np.zeros(n_tick + 1, bool)
    for k in range(4, n_tick + 1):                    # tick k closes the window [5k - 20, 5k) s
        b = k * hop
        a = b - win
        usable = cs["good"][b] - cs["good"][a]
        if usable < p.usable_min * win:
            continue
        f = dict(c_any=(cs["any"][b] - cs["any"][a]) / usable, c_high=(cs["high"][b] - cs["high"][a]) / usable,
                 c_E=(cs["e"][b] - cs["e"][a]) / usable)
        slow = sw.raw_slow_stage(f)
        flag = sw.ocular_flag(idx, a, b, FS, fp)
        flag_at[k], deep_pre[k] = flag, slow in sw.DEEP
        theta_cov = (cs["theta"][b] - cs["theta"][a]) / usable
        bdb = beta[min((b - 1) // (30 * FS), n_blk)]
        raw[0, k] = sw.raw_state(slow, sw.light_stage(f["c_any"], theta_cov, None, fp), flag)
        raw[1, k] = sw.raw_state(slow, sw.light_stage(f["c_any"], theta_cov, None if np.isnan(bdb) else bdb, fp), flag)
    disp = np.empty_like(raw)
    disp[:] = sw.INVALID
    for k in range(4, n_tick + 1):
        disp[0, k] = sw.displayed_state(raw[0, max(4, k - 12):k + 1])
    sleep_t = [t for t, s in epochs if s != "W"]
    bed = (min(sleep_t) - 1800, max(sleep_t) + 30 + 1800) if sleep_t else (np.inf, -np.inf)
    rows = []
    for t, st in epochs:
        k0 = int(round(t / 5.0))
        if (k0 + 6) > n_tick or k0 < 0:
            continue
        ks = [k0 + 4, k0 + 5, k0 + 6]                 # windows starting 0, 5, 10 s into the epoch
        kd = list(range(k0 + 1, k0 + 7))              # display updates inside the epoch
        r0, r1 = raw[0, ks], raw[1, ks]
        d0 = disp[0, kd]
        valid = r0 != sw.INVALID
        rows.append(dict(
            rec=rec, t=t, stage=st, in_bed=bed[0] <= t < bed[1],
            raw_valid=bool(valid.any()), raw_deep_pre=bool(deep_pre[ks].any()),
            raw_shown=bool(np.isin(r0, sw.DEEP).any()), raw_withheld=bool((r0 == sw.WITHHELD).any()),
            raw_b2c=bool((r0 == "B2-C").any()), raw_b2c_beta=bool((r1 == "B2-C").any()),
            flag_windows=int(flag_at[ks][valid].sum()), valid_windows=int(valid.sum()),
            disp_valid=bool((d0 != sw.INVALID).any()), disp_shown=bool(np.isin(d0, sw.DEEP).any()),
            disp_withheld=bool((d0 == sw.WITHHELD).any()), disp_b2c=bool((d0 == "B2-C").any()),
            beta_done=int(round(t / 30.0)) in beta_blocks,
            beta_assessable=bool(not np.isnan(beta[min(int(round(t / 30.0)), n_blk)]))))
    return rec, pd.DataFrame(rows), None


def endpoints(e, mode="raw"):
    v, shown, wh, b2c = (e[f"{mode}_{k}"] for k in ("valid", "shown", "withheld", "b2c"))
    w = e.stage == "W"
    wv = e[w & v]
    by = wv.groupby("night").agg(n=(f"{mode}_shown", "size"), r=(f"{mode}_shown", "mean"))
    el = by[by.n >= 10]
    n3 = e[e.stage == "S3-S4"]
    n3v, n3s, n3w = n3[f"{mode}_valid"], n3[f"{mode}_shown"], n3[f"{mode}_withheld"]
    nan = float("nan")
    return dict(
        P1=float(wv[f"{mode}_shown"].mean()) if len(wv) else nan,
        P2=float((el.r > 0.05).mean()) if len(el) else nan,
        n_W_valid=int(len(wv)), n_W=int(w.sum()), n_nights_eligible=int(len(el)),
        max_night=float(el.r.max()) if len(el) else nan,
        R1_N3_shown=float(n3s.mean()) if len(n3) else nan,
        R1_N3_withheld=float((n3w & ~n3s).mean()) if len(n3) else nan,
        R1_N3_invalid=float((~n3v).mean()) if len(n3) else nan, n_N3=int(len(n3)),
        R2_W_b2c=float(wv[f"{mode}_b2c"].mean()) if len(wv) else nan,
        **beta_route(wv, mode),
        W_withheld=float((wv[f"{mode}_withheld"] & ~wv[f"{mode}_shown"]).mean()) if len(wv) else nan,
        R4_P1_all_W=float(e[w][f"{mode}_shown"].mean()) if w.any() else nan,
        W_invalid=float((~e[w][f"{mode}_valid"]).mean()) if w.any() else nan)


def beta_route(wv, mode):
    """B2-C rate with the beta route, on the sampled wake epochs (raw windows only)."""
    if mode != "raw":
        return {}
    b = wv[wv.beta_done]
    nan = float("nan")
    return dict(R2_beta_sample_n=int(len(b)), R2_beta_assessable=float(b.beta_assessable.mean()) if len(b) else nan,
                R2_sample_b2c=float(b.raw_b2c.mean()) if len(b) else nan,
                R2_sample_b2c_beta=float(b.raw_b2c_beta.mean()) if len(b) else nan)


def boot(e, cluster, mode="raw", n_boot=2000):
    """95% cluster-bootstrap intervals for P1, P2 and the N3 shares, from per-night counts."""
    w = e[(e.stage == "W") & e[f"{mode}_valid"]]
    n3 = e[e.stage == "S3-S4"]
    t = pd.DataFrame({"wn": w.groupby("night").size(), "ws": w.groupby("night")[f"{mode}_shown"].sum(),
                      "nn": n3.groupby("night").size(), "ns": n3.groupby("night")[f"{mode}_shown"].sum()}
                     ).reindex(sorted(e.night.unique())).fillna(0)
    t["cl"] = [cluster(nm) for nm in t.index]
    groups = [g.to_numpy()[:, :4].astype(float) for _, g in t.groupby("cl")]
    rng = np.random.default_rng(SEED)
    out = {"P1": [], "P2": [], "R1_N3_shown": []}
    for _ in range(n_boot):
        a = np.vstack([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        out["P1"].append(a[:, 1].sum() / max(a[:, 0].sum(), 1))
        el = a[a[:, 0] >= 10]
        out["P2"].append(np.mean(el[:, 1] / el[:, 0] > 0.05) if len(el) else np.nan)
        out["R1_N3_shown"].append(a[:, 3].sum() / max(a[:, 2].sum(), 1))
    return {k: [float(q) for q in np.nanpercentile(v, [2.5, 97.5])] for k, v in out.items()}


def summarise(e, which, n_boot):
    e = e.assign(night=e.rec)
    subject = (lambda nm: nm[3:5]) if which == "test" else (lambda nm: nm)
    s = {}
    for mode in ("raw", "disp"):
        s[mode] = endpoints(e, mode)
        s[mode]["ci95_by_night"] = boot(e, lambda nm: nm, mode, n_boot)
        s[mode]["ci95_by_subject"] = boot(e, subject, mode, n_boot)
        s[mode + "_in_bed"] = endpoints(e[e.in_bed], mode)
    v = e[e.raw_valid]
    s["R5_flag_share_of_valid_windows"] = {st: float(g.flag_windows.sum() / max(g.valid_windows.sum(), 1))
                                           for st, g in v.groupby("stage")}
    s["R5_deep_before_withholding"] = {st: float(g.raw_deep_pre.mean()) for st, g in v.groupby("stage")}
    s["R5_shown_after_withholding"] = {st: float(g.raw_shown.mean()) for st, g in v.groupby("stage")}
    s["epochs_by_stage"] = e.stage.value_counts().to_dict()
    return s


def score(which, n_boot, workers, subset=None, flag_over=None, tag=None):
    recs = recordings(which)
    if subset:
        recs = recs[:subset]
    gp = dataclasses.asdict(sw.SlowWaveParams())
    fpd = {**dataclasses.asdict(sw.OcularFlagParams()), **(flag_over or {})}
    out = OUT / (tag or which)
    out.mkdir(parents=True, exist_ok=True)
    parts, excluded = [], []
    with ProcessPoolExecutor(workers) as ex:
        for rec, d, err in ex.map(score_night, [(which, r, gp, fpd) for r in recs]):
            if err:
                excluded.append((rec, err))
            else:
                parts.append(d)
    e = pd.concat(parts, ignore_index=True)
    e.to_csv(out / "epochs.csv", index=False)
    s = summarise(e, which, n_boot)
    s["nights"], s["excluded"], s["flag_params"] = len(parts), excluded, fpd
    (out / "summary.json").write_text(json.dumps(s, indent=1))
    for mode in ("raw", "disp"):
        m = s[mode]
        print(f"[{which} {mode}] P1 {100 * m['P1']:.2f}% {[round(100 * c, 2) for c in m['ci95_by_night']['P1']]} (n={m['n_W_valid']})"
              f"  P2 {100 * m['P2']:.1f}% (n={m['n_nights_eligible']}, worst night {100 * m['max_night']:.1f}%)"
              f" | S3-S4: shown {100 * m['R1_N3_shown']:.1f}% withheld {100 * m['R1_N3_withheld']:.1f}% invalid {100 * m['R1_N3_invalid']:.1f}%"
              f" | W: B2-C {100 * m['R2_W_b2c']:.1f}% (beta sample: {100 * m.get('R2_sample_b2c', float('nan')):.1f} -> {100 * m.get('R2_sample_b2c_beta', float('nan')):.1f}%) withheld {100 * m['W_withheld']:.1f}% invalid {100 * m['W_invalid']:.1f}%")
    print("nights", len(parts), "excluded", excluded)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "score", "freeze"])
    ap.add_argument("which", nargs="?", choices=["hmcdev", "test"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--subset", type=int)
    ap.add_argument("--flag", help="JSON of OcularFlagParams overrides (development only)")
    ap.add_argument("--tag")
    a = ap.parse_args()
    current = json.loads(json.dumps(dict(slowwave=dataclasses.asdict(sw.SlowWaveParams()),
                                         ocular_flag=dataclasses.asdict(sw.OcularFlagParams()))))
    if a.cmd == "freeze":
        g1 = json.loads((HERE / "hmc_g1_frozen.json").read_text())["params"]
        assert current["slowwave"] == g1, "G1 detector parameters must be unchanged"
        FROZEN.write_text(json.dumps(dict(frozen=True, **current), indent=1) + "\n")
        print("wrote", FROZEN)
    elif a.cmd == "fetch":
        sys.exit(0 if fetch() else 1)
    else:
        if a.which == "test":
            if a.flag or a.subset:
                sys.exit("Refused: the test set is scored once, whole, with the frozen parameters.")
            recordings("test")
            fr = json.loads(FROZEN.read_text())
            if {k: fr[k] for k in ("slowwave", "ocular_flag")} != current:
                sys.exit("Refused: code defaults differ from analysis/sleepedf_g1b_frozen.json")
        score(a.which, a.boot, a.workers, a.subset, json.loads(a.flag) if a.flag else None, a.tag)


if __name__ == "__main__":
    main()
