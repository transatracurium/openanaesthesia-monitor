# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Alice Humphreys and OpenAnaesthesia Monitor contributors
"""OAM's own OpenIBIS-R for the 12 Connor-comparison cases, frozen before files are sent.

Computes the OpenIBIS-R series exactly as oam/vitaldb_compare.openibis_on_segments does
(no pairing with BIS, no summary statistics: nothing is looked at) and writes one CSV,
results/connor/oam_openibis.csv (git-ignored; derived from VitalDB, CC BY 4.0), with a fixed
number format so the file is reproducible. Prints its SHA-256 for the pre-registration.

    python analysis/connor_oam_outputs.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oam import vitaldb_client as vc, vitaldb_compare as cmp  # noqa: E402

OUT = ROOT / "results" / "connor"


def main():
    draw = json.loads((OUT / "draw.json").read_text())
    cases = sorted(draw["accepted"]["TIVA"] + draw["accepted"]["volatile"])
    cl = vc.VitalDBClient()
    lines = ["case,t_s,openibis,valid,bsr"]
    files = {}
    for cid in cases:
        bc = cl.load_bis(cid)
        files[cid] = bc.sha256
        t, d, v, bsr, _ = cmp.openibis_on_segments(bc.eeg[cmp.EEG_TRACK], bc.fs)
        for a, b, c, e in zip(t, d, v, bsr):
            lines.append(f"{cid},{a:.3f},{b:.4f},{int(bool(c))},{e:.4f}")
        print(cid, len(t), flush=True)
    f = OUT / "oam_openibis.csv"
    f.write_text("\n".join(lines) + "\n")
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    (OUT / "oam_openibis.sha256").write_text(f"{h}  oam_openibis.csv\n")
    print("vital file SHA-256:", json.dumps(files))
    print("oam_openibis.csv SHA-256:", h)


if __name__ == "__main__":
    main()
