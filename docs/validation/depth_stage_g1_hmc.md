# Depth stage, gate G1: ocular activity versus slow waves on one frontal channel (14 Dec 2026)

**Result: G1 failed.** On 84 locked test nights the frozen detector met one of four pre-registered primary endpoints. Amplitude, shape and the run rule, applied to a single frontal channel as specified, do not separate ocular activity from cortical slow waves.

Exploratory method development on sleep recordings. Sleep is not anaesthesia; nothing here is clinical validation. Research use only.

- Specification tested: `plans/depth-stage-fable-response.md` §2.3, §2.4, §2.8 (`detect_waves`, `shape_label`, run rule).
- Pre-registration: `plans/depth-stage-g1-plan.md`, commit `7801579`, pushed before any test night was downloaded.
- Parameter freeze: `analysis/hmc_g1_frozen.json`, commit `5e5c312`, pushed before any test night was downloaded.
- Code: `oam/slowwave.py`, `tests/test_slowwave.py`, `analysis/hmc_g1.py`.

## Data

HMC sleep staging database v1.1 (Alvarez-Estevez & Rijsman, *PLoS ONE* 2021;16:e0256111; PhysioNet, CC BY 4.0). 151 nights, 256 Hz, AASM stages.

- Files were taken from PhysioNet's open-data bucket (`physionet-open.s3.amazonaws.com`), because `physionet.org` was not reachable from the build environment. All 302 files (151 `.edf`, 151 scoring files) matched `SHA256SUMS.txt` from the same bucket: 134 development, 168 test, no mismatches. This confirms agreement with PhysioNet's published list, not the list itself.
- Split: 67 development nights (SN001–SN018 plus a seeded draw of 50), 84 test nights. No night was excluded.
- The detector read EEG F4-M1 only, resampled to 128 Hz. EOG channels were used for reference labels and the stress channel, never as detector input.

## What was run

Hard-fault mask; deletion of slow waves coinciding with a 25–45 Hz burst; zero-crossing wave detection on 0.5–4 Hz; shape labels (OCULAR, STEP) on the wide band; the run rule; coverage of ≥ 75 µV, 0.5–2 Hz waves (`c_high`) in 20 s windows; raw stage D0 or deeper if `c_high ≥ 0.10`. Not tested: bilateral agreement (HMC has one frontal channel), theta, beta, burst suppression, the 60 s display rule.

**Departures from the response's pseudo-code,** made during development and frozen:

1. **Run members must be ≥ 40 µV.** Zero-crossing detection makes neighbouring waves abut almost everywhere, so without a size floor every wave is in a run.
2. **Shape is measured on 0.1–30 Hz, not 0.5–30 Hz.** A 0.5 Hz high-pass already makes a blink biphasic.
3. **Rise time** is the shortest time in which the signal crosses 80% of the segment's range.
4. Background for the isolation ratio is the 10th–90th percentile range of the wide band, 4 s either side.

## Development (67 nights)

No setting met both the wake criteria and the N3 criterion. The trade-off was monotonic: anything that removed wake waves removed N3 waves in proportion.

| Configuration | P1 | P2a | P2b | P3 |
|---|---|---|---|---|
| Specification values (frozen as the gate configuration) | 28.0% | 15.9% | 66.7% | 82.3% |
| Stricter run rule: ≥ 5 waves, members ≥ 75 µV | 2.7% | 1.8% | 4.5% | 21.1% |
| Exploratory polarity rule: positive-dominant waves removed | 5.3% | 3.7% | 10.6% | 42.8% |
| Pass | ≤ 2% | ≤ 3% | ≤ 10% | ≥ 85% |

**Why.** On 23 development nights, ≥ 75 µV waves accepted in wake were compared with those accepted in N3. The specification's shape features did not distinguish them: area under the ROC curve 0.50 for unipolarity, 0.43 for lobe width, 0.43 for rise fraction, 0.47 for isolation. Median values were almost identical (unipolarity 0.29 vs 0.28; isolation 1.1 vs 1.1). The OCULAR label was given to fewer than 0.1% of waves in any stage.

Two things did differ. Wake waves were mostly positive-going at F4-M1 and N3 waves mostly negative-going (AUC 0.75 for a polarity index), and wake waves had a larger EOG-to-EEG amplitude ratio (AUC 0.83; not available to the detector). Wake waves with and without an EOG-defined event were equally positive (78% and 77%), which suggests that most large wake waves at F4 are ocular, including blinks that the antiphase reference rule does not capture. That is an inference, not a measurement.

Because nothing passed, the specification's own values were frozen as the gate configuration, and the two alternatives above were declared as secondary configurations before the test set was fetched.

## Test (84 nights, scored once)

95% intervals are from a cluster bootstrap over nights (2,000 resamples).

### Primary endpoints, frozen configuration, F4-M1

