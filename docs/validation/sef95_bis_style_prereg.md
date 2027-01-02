# Pre-registration (DRAFT): a "BIS-style" SEF95 against VitalDB's recorded BIS SEF

*Status: **DRAFT for review by the project lead and a statistician, 2 Jan 2027. Not yet frozen. No case has been drawn or opened for this test.** It becomes binding when a later commit changes this line to "Frozen" and records the commit hash. The implementation, the draw script and the scoring script are each committed before they are run, and the scoring script is run once. Any deviation will be reported as a deviation.*

## Why
OAM's SEF95 (0.5–30 Hz, no high-pass; `oam/eegmetrics.py`) has read lower than the SEF recorded by the BIS monitor in VitalDB, more so under propofol TIVA. Two papers explain why this might be. Hight, Kaiser and Schuller (*Anesthesiology* 2026;144:234–6) show that the BIS display filter, on by default, removes activity below 2 Hz from the monitor's SEF95. Grotti et al. (*Anesth Analg* 2026, doi:10.1213/ANE.0000000000008531) confirm a 2 Hz high-pass in that setting and show that the low cut-off dominates SEF95.

An exploratory check on 8 already-used VitalDB cases (`results/sef95-band-check`, 2 Jan 2027; summary in the EEG metrics specification) found:
- OAM's current definition: median per-case bias −3.9 Hz (range −5.9 to −1.4).
- The same spectrum with a first-order 2 Hz high-pass: +0.14 Hz (−0.02 to +0.43), in both agent groups.

That variant was the best of 14 tried after looking at the data, so the fit is optimistic. This test checks it on fresh cases, with the variant and criteria fixed in advance.

What would follow:
- **If supported:** OAM keeps its unfiltered SEF95 as the primary value and may add the BIS-style value as a clearly labelled comparison output.
- **If not supported:** no BIS-style value is added, and the display-filter explanation is reported as incomplete.

## The two measures (fixed)
Both are computed from the same spectrum, exactly as `oam/eegmetrics.py` does at the freezing commit:
- 8 s Welch estimate from 4 s Hann segments, 50% overlap, linear detrend per segment;
- 0.25 Hz bins, one-sided PSD in µV²/Hz;
- SEF95 is the frequency below which 95% of in-band power lies, linearly interpolated within the bin;
- NaN when in-band power is below 1 µV².

The measures:
- **OAM SEF95 (current):** band 0.5–30 Hz, unweighted.
- **BIS-style SEF95:** band 0.25–30 Hz, with each bin's power first multiplied by the squared magnitude response of a first-order 2 Hz high-pass, w(f) = (f/2)² / (1 + (f/2)²).
  - Implemented in `oam/eegmetrics.py` as a separate function with unit tests, committed before freezing.
  - Not shown on any display.

## Sample
1. **Eligible:** VitalDB cases whose track index lists `BIS/EEG1_WAV`, `BIS/BIS`, `BIS/SQI` and `BIS/SEF`.
2. **Excluded** (over-exclusion is deliberate):
   - every case used by OAM so far: the 106 in `analysis/vitaldb_dev_cases.json`, the 12 Connor cases and the 60 Narcotrend-equivalent cases;
   - every case drawn for any other pre-registered test before this draw, including `openibis_paper_confirmation_prereg.md` if that is drawn first;
   - every `.vital` file in any local cache at the time of the draw;
   - any case number cited in `docs/validation/`.
3. **Order:** `numpy.random.default_rng(2033).permutation(sorted(eligible))`.
4. **Walk the order** using only the drug tracks, SQI and whether EEG and recorded SEF are present. Never look at SEF or BIS values, or any index, during the walk.
   - Skip a case if `BIS/EEG1_WAV` cannot be read, or if it has less than 30 minutes of usable time (EEG and recorded SEF present, SQI ≥ 50, BIS SR = 0).
   - Classify the agent with `analysis/vitaldb_offset_explore.classify` over usable time, as in earlier tests. Skip mixed/unclear cases.
   - Accept cases until there are **20 TIVA and 20 volatile**. Stop after 500 cases walked. The test then runs if each group has at least 12.
5. Every case walked is listed with its outcome in the draw record. No case is replaced after acceptance; a case that fails later is reported and excluded.

