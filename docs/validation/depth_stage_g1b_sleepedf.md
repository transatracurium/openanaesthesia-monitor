# Depth stage, gate G1b: an ocular flag that withholds D0–E, tested on Sleep-EDF (14 Dec 2026)

**Result: G1b failed.** On 133 Sleep-EDF recordings the frozen flag left D0 or deeper displayed in 6.1% of wake epochs (limit 2%), and 42% of nights exceeded the per-night limit (limit 10%). The flag did not transfer from F4-M1 to Fpz-Cz: it was set in 99.9% of deep-sleep windows and in fewer wake windows than sleep windows, the reverse of what it was built to do.

Exploratory method development on sleep recordings. Sleep is not anaesthesia; nothing here is clinical validation. Research use only.

- Decision tested: `plans/depth-stage-decision-ocular-withhold.md` (commit `cc1ca2d`).
- Pre-registration: `plans/depth-stage-g1b-plan.md`, commit `b19f737`, pushed before any Sleep-EDF file was downloaded.
- Parameter freeze: `analysis/sleepedf_g1b_frozen.json`, commit `47cf585`, pushed before any Sleep-EDF file was downloaded.
- Code: `oam/slowwave.py` (flag, withheld state, display rule), `tests/test_slowwave.py`, `analysis/sleepedf_g1b.py`.

## What was built

For each 20 s window, from the one frontal channel, over the window and the 40 s before it:

| Feature | Flag set if |
|---|---|
| Amplitude-weighted mean polarity of waves ≥ 40 µV (+1 all positive, −1 all negative) | ≥ −0.08 |
| Share of wave time not counted as cortical by the G1 chain | ≥ 0.40 |
| Share of waves labelled step-type or ocular-type | ≥ 0.10 |

Any one sets the flag; so does having no waves to judge. Waves deleted for a 25–45 Hz burst are left out, so nothing above 20 Hz reaches the flag. A window at D0–E with the flag set becomes WITHHELD. The flag does not touch a window lighter than D0. G1 detector parameters were not changed.

## Development (67 HMC nights, F4-M1)

Polarity aggregated over 60 s separated wake from N3 windows far better than per wave (AUC 0.93 against 0.75). Thresholds were set for sensitivity.

| | Before withholding | With the frozen flag |
|---|---|---|
| Wake epochs displaying D0 or deeper | 15.9% | 0.39% (0.24–0.56) |
| Nights with > 5% of wake epochs at D0 or deeper | – | 0 of 66 |
| N3 epochs displaying D0–E | 69.3% | 25.9% |
| N3 epochs withheld | – | 42.6% |

These are in-sample figures.

## Test (133 Sleep-EDF recordings, 77 subjects, Fpz-Cz, scored once)

- All 266 files matched the bucket's `SHA256SUMS.txt` (itself SHA-256 `1bc88e19…525edf`). No recording was excluded. The EOG channel was not read.
- 248,023 wake epochs, most of them daytime; 10,058 S3–S4 epochs.
- 95% intervals from a cluster bootstrap over nights (2,000 resamples).

### Primary endpoints

| # | Endpoint | Result | 95% interval | Pass criterion | Outcome |
|---|---|---|---|---|---|
| P1 | Valid wake epochs displaying D0 or deeper (not withheld) | 6.13% (of 235,318) | 5.06–7.32% | ≤ 2% | **Fail** |
| P2 | Nights with > 5% of wake epochs displaying D0 or deeper | 42.1% (56 of 133) | 33.8–50.4% | ≤ 10% | **Fail** |
| P3 | Withheld never maps to A–B1 or B2–C (unit tests, exhaustive over raw mappings and over display histories up to length 5) | all pass | – | 100% | Pass |

Clustering by subject gives the same picture (P1 interval 4.8–7.6%). The worst night showed D0 or deeper in 42% of wake epochs.

### Reported endpoints

