# Pre-registration: is the OAM depth stage "Narcotrend-equivalent" on fresh VitalDB cases?

*Drafted 16 Dec 2026 and committed **before** any case was drawn, and before the candidate stage is run on any case not already used. Project lead: Dr Alice Humphreys. No statistician review. Research use only; not a clinical validation. Any deviation will be reported as a deviation.*

## Why this test

The Narcotrend's published evidence shows two things, both in patients who could move:

1. **It tracks propofol concentration during induction.** In Schultz et al. (Biomed Tech 2004;49:38–42), the per-patient Spearman correlation between the Narcotrend Index and the calculated propofol effect-site concentration over the first 420 s of infusion was −0.95 (SD 0.03; range −0.98 to −0.89; 15 patients; artefact epochs excluded).
2. **It separates gross anaesthetic states.** In Schmidt et al. (Anesthesiology 2003;99:1072–7; propofol–remifentanil, 25 patients, one value per state per patient), prediction probability (Pk) was 1.00 for awake against steady state, 0.94 for steady state against first reaction, and 0.94 for steady state against extubation (BIS 1.00, 0.79, 0.96).

It has not been shown to detect wakefulness under neuromuscular block (Russell 2006; Schneider et al. 2004, Pk 0.501), and its stage A uses blinks, eye movements and muscle activity as evidence (Schultz 2002, 2003, 2004).

**Milestone (project lead, 16 Dec 2026).** "Narcotrend-equivalent" is an interim milestone for the OAM depth stage, defined as meeting the Narcotrend's own published claims on fresh data. It is **not** fitness for clinical display. The awake, paralysed test stays separate and still decides clinical use.

## Candidate (frozen; no change after the draw)

The 15 Dec 2026 configuration (`docs/validation/kugler_rev3_emg_alert_explore.md`):

- **EEG stage:** revision 3 (`oam/kugler.py` at commit `7dd67e7`, loaded from git unchanged) with `variant_stage()` from `analysis/kugler_rev3_alert_explore.py` at commit `b512bde`. EMG ("beta") and eye epochs are set aside; if they make up ≥ 50% of the 30 s window the stage is WITHHELD; F from the recorded BIS/SR (≥ 5%) comes first. Channel 1 (`BIS/EEG1_WAV`) only.
- **EMG alert:** on when "beta" epochs make up ≥ 50% of the window. It never changes the stage.
- One result every 2 s once the window has filled, computed exactly as `run_case()` in that script.

This configuration was only examined on spent cases, in sample. It has not been tuned against any case in this test.

**Comparators (descriptive, and for the relative criteria):** the recorded BIS (`BIS/BIS`), and OAM's OpenIBIS-R (`oam/openibis.py` at the commit that records the draw).

## How the alert counts in evaluation (decided before the draw)

The Narcotrend shows stage A partly from waking artefacts and shows no index, with the reason, when an epoch is contaminated. To compare like with like, the **primary reading** combines the stage and the alert on one ordinal scale:

| Reading | Rank |
|---|---|
| EMG alert on (whatever the stage) | −1 (lightest) |
| A0, A1, A2, B0, B1, B2, C0, C1, C2, D0, D1, D2, E, F | 0 to 13 |
| WITHHELD or "?" with no alert | missing (not counted) |

A **secondary, stage-only reading** ignores the alert (WITHHELD and "?" are missing). It shows what the EEG stage does on its own and is reported for every endpoint. Because the Narcotrend itself uses waking artefacts, the primary reading is the fair comparison; the stage-only reading shows how much depends on EMG, which an awake, paralysed patient would lack.

## Sample

1. **Eligible:** VitalDB cases with `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI` (`vitaldb_client.BIS_REQUIRED`).
2. **Excluded as already used:** every case excluded by `used_cases()` in `analysis/connor_draw.py` (first exploratory run, `default_rng(2027)`, `analysis/vitaldb_dev_cases.json`, every cached `.vital` file, every case number in `docs/validation/`), plus the 12 Connor cases (13, 739, 851, 1907, 2103, 2551, 2591, 2621, 3089, 3465, 4425, 5157). Over-exclusion is deliberate.
3. **Order:** `numpy.random.default_rng(2030).permutation(sorted(pool))`.
4. **Walk the order** (`analysis/ne_draw.py`), looking **only** at drug and pump tracks, SQI, the presence of EEG and BIS, and the clinical `aneend` time (never BIS values, the stage, OpenIBIS-R or any index). "Usable" means EEG present, recorded BIS present and SQI ≥ 50, on a 1 s grid. Agent is classified over usable time with `classify()` from `analysis/vitaldb_offset_explore.py`.
   - **TIVA** cases need: `Orchestra/PPF20_RATE` and `Orchestra/PPF20_CE`; the first recorded effect-site concentration ≤ 0.1 µg/ml (so the start of infusion is in the record); at least 30 s usable in the awake window, 60 s in the induction window, 5 min in the maintenance window and 30 s in the emergence window (definitions below).
   - **Volatile** cases need at least 5 min usable in the maintenance window and 30 s in the emergence window.
   - Skip mixed/unclear cases and those failing a requirement; accept until there are **40 TIVA and 20 volatile**. Stop after 800 cases walked whatever the count, and report the shortfall.