**Size.** This was chosen for precision, not from a formal power calculation.
- In the exploratory cases, the per-case bias of the BIS-style measure had a spread of about 0.5 Hz (range −0.02 to +0.43).
- With 40 cases, the 95% CI for the median should be well under ±0.5 Hz wide if that spread holds.
- The sample is kept small to conserve fresh VitalDB data. *For the statistician: is 20 + 20 adequate for H3, below?*

## Pairing and exclusions (fixed)
- Each recorded `BIS/SEF` value at time *t* is paired with the latest 8 s window whose last sample is at or before *t*, and no more than 1.0 s before it. Time stamps come from the `.vital` file's single clock.
- A pair is excluded if:
  - the window contains missing samples;
  - SQI (sample-and-hold within 5 s) is below 50;
  - BIS SR (within 5 s) is above 0, or missing;
  - the recorded SEF is not finite or lies outside (0, 30] Hz;
  - the OAM value is NaN.
- Only EEG1 (`BIS/EEG1_WAV`) is used for the hypotheses.

## Outcomes
- **Per-case bias:** the median over the case's pairs of (measure − recorded SEF), in Hz.
- **Per-case absolute error:** the median of |measure − recorded SEF|.

## Hypotheses and tests
- **H1 (primary): level agreement.** The BIS-style SEF95 agrees with the recorded SEF in level.
  - Estimate: the median of per-case bias across all accepted cases, with a 95% bootstrap CI (10,000 resamples of cases, seed 0, percentile method).
  - **Supported if the whole CI lies within ±1.0 Hz** (equivalence margin).
  - Why 1.0 Hz: it is half the 2.1 Hz display-filter effect reported by Grotti et al. It is also smaller than the 1–2 Hz steps in published SEF95 targets, and fixed before any fresh data are seen.
- **H2 (secondary): improvement.** Per-case absolute error is smaller for the BIS-style measure than for OAM's current SEF95. Test: one-sided Wilcoxon signed-rank test on the paired per-case absolute errors, α = 0.05.
- **H3 (secondary): no agent effect.** The BIS-style bias does not differ between agents by more than 1.0 Hz.
  - Estimate: the difference in group medians of per-case bias (TIVA − volatile), with a 95% bootstrap CI (10,000 resamples of cases within each group, seed 1).
  - Supported if the whole CI lies within ±1.0 Hz.
- H2 and H3 are tested whatever happens to H1, and all three are reported.

## Descriptive only
- The same outcomes for the current OAM SEF95, the hard-edge 2–30 Hz and 1–30 Hz variants, and the BIS-style measure with a 47 Hz ceiling.
- Per-case Pearson r, first as computed and then after a 30 s running median of the OAM value. The monitor appears to smooth its SEF, and this is how r is expected to change.
- Bias with 95% limits of agreement for repeated measures (case as the unit; `oam/agreement.py`).
- The same primary outcome on EEG2 (`BIS/EEG2_WAV`), where present.
- Per-case bias against mean propofol Ce (TIVA) and mean MAC (volatile), using Spearman correlation.

## What would count against the explanation
Any of these would count against it, and each will be reported as plainly as a positive result:
- H1's CI extends beyond ±1.0 Hz;
- H2 is not significant;
- H3's CI extends beyond ±1.0 Hz (an agent effect remains).

## Limits
- One dataset (single centre, Seoul).
- VitalDB's 128 Hz BIS recordings have reduced bandwidth (Schuller et al. 2022).
- The BIS model, engine version and display-filter setting are not recorded, so "filter on" is inferred from agreement, not known.
- The monitor's own SEF smoothing and artefact handling are unpublished.
- A first-order filter is a model fitted to 8 cases, not the monitor's actual filter.
- This test concerns agreement with one monitor's SEF, not depth of anaesthesia.

## Process
1. Project lead and statistician review this draft; changes are made here before freezing.
2. The BIS-style function and its tests are committed.
3. Freeze: this file is updated to "Frozen" and committed, ideally also deposited on OSF with the same text before the draw.
4. The draw script is committed, then run once, and the draw record is committed.
5. The scoring script is committed, then run once. Results are appended below without changing the plan.

*Data: VitalDB (Lee HC et al., Sci Data 2022;9:279, doi:10.1038/s41597-022-01411-5), CC BY 4.0.*
