# Depth stage: development-only check of the ocular flag on VitalDB (14 Dec 2026)

**Result: the in-sample stop condition is not met. The maintenance part fails, and no flag could make it pass.** With the stage definitions fixed, maintenance EEG on this sensor almost never reaches D0: the slow waves are too small. Even with every artefact guard and the flag removed, at most 13% of maintenance windows reach D0 (3% with the 60 s display rule), against a required 50%. Development stopped there. No fresh case was opened and no G2 pre-registration was drafted.

Exploratory, in sample, on cases the project had already used. Not a test and not clinical validation. Research use only.

- Plan: `plans/depth-stage-vitaldb-dev-plan.md`, commit `f62a23d`, pushed before the detector, flag or stage code was run on any VitalDB case.
- Code: `analysis/vitaldb_dev.py`. Case list and file checksums: `analysis/vitaldb_dev_cases.json`.
- Data: VitalDB open dataset, Lee HC et al., *Sci Data* 2022;9:279 ([doi:10.1038/s41597-022-01411-5](https://doi.org/10.1038/s41597-022-01411-5); retrieved via PubMed), CC BY 4.0. No data are committed.

## Stop condition

In sample, 60 s display rule, G1b freeze unchanged on channel 1.

| Part | Result | Required | Outcome |
|---|---|---|---|
| Awake time displaying D0–E | 0.00% of 298 min | ≤ 2% | Met |
| Cases with any awake D0–E display | 0 of 62 | ≤ 10% | Met |
| Maintenance time displaying D0–E | 0.03% of 12,155 min | ≥ 50% | **Not met** |

The awake parts are met only in the empty sense: this configuration displays D0–E almost nowhere.

| Maintenance subgroup | Cases | Displaying D0–E | Upper bound, raw windows | Upper bound, display rule |
|---|---|---|---|---|
| All | 81 | 0.03% | 13.2% | 3.0% |
| TIVA | 61 | 0.02% | 10.9% | 1.6% |
| Volatile | 17 | 0.02% | 13.1% | 4.1% |
| Age under 70 | 58 | 0.05% | 19.4% | 4.9% |
| Age 70 or over | 23 | 0.00% | 3.8% | 0.2% |

No case displayed D0–E for half its maintenance time. Three mixed-agent cases are in "All" only.

## Why no flag can meet it

The plan fixed the stage definitions: D0 needs waves of at least 75 µV peak-to-peak at 0.5–2 Hz covering at least 10% of usable time. A flag can only withhold D0–E; it cannot create it.

**Upper bound.** I removed every shape, run, isolation and movement guard and the flag, and took the best of channel 1, channel 2 and their difference in each window. A window was counted if such waves covered 5% of it, which is the least any guarded variant could need. That gives the bound columns above: 13.2% of maintenance windows, and 3.0% once 60 s in a row is required. Channel 1 alone gives 12.4%; channel 2 and the difference give under 3%.

**Amplitudes.** Per-case figures for channel 1 in maintenance (81 cases; recorded BIS median 42):

| | Lower quartile | Median | Upper quartile |
|---|---|---|---|
| Slow-band (0.5–4 Hz) standard deviation, µV | 8.7 | 10.3 | 12.3 |
| Median slow-wave size, µV peak-to-peak | 21 | 25 | 31 |
| 90th-centile slow-wave size, µV peak-to-peak | 39 | 46 | 54 |

- In the median case, nine-tenths of slow-wave time in maintenance is below 46 µV. The 75 µV criterion sits above almost all of it.
- Patients aged 70 or over had smaller waves (median 90th centile 41 µV against 50 µV).
- The recordings do keep low frequencies, so this is not a filter effect.

**The ordering is reversed.** Before any guard or flag, large slow waves are more common before induction than during maintenance:

| No guards, no flag | Awake | Maintenance |
|---|---|---|
| Windows reaching the D0 criterion, channel 1 | 35.6% | 6.2% |
| Same, held for 60 s | 13.4% | 1.3% |

On this sensor the amplitude that defines deep stages is reached mostly by eye and movement activity in awake patients, and rarely by anaesthetic slow waves.

## Sensor derivation

The two channels are an ipsilateral pair sharing an electrode, not a left–right pair, so left–right rules were not used.

- The dataset paper names a BIS Vista recording two EEG waves and gives no electrode positions.
- In 101 cases, channel 2 was smaller than channel 1 in every case during anaesthesia (median delta-band ratio 0.67, range 0.45–0.88; correlation +0.79). A symmetrical pair would scatter around 1.
- This is an inference from the signals. The channel-to-electrode mapping is not confirmed.

## Reported figures

Baseline configuration (G1b freeze, channel 1). "Raw" is per 20 s window; "display" applies the 60 s rule.

### Cases

| | Cases |
|---|---|
| Already-used cases | 106 |
| Excluded: no pump records | 23 |
| Excluded: pump track present but never ran | 1 |
| Scored | 82 |
| Contributing awake time | 62 |
| Contributing maintenance time | 81 (61 TIVA, 17 volatile, 3 mixed) |

### Awake (298 min, 62 cases)

| | Raw | Display |
|---|---|---|
| D0–E | 0.06% | 0.00% |
| Withheld | 13.4% | 5.6% |
| INVALID | 21.8% | 18.8% |
| A–B1 | 60.4% | 74.1% |
| B2–C | 4.4% | 1.5% |

- **B2–C by route (raw):** low-amplitude delta 4.4%, theta 0.1%, beta 0.4%; any of the three 4.8%.
- **Before the flag,** 13.4% of awake windows read D0–E. The G1b flag was set in 99.8% of valid awake windows and 99.1% of valid maintenance windows, so on this sensor it does not discriminate; it is simply always on.

**The awake interval is not all awake EEG.** This was found after the plan and is reported as a post hoc label.

- 32% of the interval is a flat signal (standard deviation under 1 µV) from before the sensor is live. The monitor's BIS reads zero for 46% of the interval.
- The detector reads a flat signal as A–B1. That is a defect for monitor use: a dead input should be INVALID.
- Leaving flat windows out: 204 min from 47 cases; raw D0–E 0.08%, withheld 19.5%, INVALID 31.4%, A–B1 42.5%, B2–C 6.5%; before the flag 19.6% read D0–E.
- With recorded BIS of 80 or more: 155 min from 31 cases; no D0–E display.

Other awake sensitivity figures (display rule): the literal definition, without midazolam cases, and without hand-bolus propofol cases all show 0% D0–E.

### Maintenance (12,155 min, 81 cases)

| | Raw | Display |
|---|---|---|
| D0–E | 0.39% | 0.03% |
| Withheld | 3.8% | 0.7% |
| INVALID | 2.9% | 1.1% |
| A–B1 | 75.8% | 89.1% |
| B2–C | 17.2% | 9.0% |

| A–B1 in maintenance (display) | |
|---|---|
| TIVA | 96.1% |
| Volatile | 79.5% |
| Age under 70 | 86.9% |
| Age 70 or over | 92.5% |

- **The scheme displays the lightest stage for about nine-tenths of clearly anaesthetised time.** This matters more than the D0–E shortfall: it is the unsafe direction for a reader who trusts the stage.
- Before the flag, 4.2% of maintenance windows read D0–E; the guards had already removed most of the rest.
- 4.7% of qualifying maintenance time had a recorded suppression ratio of 5 or more and was excluded, as planned.

## Two-channel information (descriptive only)

For each slow wave of at least 40 µV on channel 1, I measured how large it appears on channel 2 (regression slope).

| | Waves | Slope, quartiles |
|---|---|---|
| Awake | 4,735 | 0.09, 0.29, 0.45 |
| Maintenance | 137,627 | 0.36, 0.51, 0.66 |

- Waves in awake time appear relatively smaller on channel 2; 15% have a negative slope, against 2% in maintenance. Per wave, the slope separates the two states with an AUC of 0.73.
- So the second channel does carry some information about wave origin. I did not build a flag on it: the stop condition had already failed for a reason no flag can fix, and nothing was tuned.

## Configurations evaluated

Two: the G1b freeze on channel 1 and on channel 2 (channel 2: awake D0–E display 0%, maintenance 0.0%). The upper-bound and descriptive analyses are not configurations. No parameter was tuned.

## Departures from the plan

- **No flag development beyond the baseline.** The plan allowed it; the upper bound made it pointless for the stop condition.
- **Beta route** was computed on awake windows that were not already D0–E, on channel 1.
- **Flat-signal label** and the "not flat" figures are post hoc.
- The 60 s display rule in the upper bound is "all 13 updates meet the criterion", a simplification of `displayed_state` that can only overstate it.

## Limits

- In sample, one centre, one sensor type, adults.
- "Awake" is defined by pump timing. Hand boluses are untimed. One of the 62 awake cases had midazolam recorded, and 13 had a hand propofol bolus without a propofol pump.
- Awake data are thin: 155–204 min of live signal from 31–47 cases.
- The anaesthetic floors (propofol effect-site 2.0 µg/ml; age-adjusted MAC 0.7, nitrous oxide not counted) are judgement calls. The MAC-40 values used were not re-checked against the source paper.
- Checksums of the case files (version 1.0.1 from VitalDB) differ from PhysioNet's copy (1.0.0), so they are pinned but not independently verified.

## What this means

1. **The fixed amplitude criteria do not fit this sensor.** Kugler's 75 and 100 µV figures, and the sleep-scoring 75 µV convention, come from longer derivations. On a short single-sided frontal strip, anaesthetic slow waves are mostly 20–50 µV.
2. **The awake problem and the maintenance problem are the same problem.** Any absolute amplitude threshold low enough to see anaesthetic delta here is far below ocular amplitudes, so more awake time would qualify, not less.
3. **G1, G1b and this check fail for related reasons.** Slow-wave amplitude on one frontal derivation does not order awake and anaesthetised states, and the two available corrections (shape and polarity) do not transfer between montages.

## Reproduce

```bash
python analysis/vitaldb_dev.py cache
python analysis/vitaldb_dev.py run g1b_ch1 --beta
python analysis/vitaldb_dev.py bound
python analysis/vitaldb_dev.py describe
```

Case files are fetched with `python -m oam.vitaldb_client fetch <ids>` into `~/.cache/oam/vitaldb`. Outputs go to `results/vitaldb_dev/` and are not committed.
