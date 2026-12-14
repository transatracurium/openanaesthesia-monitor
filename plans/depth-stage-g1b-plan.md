# Gate G1b pre-registration: a window-level ocular flag that withholds D0–E (Sleep-EDF)

*Written 14 Dec 2026 by Claude Fable 5.2 for Dr Alice Humphreys. Committed to `main` before any Sleep-EDF file was downloaded. Implements the decision in `plans/depth-stage-decision-ocular-withhold.md` after gate G1 failed (`plans/depth-stage-g1-results-summary.md`). Exploratory method development on sleep recordings; not anaesthesia; not clinical validation.*

## 1. Question

In frontal-only mode, does a window-level "ocular activity present" flag, which replaces D0–E with "Depth withheld: eye movement", keep false deep readings in wake at or below 2% on a frontopolar channel the detector has never seen?

## 2. Fixed constraints

- EMG and eye movements are never evidence of state. The flag only withholds. **A withheld window never displays as A–B1 or B2–C.**
- No extra electrodes. The flag reads the one frontal EEG channel and nothing else.
- Nothing above 20 Hz raises or lowers a stage.
- F is not withheld. A–B1 and B2–C are not withheld.

## 3. Data

**Development: the 67 HMC development nights only** (`analysis/hmc_g1_split.json`), channel F4-M1. The 84 HMC test nights are closed and are not opened.

**Test: Sleep-EDF Expanded v1.0.0, sleep-cassette study** (Kemp et al., *IEEE Trans Biomed Eng* 2000;47:1185–94; PhysioNet, ODC-By 1.0).

- Channel **EEG Fpz-Cz**, 100 Hz, resampled to 128 Hz (`resample_poly`, 32:25). **Staging only** (Rechtschaffen & Kales hypnogram; stages 3 and 4 are pooled as "S3–S4"). The EOG channel is not read.
- **Test set: 133 recordings from 77 subjects** *(corrected from "78" on 14 Dec 2026, a miscount in the first version of this plan; the list of recordings is unchanged)* (`analysis/sleepedf_g1b_split.json`): all 153 sleep-cassette recordings in the bucket index, minus the 20 that the project examined on 13 Dec 2026 (night 1 of subjects 00–19; `docs/validation/eog_sleep_checks.md`). The sleep-telemetry study (temazepam) is not used.
- **All scored epochs are used.** These are roughly 20-hour ambulatory recordings, so most wake is daytime wake with the eyes open. Epochs scored "Movement time" or "?" are dropped.
- Source and integrity: PhysioNet's open-data bucket; each file checked against the bucket's `SHA256SUMS.txt` before use. `physionet.org` is not reachable from the build environment.
- **What had been seen when this was written:** the bucket's index of file names and sizes. No Sleep-EDF file, including `RECORDS` and `SHA256SUMS.txt`, had been downloaded in this work.
- **Lock:** `analysis/sleepedf_g1b.py` refuses to fetch or score until `analysis/sleepedf_g1b_frozen.json` exists.

**Known differences between development and test data, stated before looking:**

| | HMC (development) | Sleep-EDF (test) |
|---|---|---|
| Derivation | F4-M1, frontal to mastoid | Fpz-Cz, frontopolar to vertex |
| Recorder high-pass | 0.2 Hz | 0.5 Hz, as documented by the database |
| Wake | In bed, mostly eyes closed | Mostly ambulatory daytime wake |
| Staging | AASM | R&K |

Wave polarity and amplitude at Fpz-Cz may differ from F4-M1, and a 0.5 Hz high-pass changes the shape of a blink. A flag that leans on polarity may therefore not transfer. That is part of what this gate tests; nothing will be adjusted for it after the freeze.

## 4. What is run

