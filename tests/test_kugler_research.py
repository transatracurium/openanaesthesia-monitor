# SPDX-License-Identifier: GPL-3.0-or-later
"""Research-display stage (revision 3 + EMG alert): matches the frozen tested configuration."""
import inspect
import subprocess
import sys
from pathlib import Path

import numpy as np

from oam import kugler_research as kr, kugler_rev3 as k3
from oam.display import STAGE_ORD

ROOT = Path(__file__).resolve().parents[1]
FS = 128


def _eeg(seconds, rng, delta_uv=0.0, alpha_uv=0.0, emg_uv=0.0):
    t = np.arange(int(seconds * FS)) / FS
    x = 3.0 * rng.standard_normal(t.size)
    x += delta_uv * np.sin(2 * np.pi * 1.5 * t) + alpha_uv * np.sin(2 * np.pi * 10 * t)
    if emg_uv:
        from scipy import signal
        b, a = signal.butter(4, [32, 45], "bandpass", fs=FS)
        e = signal.lfilter(b, a, rng.standard_normal(t.size))
        x += emg_uv * e / e.std()
    return x


def test_rev3_copy_is_byte_identical_to_7dd67e7():
    src = subprocess.run(["git", "-C", str(ROOT), "show", "7dd67e7:oam/kugler.py"],
                         capture_output=True, text=True, check=True).stdout
    body = (ROOT / "oam" / "kugler_rev3.py").read_text().split("\n", 5)[5]
    assert body == src


def test_variant_stage_matches_analysis_script():
    sys.path.insert(0, str(ROOT / "analysis"))
    import kugler_rev3_alert_explore as ex
    assert inspect.getsource(ex.variant_stage).split('"""')[-1] == inspect.getsource(kr.variant_stage).split('"""')[-1]


def test_streaming_matches_tested_loop():
    rng = np.random.default_rng(0)
    x = np.concatenate([_eeg(60, rng, alpha_uv=8), _eeg(60, rng, delta_uv=40), _eeg(60, rng, emg_uv=6)])
    ref_st, got = k3.KuglerStager(), kr.ResearchKuglerStager()
    ref = []
    for i in range(0, x.size, 16 * FS):
        for r in ref_st.push(x[i:i + 16 * FS]):
            labs = list(ref_st._labels)
            ref.append((r.t_data_end_s, kr.variant_stage(ref_st, 0.0), labs.count("beta") / len(labs) >= 0.5))
    out = []
    for i in range(0, x.size, 16 * FS):
        out += [(r.t_data_end_s, r.stage, r.alert) for r in got.push(x[i:i + 16 * FS])]
    assert out == ref and len(out) > 100


def test_emg_raises_alert_and_never_lightens_the_stage():
    rng = np.random.default_rng(1)
    deep = _eeg(90, rng, delta_uv=40)
    base = kr.ResearchKuglerStager().push(deep)[-1]
    with_emg = kr.ResearchKuglerStager().push(deep + _eeg(90, np.random.default_rng(2), emg_uv=8) - _eeg(90, np.random.default_rng(2)))[-1]
    assert with_emg.alert
    assert with_emg.stage == kr.WITHHELD or STAGE_ORD.get(with_emg.stage, -1) >= STAGE_ORD.get(base.stage, -1)


def test_withheld_and_unknown_are_not_drawn():
    assert np.isnan(STAGE_ORD.get(kr.WITHHELD, np.nan)) and np.isnan(STAGE_ORD.get("?", np.nan))


def test_notice_states_the_failed_test():
    assert "NON-FUNCTIONAL" in kr.RESEARCH_NOTICE and "20%" in kr.RESEARCH_NOTICE
