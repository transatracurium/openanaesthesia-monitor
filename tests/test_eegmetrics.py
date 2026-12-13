# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""Spectral measures, SQI and the OAM Kugler-type stage, checked on signals with known answers."""
import numpy as np
import pytest

from oam import eegmetrics as em, kugler as kg

FS = 128
T = np.arange(0, 60, 1 / FS)


def sine(f, amp_uv, t=T):
    return amp_uv * np.sin(2 * np.pi * f * t)


def run(x, **kw):
    return em.EegMetrics(**kw).push(x)


def test_band_power_of_a_sine_matches_its_variance():
    # a 10 uV-amplitude 10 Hz sine has power 50 uV^2, all in alpha
    r = run(sine(10, 10) + 0.01 * np.random.default_rng(0).normal(size=T.size))[-1]
    assert 10 ** (r.abs_db["alpha"] / 10) == pytest.approx(50, rel=0.02)
    assert r.rel_pct["alpha"] > 99
    assert r.adr > 100


def test_sef_of_two_sines():
    # equal power at 5 and 20 Hz: half the power is at 5 Hz, so SEF90/95 lie at the 20 Hz peak
    x = sine(5, 10) + sine(20, 10)
    r = run(x)[-1]
    assert 19.5 < r.sef90 <= 20.5 and 19.5 < r.sef95 <= 20.5
    # all power at 6 Hz -> both edges at about 6 Hz
    r = run(sine(6, 10))[-1]
    assert 5.5 < r.sef95 < 6.5


def test_sef_nan_for_isoelectric():
    r = run(0.01 * np.random.default_rng(1).normal(size=T.size))[-1]
    assert np.isnan(r.sef95)


def test_slow_band_needs_and_uses_long_window():
    r = run(sine(0.5, 30))[-1]
    assert r.rel_pct["slow"] > 95


def test_outputs_every_half_second_after_8_s():
    out = run(np.zeros(FS * 10) + sine(10, 10, np.arange(0, 10, 1 / FS)))
    assert len(out) == 5 and out[0].t_data_end_s == 8.0 and out[1].t_data_end_s == 8.5


def test_sqi_flags_and_recovery():
    rng = np.random.default_rng(2)
    x = sine(10, 20) + rng.normal(0, 5, T.size)
    x[30 * FS:31 * FS] = 900                      # 1 s clipping
    m = em.EegMetrics()
    out = m.push(x)
    clip = [r for r in out if r.flags["clip"]]
    assert 2 <= len(clip) <= 4 and not clip[0].valid
    assert out[-1].sqi < 100 and out[-1].sqi > 90
    # flat line
    out = em.EegMetrics().push(np.zeros(FS * 20))
    assert out[-1].flags["flat"] and out[-1].sqi == 0
    # mains
    out = em.EegMetrics().push(sine(10, 5) + sine(50, 30))
    assert out[-1].flags["mains"]


def test_sqi_gap_emg_and_impedance():
    x = sine(10, 20) + np.random.default_rng(3).normal(0, 5, T.size)
    m = em.EegMetrics()
    m.push(x[:FS * 20])
    m.mark_gap(2.0)
    out = m.push(x[FS * 20:])
    assert any(r.flags["gap"] for r in out)
    m = em.EegMetrics()
    m.set_emg(30.0)
    assert m.push(x)[-1].flags["emg"]
    m = em.EegMetrics()
    assert m.push(x)[-1].sqi == 100 and not m.push(x)[-1].impedance_known
    m.set_impedance(50.0)
    r = m.push(x)[-1]
    assert r.sqi == pytest.approx(50) and r.impedance_known and r.impedance_kohm == 50
    m.set_impedance(500.0)
    assert m.push(x)[-1].sqi == 0


