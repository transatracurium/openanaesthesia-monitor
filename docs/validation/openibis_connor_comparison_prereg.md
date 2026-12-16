# Pre-registration: OpenIBIS-R, Connor's ibis and the BIS engine on fresh VitalDB cases

*Written and committed 15 Dec 2026, **before** any case was drawn. Exploratory mechanism check, not a validation; no statistician review. Any deviation will be reported as a deviation. Project lead: Dr Alice Humphreys. External analyst: Dr Christopher Connor (Brigham and Women's Hospital), who has agreed to run the cases through his own code (email, 15 Dec 2026). OAM does not receive ibis or any BIS-derived code.*

## Question

On VitalDB, OpenIBIS-R reads a median 7.3 points higher than the recorded BIS under propofol TIVA than under volatile anaesthesia (`vitaldb_prereg_agent_offset.md`; 95% CI 3.4 to 12.0). **Is that offset specific to openibis, or is it shared by implementations closer to the BIS engine?**

- If **ibis** (Connor's engine-mimicking reimplementation, r = 0.997 against the emulated A-2000) and/or the **emulated A-2000 engine** agree with the recorded BIS under both agents, the offset comes from parts of the engine that openibis leaves out.
- If they show the same offset as OpenIBIS-R, it lies between the A-2000-era engine and the BIS monitor that recorded VitalDB (a later engine version, the BIS module, or VitalDB's recording), not in openibis.

**Mechanism to examine (exploratory).** Connor and Schuller (Anesthesiology 2026;145:248–51) report that the BIS engine switches to a calculation reading 10–20 points lower after 210 s without large transient deflections. If openibis does not reproduce this switch, it would read higher whenever the engine is in its lower mode. This hypothesis was formed after the agent offset was found, from a published description, and is not tested on any VitalDB data before this plan.

## Sample

1. **Eligible:** VitalDB cases whose track index lists `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI` (`vitaldb_client.BIS_REQUIRED`).
2. **Excluded (already used by OAM):** the 15 cases of the first exploratory run (`default_rng(2026)`, n = 15, as drawn by `oam/vitaldb_compare.py`); the 30 cases of the agent-offset pre-registration (`default_rng(2027)`); the 106 cases in `analysis/vitaldb_dev_cases.json` (`brief_46` and `rng2028_60`); every `.vital` file in the local VitalDB cache at the time of the draw; and any case number cited in `docs/validation/`. Over-exclusion is deliberate.
3. **Order:** `numpy.random.default_rng(2029).permutation(sorted(eligible))`.
4. **Walk the order** and, for each case, using **only** the drug tracks, SQI and the presence of EEG and BIS (never the BIS values, OpenIBIS-R or any index):
   - skip it if `BIS/EEG1_WAV` cannot be read, or there are fewer than 60 minutes during which EEG is present, recorded BIS is present and SQI ≥ 50 ("usable time");
   - classify the agent over usable time with the existing rule (`analysis/vitaldb_offset_explore.classify`): **volatile** if Primus MAC ≥ 0.3 for more than half; **TIVA** if Orchestra PPF20_CE > 1 µg/ml for more than half and MAC < 0.3 for more than half; otherwise **mixed/unclear** (skipped);
   - accept until there are **6 TIVA and 6 volatile** cases. Once one class is full, further cases of that class are skipped.
5. Every case walked, accepted or skipped, is listed with the reason under "Draw" below. This classification is used for the analysis (a small change from the earlier plan, which classified over OpenIBIS-R/BIS paired time; made so that the draw never computes an index).

## Files sent to Connor

- For each accepted case: both BIS EEG channels (`BIS/EEG1_WAV`, and `BIS/EEG2_WAV` where present) at VitalDB's native 128 Hz, in the `.r2a` layout he specifies (header, scaling and sample rate to be confirmed with him; no resampling unless he asks), plus a separate CSV of the recorded BIS, SQI and SR with times on the same clock. Identified only by VitalDB case number, with VitalDB attribution (CC BY 4.0).
- **Before** any file is sent, OAM computes its own OpenIBIS-R for every accepted case (`oam/vitaldb_compare.py` at the commit that records the draw) and commits the **SHA-256 of that output file** to this document. The output file itself stays in `results/` (git-ignored).
- Connor is asked, if convenient, to run **openibis, ibis, ezibis and the emulated A-2000 engine**, and to report for ibis or the emulator the mode-selection state (or time since the last detected transient) over time. Whatever he can run is used; nothing is required of him.

## Outcomes and pairing

Per case and per algorithm X: the mean of (X − recorded BIS) over paired values with SQI ≥ 50, paired as in `oam/vitaldb_compare.py` (nearest value within its tolerance). The **agent offset** for X is the median over TIVA cases minus the median over volatile cases, with a 95% bootstrap CI (5,000 resamples of cases within each agent group, seed 0).

## Questions and decision rules

Six cases per group can detect only large effects. These are decision rules for interpretation, not significance tests.

- **Q0 (implementation check).** OAM's OpenIBIS-R against Connor's openibis on the same files: expected to agree, as `analysis/octave_crosscheck.py` did. Agreement: at least 95% of paired values within ±1 point. Failure means the files or pairing differ, and Q1–Q3 are interpreted only after that is explained.
- **Q1 (primary).** Is the TIVA–volatile offset reproduced?
  - OpenIBIS-R's agent offset on these 12 cases is reported first. If it is below 3 points, the earlier finding did not reproduce here, and Q1 is reported as uninformative.
  - Otherwise, for ibis (or, if ibis is not run, the emulated engine): **offset specific to openibis** if its agent offset is below 2.5 points **and** at least 4 points smaller than OpenIBIS-R's; **offset shared** if its agent offset is at least 5 points; **inconclusive** otherwise.
- **Q2 (secondary).** Agreement with the recorded BIS by agent for each algorithm: bias and 95% limits of agreement (repeated measures, case as the unit), descriptive.
- **Q3 (exploratory; Connor and Schuller 2026).** If mode-selection state is available: within TIVA cases, is (openibis − ibis or engine) larger while the engine is in its lower mode than in its higher mode? Reported descriptively with per-case medians. Also descriptive: the same comparison in volatile cases, and the proportion of time each agent spends in the lower mode.

## What would count against the hypotheses

Q1 "shared" means openibis's omissions do not explain the offset. Q3 showing no difference between modes means the 210 s switch does not explain it. Both will be reported as plainly as positive results.

## Limits

12 cases; one dataset; VitalDB's 128 Hz BIS recordings have reduced bandwidth (Schuller et al., J Clin Monit Comput 2022;36:675–85), which affects every algorithm equally here but limits comparison with Connor's own reference recordings; the recorded BIS is from a later engine than the A-2000 Connor emulates.

## Draw

Run 15 Dec 2026 at commit `5e60a12` (`python analysis/connor_draw.py`). Eligible 5867; excluded as already used 106; pool 5761; walked 21 in `default_rng(2029)` order.

| Order | Case | Result | Agent or reason | Usable time (min) |
|---|---|---|---|---|
| 1 | 2591 | accepted | TIVA | 165 |
| 2 | 2621 | accepted | TIVA | 202 |
| 3 | 851 | accepted | volatile | 221 |
| 4 | 13 | accepted | TIVA | 132 |
| 5 | 3089 | accepted | TIVA | 282 |
| 6 | 2103 | accepted | TIVA | 89 |
| 7 | 3465 | accepted | volatile | 66 |
| 8 | 2551 | accepted | TIVA | 215 |
| 9 | 5231 | skipped | TIVA already full | 78 |
| 10 | 88 | skipped | TIVA already full | 121 |
| 11 | 739 | accepted | volatile | 154 |
| 12 | 5653 | skipped | TIVA already full | 64 |
| 13 | 2858 | skipped | TIVA already full | 304 |
| 14 | 1907 | accepted | volatile | 123 |
| 15 | 3780 | skipped | TIVA already full | 269 |
| 16 | 3803 | skipped | TIVA already full | 161 |
| 17 | 2526 | skipped | no BIS/EEG1_WAV in file | – |
| 18 | 5807 | skipped | no BIS/EEG1_WAV in file | – |
| 19 | 5157 | accepted | volatile | 103 |
| 20 | 1658 | skipped | TIVA already full | 157 |
| 21 | 4425 | accepted | volatile | 138 |

**Accepted.** TIVA: 13, 2103, 2551, 2591, 2621, 3089. Volatile: 739, 851, 1907, 3465, 4425, 5157. All 12 have both EEG channels.

Deviation: the first run of the script crashed while printing this table, after the draw had been saved; the printing bug was fixed and the table regenerated from the saved record. The draw itself is unchanged. No mixed/unclear case was met before both groups filled.

## OAM outputs frozen before sending (15 Dec 2026)

`python analysis/connor_oam_outputs.py`: OpenIBIS-R series for the 12 cases (case, time, value, valid flag, BSR), computed without pairing to BIS or any summary. Nothing in it has been looked at.

- `results/connor/oam_openibis.csv` SHA-256: `1b522005518fbca4ad3dbf482fd440b323a7328a9ae44538dd2d3172b13ee183`
- VitalDB `.vital` file SHA-256 per case: 13 `340fd710…`, 739 `3a5e2906…`, 851 `5b85be1b…`, 1907 `0b6c6faa…`, 2103 `15bbef2b…`, 2551 `0185d1ef…`, 2591 `4f7adb44…`, 2621 `f31a15e8…`, 3089 `38ec0203…`, 3465 `fc296833…`, 4425 `c78a77db…`, 5157 `817e1ef3…` (full values in `results/connor/vital_sha256.json`).

## Export (15 Dec 2026, before sending)

Connor confirmed the format by email: the BIS Vista USB `.r2a`, two channels, int16. Layout as in his emulation paper (J Clin Monit Comput 2022;36:483–92, Table 3): no header, EEG1 and EEG2 interleaved, little-endian, 128 Hz, µV = counts × 1675.42688 / 32767.

`python analysis/connor_export_r2a.py` wrote 32 files (35.6 h of EEG):
- **Gaps:** VitalDB EEG has gaps, which the `.r2a` layout cannot hold. Each case is split into contiguous runs of finite EEG on both channels of at least 60 s (2–4 files per case), **never zero-filled**, because zeros would look like isoelectric EEG to the engine. Runs shorter than 60 s are dropped. `manifest.csv` gives each file's start time on the case clock. Detail added after the plan; it applies to every algorithm alike.
- **Round trip:** every file was read back with Connor's reader logic; the error was at most half a step (0.0256 µV) for every unclipped sample.
- **Clipping:** 692 samples in total (of about 33 million) lay beyond the int16 range (±1,675 µV, artefact) and were clipped, as a BIS Vista would.
- Recorded BIS, SQI, SR and EMG are supplied per case as CSV on the same clock.
- Package `OAM_Connor_12cases_r2a.zip` SHA-256: `6c91b2a8978dbf8c8ac3942cd070e60c21f2f5c717e3b4bbd1bd9b7c61253719`; per-file SHA-256 in `manifest.csv`.

**Status:** sent to Connor by the project lead on 16 Dec 2026 (reply with the package attached). Awaiting his results; he warned it may take some time. OAM will not compute any outcome in this plan until Connor's results are received.