| | Raw (primary definition) | With the 60 s display rule |
|---|---|---|
| R3: wake epochs displaying D0 or deeper | 6.13% | 0.77% (0.46–1.21) |
| R3: nights over the 5% limit | 42.1% | 3.0% |
| R1: S3–S4 epochs displaying D0–E | 0.06% | 0.00% |
| R1: S3–S4 epochs withheld | 75.0% | 36.3% |
| R1: S3–S4 epochs invalid | 0.4% | 0.0% |
| R2: wake epochs reading B2–C | 32.7% | 22.2% |
| Wake epochs withheld | 33.8% | 12.1% |
| Wake epochs invalid | 5.1% | 3.6% |
| R4: P1 with all wake epochs in the denominator | 5.81% | 0.75% |
| R4: P1, in-bed period only | 5.16% | 0.53% |

- **R2 with the beta route** (one-in-ten sample of wake epochs, 23,574 epochs, beta assessable in 98.6%): B2–C rose from 32.9% to 34.3%.
- **R5, before withholding:** D0 or deeper in 40.0% of wake epochs, 75.4% of S3–S4, 8.3% of S2, 2.6% of S1, 1.3% of REM.
- **R5, flag set (share of valid windows):** W 93.4%, S1 99.4%, S2 99.6%, **S3–S4 99.9%**, REM 99.3%. On HMC it was W 99.2%, N3 77.0%.

## Reading the result

1. **The flag does not transfer between derivations.** On F4-M1, wake waves were positive-going and N3 waves negative-going. On Fpz-Cz the flag fired almost always in deep sleep and least often in wake. The pre-registration named this risk; the test confirms it. I have not examined which of the three features fired or what the polarity distributions on Fpz-Cz look like, because that would be development on a spent test set.
2. **The display-rule figures are not a pass.** 0.77% and 3.0% would meet the numbers, but with that rule no S3–S4 epoch displayed D0–E at all. A stage that never shows depth cannot show false depth. This is the vacuous case the plan's R1 was there to expose.
3. **The underlying problem is larger at a frontopolar site.** Before withholding, 40% of Sleep-EDF wake epochs reached D0 or deeper, against 16% on HMC. Daytime wake at Fpz-Cz produces far more large slow activity than in-bed wake at F4-M1. Even in-bed wake showed 5.2% after withholding.
4. **Availability was poor even where the flag worked.** On HMC, in sample, the flag cost 60% of N3 depth readings to bring wake errors to 0.4%.
5. **P3 passed, and is worth keeping.** The withheld state and the display rule obey the constraint that eye movements never lower the stage, whatever flag feeds them.

## Departures from the pre-registration

- **Beta route sampled.** The cortical-beta fit took 97% of run time, so R2's beta figure uses a fixed one-in-ten sample of wake epochs and raw windows only. Decided before the freeze; it does not touch a primary endpoint.
- **Subject count.** The plan first said 78 subjects; it is 77. Corrected in the freeze commit; the recording list did not change.
- **Reader check.** After the freeze and before the test fetch, one excluded recording (SC4001, already examined by the project) was downloaded to check that the file reader parsed Sleep-EDF headers and hypnogram labels. The detector was not run on it.
- No software fix was needed during the scoring pass. No parameter changed after the freeze.

## Limits

- Sleep, not anaesthesia. R&K wake includes drowsiness, and some slow activity in wake epochs is real.
- Fpz-Cz is a bipolar frontopolar-to-vertex derivation with a 0.5 Hz recorder high-pass. Neither OAM's intended montage (Fp1/Fp2 to a common reference) nor VitalDB's BIS sensor matches it, so the direction of the polarity effect on those is unknown.
- The bilateral rule remains untested: neither dataset has two frontal channels.

## Status

G1b is failed and closed on these 133 recordings. Work has stopped here as instructed. The next step is the project lead's decision.

## Reproduce

```bash
python analysis/sleepedf_g1b.py score hmcdev
python analysis/sleepedf_g1b.py fetch test
python analysis/sleepedf_g1b.py score test
```

Recordings are cached under `~/.cache/oam/`; outputs go to `results/g1b/` and are not committed.