def test_emg_meter():
    fs = 250
    t = np.arange(0, 5, 1 / fs)
    e = em.EmgMeter(fs)
    out = e.push(10 * np.sin(2 * np.pi * 90 * t))           # 50 uV^2 at 90 Hz
    assert 10 ** (out[-1][1] / 10) == pytest.approx(50, rel=0.05)
    assert em.EmgMeter(128).push(np.ones(500)) == []         # too slow a sample rate


def test_row_has_every_column():
    r = run(sine(10, 10))[-1].row()
    assert list(r) == em.ROW_COLS and all(isinstance(v, float) or isinstance(v, int) for v in r.values())


# --- OAM Kugler-type stage ---------------------------------------------------------------
def stage_of(x, bsr=0.0):
    s = kg.KuglerStager()
    s.set_bsr(bsr)
    out = s.push(x)
    assert out[-1].valid
    return out[-1]


def test_kugler_textbook_patterns():
    # stage definitions from Kugler's comparative table (Abb. 42); see oam/kugler.py
    rng = np.random.default_rng(4)
    noise = rng.normal(0, 1, T.size)
    assert stage_of(sine(10, 30) + noise).stage == "A0"           # 10 Hz alpha
    assert stage_of(sine(8, 30) + noise).stage == "A2"            # slow alpha (A2, not A1)
    assert stage_of(sine(6, 20) + noise).stage == "C2"            # continuous high theta
    assert stage_of(sine(6, 6) + noise).stage == "B1"             # medium theta (rms 4 uV)
    assert stage_of(sine(6, 6) + sine(13, 6) + noise).stage == "B2"   # medium theta + spindles
    assert stage_of(sine(6, 3.5) + noise).stage == "B1"           # low theta alone
    low_theta_occasional_alpha = sine(6, 3.5) + noise
    burst = (T % 20) < 1
    low_theta_occasional_alpha[burst] += sine(10, 12, T[burst])
    assert stage_of(low_theta_occasional_alpha).stage == "B0"
    assert stage_of(sine(1.5, 60) + sine(10, 12) + noise).stage == "E"   # continuous delta + anaesthetic alpha
    assert stage_of(sine(1.5, 60) + noise, bsr=20).stage == "F"   # burst suppression
    assert "A1" not in {stage_of(sine(f, 30) + noise).stage for f in (8, 9, 10, 11, 12)}
    low = kg.KuglerStager().push(0.5 * noise)[-1]                  # low voltage, not burst suppression
    assert low.stage == "?"


def test_kugler_delta_without_cortical_anaesthetic_signature_is_not_deep():
    # revision 4: slow waves alone are not taken as depth; an anaesthetic-type alpha peak is needed
    x = sine(1.5, 60) + np.random.default_rng(4).normal(0, 1, T.size)
    assert stage_of(x).stage not in ("D0", "D1", "D2", "E")


def _emg(n, rms_uv, seed):
    """Synthetic surface EMG: broadband noise above 20 Hz (to the 64 Hz Nyquist)."""
    from scipy import signal
    b, a = signal.butter(4, 20, "highpass", fs=FS)
    e = signal.lfilter(b, a, np.random.default_rng(seed).normal(0, 1, n))
    return e * rms_uv / np.std(e)


def test_kugler_stage_is_invariant_to_emg():
    # revision 4 principle: muscle activity is never evidence of conscious state. Adding EMG at
    # awake levels (or more) to any pattern must not change the stage.
    rng = np.random.default_rng(11)
    noise = rng.normal(0, 1, T.size)
    patterns = {
        "anaesthetic": sine(1.0, 50) + sine(10, 12) + noise,
        "alpha": sine(10, 30) + noise,
        "theta": sine(6, 20) + noise,
        "quiet awake, paralysed": rng.normal(0, 3, T.size),
    }
    for name, x in patterns.items():
        base = [r.stage for r in kg.KuglerStager().push(x)]
        for rms in (2.0, 5.0, 10.0):
            with_emg = [r.stage for r in kg.KuglerStager().push(x + _emg(T.size, rms, 3))]
            same = np.mean([a == b for a, b in zip(base, with_emg)])
            assert same >= 0.95, (name, rms, same)


