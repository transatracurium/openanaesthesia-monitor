# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""
vitaldb_client.py - download, cache and read cases from the VitalDB open dataset.

DATA SOURCE AND LICENCE
    VitalDB: Lee HC, Park Y, Yoon SB, Yang SM, Park D, Jung CW. VitalDB, a high-fidelity
    multi-parameter vital signs database in surgical patients. Sci Data 2022;9:279.
    doi:10.1038/s41597-022-01411-5. Data from https://vitaldb.net, released under
    CC BY 4.0: anything we publish that uses it must credit VitalDB, link the licence
    and say what we changed. Users must not try to re-identify anyone in the data.
    The downloaded data are not part of this repository and must not be committed.

WHAT THIS MODULE DOES
    * Catalogue: fetches the open dataset's case table (/cases) and track index (/trks)
      from https://api.vitaldb.net (gzip CSV) and caches them locally.
    * find_cases(): case IDs that have every requested track.
    * Case files: downloads each case's packed .vital file from the versioned open-dataset
      path (/<DATASET_VERSION>/<caseid>.vital), caches it with a SHA-256, and reads the
      requested tracks with the official `vitaldb` package (MIT licence).
    * load_bis(): the BIS raw EEG at its native 128 Hz plus the monitor's numeric tracks
      (BIS, SQI, SR, EMG, SEF) as (time, value) pairs on the same clock.

    The official package marks the per-track CSV endpoint (/<tid>) as deprecated and
    notes it "could be shifted by a per-case constant relative to the recording", so this
    module reads the .vital file instead, where all tracks share one timeline.

COMMAND LINE
    python -m oam.vitaldb_client find  --require BIS/EEG1_WAV,BIS/BIS --limit 20
    python -m oam.vitaldb_client fetch 1 2 3
    python -m oam.vitaldb_client info  1
    Cache directory: --cache, else $OAM_VITALDB_CACHE, else ~/.cache/oam/vitaldb.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import shutil
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

API_URL = "https://api.vitaldb.net"
DATASET_VERSION = "1.0.1"          # as used by the official vitaldb package v1.7.2
USER_AGENT = "OpenAnaesthesiaMonitor/vitaldb_client"

EEG_TRACKS = ("BIS/EEG1_WAV", "BIS/EEG2_WAV")
BIS_NUMERIC_TRACKS = ("BIS/BIS", "BIS/SQI", "BIS/SR", "BIS/EMG", "BIS/SEF")
BIS_REQUIRED = ("BIS/EEG1_WAV", "BIS/BIS", "BIS/SQI")
EXPECTED_EEG_FS = 128.0

ATTRIBUTION = (
    "Data: VitalDB open dataset (Lee HC et al., Sci Data 2022;9:279, "
    "doi:10.1038/s41597-022-01411-5), https://vitaldb.net, licensed CC BY 4.0 "
    "(https://creativecommons.org/licenses/by/4.0/). Processed by OpenAnaesthesia Monitor."
)


