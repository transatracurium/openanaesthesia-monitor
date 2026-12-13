# OAM Alpha-1 acquisition engine + OpenIBIS (v0.2.0-alpha1)

**Research use only. Not a medical device. The OpenBCI Cyton is a non-medical research board -
do not connect it to patients outside an approved research/ethics framework.**

## What it does
`BrainFlow (Cyton) -> gap fill -> montage -> 128 Hz resample -> OpenIBIS -> SQLite + raw EDF+`

| Job | Done by (existing FOSS) | Ours |
|---|---|---|
| Cyton serial protocol, framing/resync, uV scaling | **BrainFlow** | thin `BrainFlowSource` |
| Resampling to 128 Hz | **scipy.signal.resample_poly** | block-wise streaming wrapper (`resample.py`) |
| Filters, FFT, windows | **scipy / numpy** | - |
| Raw recording | **pyEDFlib** (EDF+), numpy fallback | `storage.py` |
| Metrics/events/quality log | **sqlite3** (batched, WAL) | `storage.py` |
| OpenIBIS | - (port of Connor 2022 listing) | `openibis.py` (+ literal `openibis_reference.py`) |
| Packet loss, artefact flags, events | - | `gaps.py`, `pipeline.py` |

## Run
    pip install -r requirements.txt
    python -m pytest -q                                   # 28 tests
    python -m oam.run --board synthetic --duration 400 --out ./demo     # no hardware
    python -m oam.run --board cyton --port /dev/ttyUSB0 --out ./case001 # Cyton via BrainFlow
Default derivations: `L` = channel 0 and `R` = channel 1, each versus the board reference.
Change with `--derivation NAME:POS[:NEG]` (e.g. `L:0:2` for Fp1-F7).

## Output
`oam.db` tables: `openibis` (depth, BSR, the three components, both scores, weights, flags, `valid`),
`events` (IND/INT/INC/PIN/STIM/CLOS/EXT via `Monitor.mark_event`), `quality`, `meta`. Raw EEG in `raw.edf`
(EDF+, +/-3276.7 uV, 0.1 uV steps) or `raw_chunks/*.npy`. Every score is reproducible offline from the raw file.

## Verification status - read before relying on anything
* **Tested here (28 tests):** streaming engine == literal line-by-line port of the paper's listing (max diff ~1e-13);
  chunk-size invariance; resampler gain/phase/alias rejection; gap filling; end-to-end synthetic run with packet loss.
* **Cross-checked against the original code (12 Dec 2026):** Connor's published MATLAB listing, transcribed verbatim
  (code only; comments dropped) into `reference/connor2022/openibis.m`, was run in GNU Octave 8.4 with the signal
  package and two MATLAB-compatibility shims (`nanmean`, `trimmean`; `reference/connor2022/octave_compat/`). Driver:
  `analysis/octave_crosscheck.py`. This found one real port error: `trimmean(x,50)` rounding. MATLAB removes
  round(n/4) values from each end; the ports used floor. It matters whenever the 30 s window holds NaN rows from
  burst-suppressed epochs (not only partial windows, as previously assumed), and changed about 1 epoch in 1,000 on
  VitalDB data by up to ~9.5 points. After the fix the engine equals the Octave run to ~1e-13 (synthetic EEG; VitalDB
  case 580, volatile, 5,414 epochs; case 4685, TIVA, 11,521 epochs). Before the fix, means over nine VitalDB cases differed by at most 0.006 points.
* **Still NOT done:** a person proof-reading the `.m` transcription against the paper's Table (lines are numbered for
  this); the same run in MATLAB rather than Octave (the `trimmean` rounding rule comes from MATLAB's documentation and
  is reproduced by the shim, not by MATLAB itself); comparison with the author's own outputs. Synthetic EEG is not
  calibrated physiology (absolute scores on it mean nothing).
* **Untested here:** `BrainFlowSource` (BrainFlow not installable in the sandbox), `EdfRecorder` (pyEDFlib likewise;
  its round-trip test auto-runs when installed). Cyton+Daisy runs at 125 Hz and its packet counter may not step by 1 -
  gap filling then disables itself with a warning.
* **OpenBSR (13 Dec 2026):** `oam/openbsr.py` equals Connor's `openBSR.m` (reference/connor2022/, run in Octave)
  exactly on synthetic data and six VitalDB cases. It is the BSR the monitor reports; OpenIBIS-R still uses its own
  simplified BSR internally, as the published openibis does.
* **Permission:** Connor (email, 12 Dec 2026): openibis has no code licence; as published literature it may be used,
  modified and translated for academic purposes with appropriate citation.
* **Behaviour worth knowing:** MATLAB `min/max` ignore NaN, so when every epoch in the 30 s window is burst-suppressed
  the EEG score collapses to 0 and the output equals the BSR score x BSR weight - reproduced deliberately.

## Provisional OAM policies (not from the paper; for the Algorithm Governance Board)
Warm-up 120 s invalid; packet loss invalid 5 s (<=0.1 s lost) or 65 s; amplitude >500 uV or flat chunk invalid 6 s.
openibis does no artefact rejection; mains (50 Hz) lies outside its 0.5-47 Hz band but EMG/diathermy are unaddressed.
Frontal montage matters: BIS uses a specific frontal strip; Cyton derivations are your choice and shift the numbers.
