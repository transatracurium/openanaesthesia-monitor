# SPDX-License-Identifier: GPL-3.0-or-later
import numpy as np
import pytest

from oam import r2a


def test_layout_matches_connor_table3(tmp_path):
    # Hand-built file: channel 1 = 0, 1, 2; channel 2 = -1, -2, -3 (counts), interleaved.
    p = tmp_path / "x.r2a"
    np.array([0, -1, 1, -2, 2, -3], dtype="<i2").tofile(p)
    c = r2a.read_r2a(p, counts=True)
    assert c.shape == (3, 2)
    assert c[:, 0].tolist() == [0, 1, 2] and c[:, 1].tolist() == [-1, -2, -3]
    uv = r2a.read_r2a(p)
    assert uv[2, 0] == pytest.approx(2 * 1675.42688 / 32767)


def test_round_trip_within_half_count(tmp_path):
    rng = np.random.default_rng(0)
    eeg = rng.normal(0, 30, size=(128 * 60, 2))
    p = tmp_path / "rt.r2a"
    assert r2a.write_r2a(p, eeg) == 0
    back = r2a.read_r2a(p)
    assert back.shape == eeg.shape
    assert np.max(np.abs(back - eeg)) <= r2a.UV_PER_COUNT / 2 + 1e-12


def test_clipping_counted(tmp_path):
    eeg = np.array([[0.0, 0.0], [5000.0, -5000.0]])
    p = tmp_path / "clip.r2a"
    assert r2a.write_r2a(p, eeg) == 2
    back = r2a.read_r2a(p, counts=True)
    assert back[1].tolist() == [32767, -32768]


def test_nan_refused():
    with pytest.raises(ValueError):
        r2a.to_counts(np.array([[0.0, np.nan]]))


def test_partial_frame_and_odd_bytes(tmp_path):
    p = tmp_path / "partial.r2a"
    np.array([1, 2, 3], dtype="<i2").tofile(p)        # one whole frame plus half a frame
    assert r2a.read_r2a(p, counts=True).shape == (1, 2)
    q = tmp_path / "odd.r2a"
    q.write_bytes(b"\x00\x01\x02")
    with pytest.raises(ValueError):
        r2a.read_r2a(q)
