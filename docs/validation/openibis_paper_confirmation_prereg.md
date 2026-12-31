# Pre-registration (DRAFT): OpenIBIS-R against recorded BIS by anaesthetic agent, confirmation for publication (VitalDB)

*Status: **DRAFT for review by the project lead, 31 Dec 2026. Not yet frozen. No case has been drawn or opened for this test.** It becomes binding when a later commit changes this line to "Frozen" and records the commit hash. The draw script and the scoring script are each committed before they are run, and the scoring script is run once. No statistician has reviewed this plan; the sample size is to be checked through the University statistics service suggested by Dan Martin before freezing if possible. Any deviation will be reported as a deviation.*

## Why
Two earlier pre-registered tests found that OpenIBIS-R reads higher relative to the recorded BIS under propofol TIVA than under volatile anaesthesia: 7.3 points on 29 cases (`vitaldb_prereg_agent_offset.md`; 95% CI 3.4 to 12.0) and 6.1 on 12 cases (`openibis_connor_comparison_results.md`). The spectral analysis (`vitaldb_spectra_by_agent.md`, exploratory, 44 cases) put the cause in component 2. This test is the confirmation for the planned methods paper. It uses only fresh cases and the code exactly as it stands at the freezing commit.

## Sample
1. **Eligible:** VitalDB cases whose track index lists `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI`.
2. **Excluded:** every case used by OAM so far (178: the 106 in `analysis/vitaldb_dev_cases.json`, which include the 15 of the first run and the 30 of the agent-offset test; the 12 Connor cases; and the 60 Narcotrend-equivalent cases), every `.vital` file in the local cache at the time of the draw, and any case number cited in `docs/validation/`. Over-exclusion is deliberate.
3. **Order:** `numpy.random.default_rng(2031).permutation(sorted(eligible))`.
4. **Walk the order** using only the drug tracks, SQI and the presence of EEG and BIS (never BIS values or any index), as in `analysis/connor_draw.py`: skip a case if `BIS/EEG1_WAV` cannot be read or there are fewer than 60 minutes of usable time (EEG and recorded BIS present, SQI ≥ 50); classify the agent with `analysis/vitaldb_offset_explore.classify` over usable time (volatile: Primus MAC ≥ 0.3 for more than half; TIVA: Orchestra PPF20_CE > 1 µg/ml for more than half and MAC < 0.3 for more than half; otherwise mixed/unclear, skipped). Accept until there are **40 TIVA and 40 volatile** cases.
5. Every case walked is listed with its outcome in the draw record. No case is replaced after acceptance; a case that fails to process later is reported and excluded.

**Size.** 40 per group is chosen for the precision of the primary estimate, not from a formal power calculation: at the spread of per-case differences seen so far it should give a 95% CI roughly ±3 points wide (to be checked). If the walk exhausts a reasonable number of cases (stop after 1,000 walked) before both groups fill, the test runs with what was accepted, provided each group has at least 20.

## Fixed methods
- OpenIBIS-R, pairing (sample-and-hold at recorded-BIS times within 1.0 s, OpenIBIS-R stamped at the last sample it uses), SQI ≥ 50 held within 5 s, BIS 0–100, and segmenting exactly as `oam/vitaldb_compare.py` at the freezing commit.
- Per-case outcome: mean of (OpenIBIS-R − recorded BIS) over the case's paired values.

## Hypotheses and tests
- **H1 (primary): agent offset.** Per-case mean difference is higher under TIVA than under volatile anaesthesia. Effect: difference in group medians with a 95% bootstrap CI (5,000 resamples of cases within each group, seed 0). Test: one-sided Mann–Whitney U, α = 0.05.
- **H2 (secondary): depth.** Within TIVA cases with at least 300 paired values in both bands, the mean difference is larger at recorded BIS < 40 than at 40–60. One-sided Wilcoxon signed-rank, α = 0.05.
- **H3 (secondary): mechanism.** At matched recorded BIS, component 2 (`c_general_db`, power at about 40–47 Hz relative to mean 0.5–47 Hz power) is higher under TIVA than under volatile. Per case, the mean `c_general_db` over paired times with recorded BIS 30–50, in cases with at least 300 such values; one-sided Mann–Whitney U, α = 0.05; difference in medians with bootstrap CI as for H1.
- H2 and H3 are tested only if H1 is supported; all three results are reported whatever happens.

## Descriptive only
- Bias and 95% limits of agreement by agent (case as the unit), and the band breakdown (< 40, 40–60, 60–80, > 80) for both agents.
- For H3: the split of component 2 into its numerator (40–47 Hz power) and denominator (0.5–47 Hz power) at matched BIS, as in `vitaldb_spectra_by_agent.md`.
- Proportion of paired time with OpenIBIS-R 40–60 while OpenBSR > 0, and while OpenBSR ≥ 5%, by agent (cf. Aydin et al. 2026; Ebensperger et al. 2026).
- Per-case difference against mean propofol Ce (TIVA) and mean MAC (volatile), Spearman.
- **Neuromuscular block (added 31 Dec 2026 at Connor's suggestion, before freezing):** total rocuronium and vecuronium from VitalDB's clinical table (`intraop_rocu`, `intraop_vecu`), per kg and per hour of surgery, by agent; and the per-case difference against rocuronium mg/kg/h within each agent, Spearman. VitalDB records totals only (no timing, no train-of-four), so this is a crude proxy for block during the recording. Background: in the 12 Connor cases every case had rocuronium, at similar doses under both agents (median 1.28 vs 1.04 mg/kg total), whereas Connor's own TIVA reference cases were mostly unparalysed neuromonitoring cases.

## What would count against the finding
H1 not significant, or a difference in medians below 5 points (the threshold set in the first test). H3 not supported would mean the earlier mechanism did not reproduce. Each will be reported as plainly as a positive result.

## Limits
One dataset (single centre, Seoul); VitalDB's 128 Hz BIS recordings have reduced bandwidth (Schuller et al. 2022); the BIS model and engine version are not recorded; agent classified from drug tracks, so mixed techniques are excluded; no reference for consciousness, so the test concerns agreement with BIS only, not depth of anaesthesia.

## Process
1. Project lead reviews this draft; changes made here before freezing.
2. Freeze: this file updated to "Frozen" and committed; ideally also deposited on OSF with the same text before the draw.
3. Draw script committed, then run once; draw record committed.
4. Scoring script committed, then run once; results appended below without changing the plan.

*Data: VitalDB (Lee HC et al., Sci Data 2022;9:279, doi:10.1038/s41597-022-01411-5), CC BY 4.0.*
