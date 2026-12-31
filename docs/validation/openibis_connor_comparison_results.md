# OpenIBIS-R against Connor's ibis, ezibis and openibis: results

*31 Dec 2026. Pre-registration: `openibis_connor_comparison_prereg.md`. Scoring script: `analysis/connor_compare_eval.py`, committed (10301b8) before it was run on Connor's outputs. Run once, as committed. Everything under "Exploratory" was done afterwards and is not part of the pre-registered analysis.*

## Inputs
- **OAM OpenIBIS-R** on the 12 drawn VitalDB cases (TIVA 13, 2103, 2551, 2591, 2621, 3089; volatile 739, 851, 1907, 3465, 4425, 5157), rebuilt from the VitalDB files on 31 Dec after a workspace reset. Its SHA-256 matches the value frozen on 15 Dec (`1b522005…13ee183`), so the outputs are the ones Chris was sent the EEG for.
- **Connor's outputs:** `ibisVariants.mat` (sent 29 Dec 2026; SHA-256 `3c301944…68f3a7`), one struct per `.r2a` segment with `t` (from 0.5 s, in 0.5 s steps, relative to the segment start), `ibis`, `ezibis` and `openibis`.
- No ibis variant implements the 210 s mode switch (Connor, 29 Dec), so Q3 is not run.

## Pre-registered results

### Q0, implementation check: FAILED as pre-registered
At OAM's valid times, with sample-and-hold of Connor's openibis within 0.5 s, **54.7%** of pooled pairs were within ±1 point (per case 45–62%), against a criterion of 95%. The median difference was 0.0 in every case. Per-case **means** of OAM and Connor's openibis agree to within 0.1 point (table below), so the failure is not in level. The pre-registration says Q1–Q2 are interpreted only once a Q0 failure is explained; the explanation is under "Exploratory".

### Per-case mean of (algorithm − recorded BIS)
At recorded-BIS times where OAM is valid, SQI ≥ 50.

| Case | Agent | n | Mean BIS | OAM | openibis | ezibis | ibis |
|---|---|---|---|---|---|---|---|
| 13 | TIVA | 7,745 | 36.7 | +8.98 | +9.03 | +7.65 | +7.11 |
| 2103 | TIVA | 5,192 | 46.3 | +8.86 | +8.87 | +7.71 | +7.70 |
| 2551 | TIVA | 12,549 | 46.0 | +9.29 | +9.35 | +6.46 | +5.97 |
| 2591 | TIVA | 9,762 | 47.4 | +2.70 | +2.71 | +1.64 | +1.74 |
| 2621 | TIVA | 11,655 | 48.3 | +6.22 | +6.27 | +3.89 | +3.19 |
| 3089 | TIVA | 16,621 | 48.9 | +3.38 | +3.46 | +2.64 | +2.72 |
| 739 | volatile | 9,040 | 47.1 | +4.19 | +4.19 | +3.55 | +3.46 |
| 851 | volatile | 12,947 | 42.9 | +1.24 | +1.33 | +0.97 | +1.12 |
| 1907 | volatile | 7,274 | 48.2 | +1.64 | +1.66 | −0.19 | −0.30 |
| 3465 | volatile | 3,855 | 30.8 | +1.15 | +1.24 | +1.22 | +1.38 |
| 4425 | volatile | 8,057 | 32.3 | −1.05 | −1.04 | −1.67 | −1.53 |
| 5157 | volatile | 6,023 | 40.0 | +4.18 | +4.25 | +3.10 | +3.22 |

### Q1, agent offset (primary): INCONCLUSIVE
Agent offset = median(TIVA) − median(volatile) of the per-case means; 95% bootstrap CI, 5,000 resamples, seed 0.

| Algorithm | Offset | 95% CI | TIVA median | Volatile median |
|---|---|---|---|---|
| OAM OpenIBIS-R | 6.11 | 0.47 to 8.57 | 7.54 | 1.44 |
| Connor openibis | 6.07 | 0.54 to 8.07 | 7.57 | 1.49 |
| ezibis | 4.08 | 0.26 to 7.28 | 5.18 | 1.09 |
| ibis | 3.33 | −0.19 to 6.99 | 4.58 | 1.25 |

OAM's offset (6.11) is above 3, so the question is informative. ibis's offset (3.33) is neither below 2.5 ("specific to openibis") nor at least 5 ("shared"), so the pre-registered verdict is **inconclusive**.

