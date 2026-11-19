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
* **NOT done:** no comparison with the author's own MATLAB output or with real BIS values. Both ports were written by
  the same reader of the listing, so agreement between them does not rule out a shared misreading. Synthetic EEG is
  not calibrated physiology (absolute scores on it mean nothing). Octave was unavailable to run the original code.
* **Untested here:** `BrainFlowSource` (BrainFlow not installable in the sandbox), `EdfRecorder` (pyEDFlib likewise;
  its round-trip test auto-runs when installed). Cyton+Daisy runs at 125 Hz and its packet counter may not step by 1 -
  gap filling then disables itself with a warning.
* **To confirm against the paper's published code:** (1) MATLAB `trimmean(x,50)` rounding when 25 % of n is not an integer
  (floor used; affects only partial 30 s windows); (2) licence/permission to redistribute a port of the listing.
* **Behaviour worth knowing:** MATLAB `min/max` ignore NaN, so when every epoch in the 30 s window is burst-suppressed
  the EEG score collapses to 0 and the output equals the BSR score x BSR weight - reproduced deliberately.

## Provisional OAM policies (not from the paper; for the Algorithm Governance Board)
Warm-up 120 s invalid; packet loss invalid 5 s (<=0.1 s lost) or 65 s; amplitude >500 uV or flat chunk invalid 6 s.
openibis does no artefact rejection; mains (50 Hz) lies outside its 0.5-47 Hz band but EMG/diathermy are unaddressed.
Frontal montage matters: BIS uses a specific frontal strip; Cyton derivations are your choice and shift the numbers.