- The frozen G1 chain in `oam/slowwave.py` (parameters of `analysis/hmc_g1_frozen.json`, unchanged) gives `c_any`, `c_high`, `c_E` and the raw slow stage for each 20 s window.
- **New in G1b:** an ocular flag per 20 s window, computed from the same channel. Its features and thresholds are developed on the HMC development nights and frozen before the test set is fetched. It may use the window itself and up to 60 s before it. It may not use EOG, a second channel, or activity above 20 Hz.
- **Raw state per window:** INVALID; else F is out of scope here; else, if the slow stage is D0 or deeper: WITHHELD if the flag is set, otherwise D0/D1/D2/E; else B2–C or A–B1. The flag does not alter a window that is lighter than D0.
- **B2–C** is `c_any ≥ 0.10` or theta coverage ≥ 0.30 (4–7.5 Hz envelope above 20 µV peak-to-peak) (response §2.8). The cortical-beta route (≥ 3 dB, `oam/beta.py`) is reported separately because that estimator has not been run on this montage.
- **Epoch scoring (primary):** each 30 s epoch gives three 20 s windows, at 0, 5 and 10 s. "D0 or deeper is displayed" means at least one valid window is D0–E and not WITHHELD. An epoch is valid if at least one window is valid.
- **60 s display rule (reported):** raw states every 5 s; the display takes the last 60 s (13 states). More than half INVALID gives INVALID. Otherwise, if any valid state is A–B1 or B2–C, the lightest is shown. Otherwise, if any state is WITHHELD, WITHHELD is shown. Otherwise the lightest of D0–E is shown. So a D–E reading needs 60 s without a withheld or lighter window, and a light reading is shown only when a window really was light. An epoch counts as "D0 or deeper displayed" if any display update inside it shows D0–E.

## 5. Endpoints

Scored on the 133 test recordings. Intervals are 95%, from a cluster bootstrap over nights (2,000 resamples, seed 20261214). **Decisions use the point estimates.** Whether the interval's upper limit also meets P1 is reported.

### Primary: all three must be met

| # | Endpoint | Pass |
|---|---|---|
| P1 | Of valid **W** epochs, pooled, the share in which D0 or deeper is displayed (not withheld) | **≤ 2%** |
| P2 | Of nights with at least 10 valid W epochs, the share in which more than 5% of valid W epochs display D0 or deeper | **≤ 10%** |
| P3 | The withheld state never maps to A–B1 or B2–C: unit tests of the raw mapping and of the 60 s display rule, over every combination of slow stage, light stage and flag | **100% pass** |

### Reported, not gate-deciding

| # | Endpoint |
|---|---|
| R1 | Share of S3–S4 epochs that are withheld (no window displays D0–E and at least one is WITHHELD), invalid, or display D0–E |
| R2 | B2–C rate in valid W epochs, without and with the beta route |
| R3 | P1, P2, R1 and R2 with the 60 s display rule applied |
| R4 | P1 with every W epoch in the denominator (invalid included); P1 and R1 restricted to the in-bed period (30 min before the first sleep epoch to 30 min after the last); P1 with the bootstrap clustered by subject |
| R5 | How often the flag is set, by stage; share of W epochs at D0 or deeper before withholding |
| R6 | The same figures on the HMC development nights, labelled as development |

There is no pass criterion for R1. A flag that withheld everything would pass P1 and P2 trivially, so R1 is the figure that says whether a pass is worth anything. It is a proxy only: availability during anaesthesia needs VitalDB maintenance data.

## 6. Development, freeze and audit

- Tuned on HMC development nights: the flag's features and thresholds only. The G1 detector parameters, stage boundaries, window length and the endpoints above are not changed.
- **Freeze:** flag parameters become code defaults and are written to `analysis/sleepedf_g1b_frozen.json`, committed and pushed before the first Sleep-EDF file is fetched. The commit hash is quoted in the results.
- **One scoring pass.** A software fault (crash, unreadable file, wrong unit or channel label) may be fixed and the pass repeated; any such fix is listed. No parameter or endpoint changes after the freeze.
- Recordings with a missing channel or unreadable hypnogram are excluded and listed.
- Recordings and `results/` are not committed.

## 7. After the result

- **Pass:** the withholding design goes forward to G2 planning, with R1 stated beside it. A pass here says nothing about anaesthesia, about the bilateral rule, or about the awake paralysed patient, who has no eye movements to trigger withholding (gate G3).
- **Fail:** reported as a failure. No second attempt on these 133 recordings. Next steps are the project lead's decision.
- Either way the work stops after the write-up (`docs/validation/depth_stage_g1b_sleepedf.md`, `plans/depth-stage-g1b-results-summary.md`).