5. Every case walked is listed with its result and reason under "Draw".

TIVA is primary because both Narcotrend studies used propofol with remifentanil and because VitalDB's pump records give a drug-defined start of induction. Volatile cases are secondary.

## Periods (defined by drugs, not by BIS, wherever possible)

Times are from VitalDB's case clock. In VitalDB the documented anaesthesia start usually precedes the recording (`anestart` is negative in the cases checked), so it is not used.

**TIVA**
- **Pump start** t_p: first time `PPF20_RATE` > 0.
- **Awake:** usable results before the earlier of t_p and the first remifentanil pump rate > 0 (`RFTN20_RATE` or `RFTN50_RATE`). For the Pk endpoints, the case value is the median rank over the last 120 s of usable awake results. The safety endpoint uses all usable awake results.
- **Induction window:** [t_p, t_p + 420 s], as in Schultz 2004.
- **Maintenance (steady state):** usable results from t_p + 900 s to the last time `PPF20_RATE` > 0, with effect-site concentration ≥ 2.0 µg/ml. Case value: median rank over the period.
- **Emergence:** usable results after the last time `PPF20_RATE` > 0, once effect-site concentration is ≤ 1.5 µg/ml, up to `aneend` + 600 s (or the end of the record). Case value: median rank over the last 120 s of usable results. This is a proxy for Schmidt's **extubation** state; VitalDB has no first-reaction or eye-opening time.

**Volatile**
- **Maintenance:** usable results with `Primus/MAC` ≥ 0.6, from 900 s after MAC first reaches 0.3, to the last time MAC ≥ 0.5.
- **Emergence:** usable results after the last time MAC ≥ 0.5, once MAC ≤ 0.3, to `aneend` + 600 s. Last 120 s as above.
- **Awake:** no drug-defined start is available (induction is usually a hand-given propofol bolus with no time stamp). The BIS-defined rule of `analysis/kugler_awake_eval.induction_time()` is used, so **volatile awake results are circular for BIS and OpenIBIS-R** and are descriptive only.

A case contributes to an endpoint only if it has a value for both states compared. Counts are reported.

## Endpoints and decision rules (TIVA, primary reading unless stated)

**E1. Drug tracking during induction (Schultz 2004).** Per case, Spearman ρ between the **stage-only** rank and the effect-site concentration (sample-and-hold, as in `vitaldb_offset_explore`) over non-missing results in the induction window. Stage-only because Schultz excluded artefact epochs. A case is evaluable if it has ≥ 30 such results spanning ≥ 1.0 µg/ml.
- **Met** if the median per-case ρ is ≥ 0.80 **and** at least 75% of evaluable cases have ρ ≥ 0.60.
- **Uninformative** if fewer than 15 cases are evaluable.
- The thresholds are below the Narcotrend's figures (mean 0.95, lowest 0.89) on purpose: the OAM stage has 14 levels against an index of 0–100, so ties lower ρ, and VitalDB inductions are TCI rather than a slow 6 min infusion.
- Reported alongside: ρ for the primary reading, recorded BIS and OpenIBIS-R (sign reversed); a sensitivity window of 900 s; and the fraction of the window withheld or alerted.

**E2a. Awake against steady state (Schmidt 2003: Narcotrend 1.00, BIS 1.00).** Pk (Smith et al. 1996; indicator ties count half) over all case values, as in Schmidt (one value per state per patient, pooled across patients).
- **Met** if Pk ≥ 0.90 **and** it is no more than 0.05 below the recorded BIS's Pk on the same cases.