def test_kugler_ocular_artefact_is_removed_not_read_as_depth():
    # isolated eye-movement deflections on a quiet background: removed as artefact; never deep
    rng = np.random.default_rng(9)
    x = rng.normal(0, 1.5, T.size)
    for t0 in np.arange(1.0, T[-1] - 1, 3.7):
        k = (T >= t0) & (T < t0 + 0.6)
        x[k] += 120 * np.sin(np.pi * (T[k] - t0) / 0.6)
    out = kg.KuglerStager().push(x)
    assert out[-1].fractions["artefact"] > 0.5 and not out[-1].valid     # too little clean EEG
    assert not any(r.valid and r.stage in ("D0", "D1", "D2", "E") for r in out)


def test_kugler_delta_fraction_sets_d_substage():
    rng = np.random.default_rng(5)
    # delta and high theta waxing and waning in turn (10 s cycle), with anaesthetic alpha
    env = 0.5 + 0.5 * np.cos(2 * np.pi * T / 10)
    x = (20 * env * np.sin(2 * np.pi * 1.5 * T) + 20 * (1 - env) * np.sin(2 * np.pi * 6 * T)
         + sine(10, 15) + rng.normal(0, 1, T.size))
    r = stage_of(x)
    assert r.stage in ("D1", "D2") and 0.3 <= r.fractions["delta"] < 0.6


def test_kugler_alpha_with_delta_is_not_awake():
    # propofol-like: frontal alpha riding on high-amplitude slow waves
    x = sine(10, 15) + sine(1.0, 60) + np.random.default_rng(6).normal(0, 1, T.size)
    assert stage_of(x).stage in ("D2", "E")


def test_chunk_size_invariance():
    rng = np.random.default_rng(7)
    x = sine(10, 20) + sine(1.5, 40) + rng.normal(0, 5, T.size)
    whole_m = [r.row() for r in em.EegMetrics().push(x)]
    whole_k = [(r.stage, r.t_data_end_s) for r in kg.KuglerStager().push(x)]
    m, k, rows, ks, i = em.EegMetrics(), kg.KuglerStager(), [], [], 0
    while i < x.size:
        n = int(rng.integers(1, 400))
        rows += [r.row() for r in m.push(x[i:i + n])]
        ks += [(r.stage, r.t_data_end_s) for r in k.push(x[i:i + n])]
        i += n
    assert ks == whole_k
    assert len(rows) == len(whole_m)
    for a, b in zip(rows, whole_m):
        for c in a:
            assert a[c] == pytest.approx(b[c], nan_ok=True, abs=1e-9)
    e1 = em.EmgMeter(250).push(np.sin(np.arange(2500) * 2.3))
    e, e2, i = em.EmgMeter(250), [], 0
    y = np.sin(np.arange(2500) * 2.3)
    while i < y.size:
        n = int(rng.integers(1, 300))
        e2 += e.push(y[i:i + n])
        i += n
    assert [round(a[1], 9) for a in e1] == [round(a[1], 9) for a in e2]


def test_kugler_enabled_by_default_with_holds():
    # primary output: valid by default once the 30 s window is full
    out = kg.KuglerStager().push(sine(10, 30))
    assert out[-1].stage == "A0" and out[-1].valid
    assert not out[0].valid                                         # window still filling
    assert not any(r.valid for r in kg.KuglerStager(enabled=False).push(sine(10, 30)))
    k = kg.KuglerStager()
    k.push(sine(10, 30)[:FS * 40])
    k.invalidate(5.0)                       # artefact: held until it has left the 30 s window
    out = k.push(sine(10, 30)[FS * 40:])
    assert not any(r.valid for r in out if r.t_data_end_s <= 70.0)
    assert all(r.valid for r in out if r.t_data_end_s > 70.0)