def default_cache_dir() -> Path:
    env = os.environ.get("OAM_VITALDB_CACHE")
    return Path(env) if env else Path.home() / ".cache" / "oam" / "vitaldb"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _http_get(url: str, dest: Path, retries: int = 3, timeout: float = 120.0) -> None:
    """Download url to dest atomically (via a .part file), with simple retries."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r, open(part, "wb") as f:
                shutil.copyfileobj(r, f)
            part.replace(dest)
            return
        except Exception as e:          # network errors are reported after retries
            last = e
            time.sleep(2 ** attempt)
    if part.exists():
        part.unlink()
    raise ConnectionError(f"could not download {url}: {last}")


def _read_csv_maybe_gzip(path: Path) -> list[dict]:
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


@dataclass
class NumericTrack:
    name: str
    unit: str
    t: np.ndarray          # seconds from the start of the case file
    v: np.ndarray


@dataclass
class BisCase:
    caseid: int | None
    source: str                         # file path read
    sha256: str
    fs: float                           # EEG sample rate (128 Hz expected)
    eeg: dict[str, np.ndarray]          # track name -> samples (uV), NaN where missing
    eeg_unit: dict[str, str]
    numeric: dict[str, NumericTrack] = field(default_factory=dict)
    duration_s: float = 0.0

    def summary(self) -> dict:
        out = dict(caseid=self.caseid, sha256=self.sha256, fs=self.fs,
                   duration_s=round(self.duration_s, 1))
        for k, x in self.eeg.items():
            out[k] = dict(unit=self.eeg_unit[k], n=int(x.size),
                          missing_fraction=float(np.mean(~np.isfinite(x))) if x.size else 1.0)
        for k, tr in self.numeric.items():
            out[k] = dict(unit=tr.unit, n=int(tr.t.size))
        return out


class VitalDBClient:
    """Cached access to the VitalDB open dataset. Network use only when a file is missing."""

    def __init__(self, cache_dir: str | Path | None = None, api_url: str = API_URL,
                 dataset_version: str = DATASET_VERSION, offline: bool = False):
        self.cache = Path(cache_dir) if cache_dir else default_cache_dir()
        self.api_url = api_url.rstrip("/")
        self.version = dataset_version
        self.offline = offline
        self._trks = None
        self._cases = None

    # -- catalogue ---------------------------------------------------------------
    def _catalogue_file(self, name: str) -> Path:
        p = self.cache / f"{name}.csv.gz"
        if not p.exists():
            if self.offline:
                raise FileNotFoundError(f"{p} not cached and offline=True")
            _http_get(f"{self.api_url}/{name}", p)
        return p

    def tracks(self) -> list[dict]:
        """Track index rows: caseid, tname, tid."""
        if self._trks is None:
            self._trks = _read_csv_maybe_gzip(self._catalogue_file("trks"))
        return self._trks

    def cases(self) -> list[dict]:
        """Clinical information rows (one per case; times in seconds from case start)."""
        if self._cases is None:
            self._cases = _read_csv_maybe_gzip(self._catalogue_file("cases"))
        return self._cases

    def case_info(self, caseid: int) -> dict | None:
        for row in self.cases():
            if int(row["caseid"]) == int(caseid):
                return row
        return None

    def find_cases(self, required=BIS_REQUIRED) -> list[int]:
        """Sorted case IDs that have every track in `required` (exact device/track names)."""
        req = list(required)
        have: dict[int, set] = {}
        for row in self.tracks():
            have.setdefault(int(row["caseid"]), set()).add(row["tname"])
        return sorted(c for c, names in have.items() if all(r in names for r in req))

    # -- case files ----------------------------------------------------------------
    def case_path(self, caseid: int) -> Path:
        return self.cache / self.version / f"{int(caseid)}.vital"

    def fetch_case(self, caseid: int) -> Path:
        """Return the local path of a case's .vital file, downloading it if needed.
        The SHA-256 of each file is recorded in <cache>/<version>/checksums.json."""
        p = self.case_path(caseid)
        if not p.exists():
            if self.offline:
                raise FileNotFoundError(f"{p} not cached and offline=True")
            _http_get(f"{self.api_url}/{self.version}/{int(caseid)}.vital", p)
        sums_path = p.parent / "checksums.json"
        sums = json.loads(sums_path.read_text()) if sums_path.exists() else {}
        if p.name not in sums:
            sums[p.name] = _sha256(p)
            sums_path.write_text(json.dumps(sums, indent=1, sort_keys=True))
        return p

    def load_bis(self, caseid: int, eeg_tracks=EEG_TRACKS,
                 numeric_tracks=BIS_NUMERIC_TRACKS) -> BisCase:
        return load_bis_file(self.fetch_case(caseid), caseid=caseid,
                             eeg_tracks=eeg_tracks, numeric_tracks=numeric_tracks)


def load_bis_file(path: str | Path, caseid: int | None = None, eeg_tracks=EEG_TRACKS,
                  numeric_tracks=BIS_NUMERIC_TRACKS) -> BisCase:
    """Read BIS raw EEG (native rate, no resampling) and numeric tracks from a .vital file."""
    try:
        import vitaldb
    except ImportError as e:                      # pragma: no cover
        raise ImportError("reading .vital files needs the 'vitaldb' package "
                          "(pip install vitaldb)") from e
    path = Path(path)
    names = list(eeg_tracks) + list(numeric_tracks)
    vf = vitaldb.VitalFile(str(path), names)
    t0 = vf.dtstart
    eeg, units, fs = {}, {}, None
    for name in eeg_tracks:
        trk = vf.find_track(name)
        if trk is None:
            continue
        if fs is None:
            fs = float(trk.srate)
        elif float(trk.srate) != fs:
            raise ValueError(f"EEG tracks have different sample rates ({fs}, {trk.srate})")
        x = np.asarray(vf.get_track_samples(name, 1.0 / trk.srate), dtype=float)
        eeg[name], units[name] = x, trk.unit
    numeric = {}
    for name in numeric_tracks:
        trk = vf.find_track(name)
        if trk is None or not trk.recs:
            continue
        t = np.array([r["dt"] - t0 for r in trk.recs], float)
        v = np.array([float(r["val"]) for r in trk.recs], float)
        order = np.argsort(t, kind="stable")
        numeric[name] = NumericTrack(name, trk.unit, t[order], v[order])
    return BisCase(caseid=caseid, source=str(path), sha256=_sha256(path),
                   fs=fs or float("nan"), eeg=eeg, eeg_unit=units, numeric=numeric,
                   duration_s=float(vf.dtend - vf.dtstart))


# -- command line -------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m oam.vitaldb_client",
                                 description="VitalDB open dataset: find, download and inspect cases.")
    ap.add_argument("--cache", help="cache directory (default $OAM_VITALDB_CACHE or ~/.cache/oam/vitaldb)")
    ap.add_argument("--offline", action="store_true", help="never use the network")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="list case IDs that have all the required tracks")
    f.add_argument("--require", default=",".join(BIS_REQUIRED))
    f.add_argument("--limit", type=int, default=0)
    g = sub.add_parser("fetch", help="download case .vital files into the cache")
    g.add_argument("caseids", nargs="+", type=int)
    i = sub.add_parser("info", help="summarise the BIS tracks of cached/downloaded cases")
    i.add_argument("caseids", nargs="+", type=int)
    a = ap.parse_args(argv)

    cl = VitalDBClient(a.cache, offline=a.offline)
    if a.cmd == "find":
        ids = cl.find_cases([s.strip() for s in a.require.split(",") if s.strip()])
        print(f"{len(ids)} cases", file=sys.stderr)
        print("\n".join(map(str, ids[:a.limit] if a.limit else ids)))
    elif a.cmd == "fetch":
        for c in a.caseids:
            print(cl.fetch_case(c))
    elif a.cmd == "info":
        for c in a.caseids:
            print(json.dumps(cl.load_bis(c).summary(), indent=1))
    print(ATTRIBUTION, file=sys.stderr)


if __name__ == "__main__":
    main()