### Q2, bias and 95% limits of agreement (case as unit)

| Agent | Algorithm | Bias | 95% LoA |
|---|---|---|---|
| TIVA | OAM | 6.57 | 0.78 to 12.37 |
| TIVA | openibis | 6.61 | 0.82 to 12.41 |
| TIVA | ezibis | 5.00 | −0.16 to 10.16 |
| TIVA | ibis | 4.74 | −0.17 to 9.65 |
| volatile | OAM | 1.89 | −2.04 to 5.83 |
| volatile | openibis | 1.94 | −2.00 to 5.88 |
| volatile | ezibis | 1.16 | −2.69 to 5.01 |
| volatile | ibis | 1.23 | −2.58 to 5.04 |

### Q3: not run
None of Connor's variants has the 210 s mode switch, and no mode-selection state was available.

## Exploratory (after the pre-registered run)
- **Q0 failed on timing, not on the algorithm.** Searching for a constant time shift between Connor's series and OAM's (±60 s, 0.5 s steps, linear interpolation), the best shift was +4.0 or +4.5 s in all 31 non-flat segments, so the true offset is probably about 4.25 s and falls between the 0.5 s steps. At the best shift, 95.7–100% of pairs were within ±1 point in every segment (unweighted mean 99.4%), and the median absolute difference was at most 0.16. Most likely the two programs stamp each value at a different point of its analysis window; not yet traced in code. The small remaining differences are plausibly from the `.r2a` export (int16 quantisation, and 692 clipped samples across the 32 files) versus OAM's floating-point input; also untested.
- **Cause traced (31 Dec, later the same day): a timestamp convention, exactly 4.25 s.** OpenIBIS-R stamps each value with the time of the last sample it needs, `t_data_end_s = (64n + 544)/128 = 0.5n + 4.25 s` from the start of the data (`oam/openibis.py`, TIMING). The 544 samples are set by openibis's 1 s burst-suppression segment, `segment(eeg, n+6.5, 2)` in Connor's listing, which ends at sample 64n + 544; the 2 s spectral epoch ends 0.25 s earlier. Connor's `t` is the epoch index times the stride, `0.5n` (it starts at 0.5). Neither is wrong: OAM's stamp says when a value could first have been shown, which is the right one to pair with a monitor's recorded output. Matching Connor's `t + segment start + 4.25 s` to OAM's stamps exactly (to the millisecond) paired all but 3–4 values per segment, at the segment edges; 99.8% of pooled pairs were within ±1 (worst segment 98.6%), with median absolute differences of 0.04 or less. The few larger differences (up to 9.8 points, in some segments) have not been examined; burst-suppression decisions near the ±5 µV threshold, which the int16 `.r2a` export could tip, are a plausible cause.
- **The shift does not affect Q1 or Q2.** Shifting Connor's series by 4.25 s changed segment means by a median 0.03 point (largest 0.51, in one segment).
- So Q0's failure is explained, and Q1–Q2 stand as reported.

## What it means
1. **The port is right.** OAM's OpenIBIS-R reproduces Connor's own openibis on the same EEG to within a point once timing is aligned, and its per-case means match to 0.1.
2. **Part of the TIVA offset is shared by ibis.** Against the recorded BIS, ibis reads a median +4.6 under TIVA and +1.3 under volatile; OpenIBIS-R reads +7.5 and +1.4. About 3 of the roughly 6-point agent offset is therefore shared by ibis (which matched the emulated A-2000 engine at r = 0.997 in Connor 2022), and about 3 comes from the parts pared away between ibis and openibis. With six cases per group the confidence intervals are wide, and the pre-registered verdict is inconclusive.
3. **The shared part must lie between the A-2000-era algorithm and the BIS model VitalDB recorded**, or in VitalDB's data. The 210 s mode switch (Connor and Schuller 2026), which no ibis variant implements, is one candidate; later changes to BIS are another. Untested.
4. **Case 13**, which Chris asked about: OAM +9.0, ibis +7.1 against the recorded BIS (mean 36.7). Most of that gap is in ibis too, so it is not an artefact of OAM's port.
5. **OpenIBIS-R's TIVA reading should still be presented as running about 5–7 points above a modern BIS**, as in the earlier VitalDB results; this comparison explains roughly half of it, not all.

Connor's outputs are his unpublished work: aggregate numbers here are for the project and should not be published without his agreement.