**E2b. Steady state against emergence (Schmidt's extubation comparison: Narcotrend 0.94, BIS 0.96).**
- **Met** if Pk ≥ 0.85 **and** it is no more than 0.05 below the recorded BIS's Pk on the same cases.

**S. Safety guard (awake results).** The proportion of usable awake results showing D1, D2 or E with no alert (the "dangerous display" of the 15 Dec re-scoring).
- **Met** if it is ≤ 5% pooled **and** no more than 10% of cases have > 25%.

**Milestone met** only if E1, E2a, E2b and S are all met in TIVA. If any is uninformative, the milestone is "not established". Each failure is reported by name.

**Uncertainty.** 95% intervals by bootstrap over cases (2,000 resamples, seed 0); for the comparisons with BIS, a paired bootstrap of the difference. Decisions use the point estimates; intervals are reported beside them.

## Secondary and descriptive

- Every endpoint with the stage-only reading.
- Volatile cases: E2b and S with drug-defined periods; E2a with the BIS-defined awake period (circular for BIS and OpenIBIS-R, stated as such).
- Within-case Pk (the proportion of cases whose maintenance value is deeper than their awake or emergence value).
- Coverage in each period: the proportions of results that are alert, WITHHELD, "?" or a stage.
- Sensitivity for the awake period: excluding awake results with recorded BIS < 80, in case of an undocumented hand-given bolus before the pump started.
- The stage at the emergence case values, compared with Schmidt's finding that first reaction was 95% likely at Narcotrend D0/C2 (descriptive only; our emergence is later than first reaction).

## What would count against "Narcotrend-equivalent"

Any of E1, E2a, E2b or S not met. A pass on the primary reading with a failure on the stage-only reading would show that the separation comes from the EMG alert rather than the EEG, which is what the 15 Dec re-scoring suggested. That would be reported as plainly as a pass.

## What a pass would not show

- That the stage detects consciousness under neuromuscular block. Neither the Narcotrend nor BIS has been shown to do that, and the OAM EEG stage is expected to fail it (15 Dec re-scoring).
- Agreement with visual Kugler staging or with a Narcotrend on the same EEG; those need OAM-DATA (Narcotrend comparator) or a visually staged dataset.
- Anything about patients outside VitalDB (one Korean centre, BIS sensor, 128 Hz with reduced bandwidth: Schuller et al., J Clin Monit Comput 2022;36:675–85).

## Procedure

1. Commit this plan and `analysis/ne_draw.py` (done in this commit). No case has been drawn.
2. Run the draw; commit the walk table under "Draw". The draw computes no stage, index or BIS value.
3. Write `analysis/ne_eval.py` implementing this plan, and commit it **before** running it on any drawn case. It must import the candidate unchanged from the commits named above.
4. Run it once on all accepted cases; write up every endpoint, pass or fail; stop.
5. The drawn cases are then spent.

## Draw

Run 16 Dec 2026 at commit `d0d0f14` (`python analysis/ne_draw.py`). Eligible 5867; excluded as already used 127 (over-exclusion from the local cache and documents, as intended); pool 5740; walked 267 in `default_rng(2030)` order. Both groups filled; the 800-case limit was not reached. The full walk, case by case, is in `kugler_narcotrend_equivalent_draw.md`.

| Skipped, reason | Cases |
|---|---|
| volatile already full | 75 |
| too little usable awake | 42 |
| too little usable emergence | 28 |
| too little usable awake, emergence | 22 |
| infusion start not in record | 11 |
| no BIS/EEG1_WAV in file | 10 |
| mixed/unclear | 7 |
| too little usable awake, induction | 7 |
| other combinations of too little usable awake, induction or maintenance | 5 |

**Accepted TIVA (40):** 316, 360, 369, 711, 1046, 1120, 1249, 1365, 1579, 1585, 2072, 2079, 2105, 2296, 2603, 3117, 3488, 3514, 3873, 3883, 3904, 4372, 4387, 4406, 4526, 4880, 4886, 5132, 5197, 5317, 5631, 5667, 5691, 5726, 5790, 5829, 5913, 6042, 6119, 6296.

**Accepted volatile (20):** 1110, 1732, 2013, 2370, 2561, 3247, 3459, 3758, 3977, 4059, 4100, 4114, 4130, 4743, 4813, 4963, 5080, 5582, 5836, 5875.

**Note on selection (not a deviation).** Most TIVA skips were for too little usable EEG before the pumps started, i.e. the recording began after induction. Accepted TIVA cases are therefore those whose recording started while the patient was awake; this may differ from VitalDB TIVA cases in general (for example in how the sensor was applied). It applies equally to the candidate and the comparators.

## Scoring script (committed before any drawn case was scored)

`analysis/ne_eval.py`, tested on synthetic data only. Where the plan is silent it fixes, before scoring: a usable result also needs revision 3's own valid flag (as `run_case()`); "last 120 s" means usable results within 120 s of the last usable result in the period; a case value is the median of non-missing ranks; in E1 a constant stage over an evaluable window counts as ρ = 0; E2 criteria compare the candidate's Pk on its own cases with the paired difference from BIS on cases that both have. Run once, next.

## Status

Scored once on 16 Dec 2026 (1,202 s, exit 0). **Milestone not met:** E2a and E2b met; E1 and S not met. Results: `kugler_narcotrend_equivalent_results.md`. The 60 cases are spent.