| # | Endpoint | Result | 95% interval | Pass criterion | Outcome |
|---|---|---|---|---|---|
| P1 | Wake ocular events visible at F4 that were accepted as cortical | 28.5% (of 15,112) | 22.5–35.2% | ≤ 2% | **Fail** |
| P2a | Valid wake epochs reaching raw D0 or deeper | 14.2% (of 12,957) | 11.3–17.6% | ≤ 3% | **Fail** |
| P2b | Nights with > 10% of wake epochs at D0 or deeper | 57.3% (of 82) | 46.4–67.9% | ≤ 10% | **Fail** |
| P3 | N3 high-wave time kept by the guards | 85.6% | 83.4–87.3% | ≥ 85% | Pass |

P3's interval includes values below 85%.

### Secondary

| Endpoint | Frozen | Stricter run rule | Polarity rule |
|---|---|---|---|
| P1 | 28.5% | 2.9% | 5.7% |
| P2a | 14.2% | 1.7% | 3.3% |
| P2b | 57.3% | 2.4% | 12.3% |
| P3 | 85.6% | 25.0% | 44.6% |
| S1: all wake ocular events accepted | 22.3% | 2.3% | 4.5% |
| S1: REM ocular events (visible) accepted | 29.8% | 0.1% | 6.2% |
| S2: INVALID wake epochs (bound ≤ 30%) | 4.9% | 4.9% | 12.4% |
| S2: INVALID N3 epochs (bound ≤ 10%) | 0.4% | 2.3% | 12.1% |
| S3: D0 or deeper in N1 / N2 / N3 / REM | 9.0 / 21.9 / 69.9 / 5.9% | 0.8 / 1.7 / 19.6 / 0.2% | 3.9 / 10.3 / 56.8 / 2.4% |
| S4 stress channel: P1 / P2a / P2b / P3 | 28.5 / 23.3 / 80.5 / 85.9% | 4.5 / 2.8 / 4.9 / 26.3% | 7.1 / 7.2 / 34.6 / 43.2% |

The secondary configurations were not gate-deciding. Neither would have passed: the stricter run rule meets P2a and P2b only by discarding three quarters of N3 slow-wave time.

S5, wave labels on the test set (frozen configuration, share of waves ≥ 40 µV):

| Stage | Hard fault | Movement | OCULAR | STEP | Isolated | Counted as cortical |
|---|---|---|---|---|---|---|
| W | 29.2% | 3.6% | 0.0% | 6.5% | 33.7% | 27.0% |
| N1 | 18.4% | 5.9% | 0.0% | 5.6% | 43.7% | 26.3% |
| N2 | 3.2% | 1.1% | 0.1% | 6.4% | 48.7% | 40.6% |
| N3 | 2.9% | 0.2% | 0.0% | 3.9% | 23.2% | 69.8% |
| REM | 3.7% | 1.4% | 0.0% | 6.0% | 54.0% | 34.9% |

Development and test agreed closely (P1 28.0 vs 28.5%; P2a 15.9 vs 14.2%), so the failure is not a quirk of the split.

## What this does and does not show

**Shows:**
- The single-wave shape tests of the specification (unipolarity, lobe width, isolation, rise fraction) carry no usable information on these recordings. The ocular test almost never fires.
- The run rule is the only guard doing work, and it trades wake specificity against slow-wave sensitivity one for one.
- A synthetic test (`tests/test_slowwave.py`) passes on scattered blinks and is marked as an expected failure on a rhythmic blink train. Real data behave like the second case.

**Does not show:**
- That the full design fails. The bilateral rule and the 60 s display rule were not tested, and both act on exactly this kind of error.
- Anything about frontopolar sites. F4 is 6–7 cm behind Fp2. The stress channel is a constructed stand-in.
- Anything about anaesthesia, or about patients awake in theatre.

**Limits of the reference:**
- Wake in a sleep clinic includes drowsiness, and a wake epoch with real frontal slow waves counts against P2a. Some of the 14.2% is not error. P1 does not depend on the technician's staging, and it failed by the widest margin.
- The EOG reference requires antiphase deflection, which under-counts blinks.
- An event "visible at F4" may be a cortical wave that coincided with an eye movement. That inflates P1 by an unknown amount, but not from 2% to 28%.
- The polarity finding is from sleep. Whether anaesthetic delta at Fp1/Fp2 has a preferred polarity is unknown, and a rule built on it would be an assumption about anaesthesia.

## Consequence (stopping rule, response §4.6 and plan §8)

G1 is failed and closed on these 84 nights. No parameter was changed after the freeze and none will be re-tested on this set. The choice of next step is the project lead's. The options, each needing a new test set:

1. **Test the bilateral rule,** which needs a dataset with two frontal channels and EOG. HMC cannot provide it.
2. **The auditable logistic regression** of response §5, with polarity added to its named features.
3. **Return to the optional-electrode question:** on these data the EOG-to-EEG amplitude ratio separated wake from N3 waves better than any single-channel feature.

## Reproduce

```bash
python analysis/hmc_g1.py fetch dev
python analysis/hmc_g1.py score dev --secondary
python analysis/hmc_g1.py fetch test
python analysis/hmc_g1.py score test
```

Recordings are cached in `~/.cache/oam/hmc`; outputs go to `results/hmc_g1/` and are not committed.
