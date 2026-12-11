# Pre-registration: OpenIBIS-R offset under propofol TIVA vs volatile anaesthesia (VitalDB)

*Written and committed 11 Dec 2026, **before** any of the confirmation cases below were processed. Exploratory programme, not the formal validation; no statistician review. Any deviation from this plan will be reported as a deviation.*

## Where the hypothesis came from
In the first 15 VitalDB cases (`vitaldb_exploratory_run.md`), every case maintained with propofol TIVA (8) had a mean OpenIBIS-R minus BIS difference of +7 to +24, and every case maintained with a volatile agent (7) had −6 to +4. Under TIVA the difference grew as BIS fell (about +21 when BIS < 40, +12 at 40–60, +4 at 60–80); under volatile it was near zero at every level. These 15 cases generated the hypothesis, so they are **excluded** from the test.

## Sample
- Eligible: VitalDB cases with `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI`, excluding the 15 already seen (5,852 cases).
- 30 cases drawn with `numpy.random.default_rng(2027).choice(eligible, 30, replace=False)`, sorted: 53, 59, 188, 535, 580, 710, 798, 941, 1812, 1894, 2434, 2450, 2850, 3030, 3158, 3209, 3467, 3573, 3958, 4016, 4150, 4355, 4496, 4514, 4622, 4685, 5437, 5729, 5848, 6144.
- No replacement of cases. Cases that fail to process, or whose maintenance is classed "mixed/unclear", are reported and excluded from H1.

## Fixed methods (unchanged from the exploratory run)
- Pairing, SQI ≥ 50, segmenting and OpenIBIS-R exactly as `oam/vitaldb_compare.py` at the commit that adds this file.
- Maintenance class from `analysis/vitaldb_offset_explore.py` `classify()`: **volatile** if Primus MAC ≥ 0.3 for more than half the paired time; **TIVA** if propofol effect-site concentration (Orchestra PPF20_CE) > 1 µg/ml for more than half the paired time and MAC < 0.3 for more than half; otherwise **mixed/unclear**.
- Per-case outcome: mean of (OpenIBIS-R − recorded BIS) over the case's paired values.

## Hypotheses and tests
- **H1 (primary).** Per-case mean difference is higher in TIVA cases than in volatile cases. One-sided Mann–Whitney U, α = 0.05. Effect size: difference in medians with a 95% bootstrap CI (5,000 resamples of cases within each group, seed 0). Requires at least 5 cases in each group; if not, H1 is reported as untestable.
- **H2 (secondary).** Within TIVA cases with at least 300 paired values in both bands, the mean difference is larger when BIS < 40 than when BIS is 40–60. One-sided Wilcoxon signed-rank, α = 0.05.
- **Descriptive only:** the same band breakdown for volatile cases; correlation of per-case difference with mean propofol Ce (TIVA) and mean MAC (volatile).

## What would count against the hypothesis
H1 not significant, or a difference in medians below 5 points. Either result will be reported as plainly as a positive one.

## Results (added 11 Dec 2026, after the run; plan above unchanged)

Run at commit `9f623a8`. Raw outputs in `results/offset_confirm/` on the machine that ran it (git-ignored).

- **Processed:** 29 of 30. Case 188 failed: the track index lists `BIS/EEG1_WAV` but its `.vital` file has no such track. Excluded, as the plan allows; no replacement.
- **Classes:** 22 TIVA, 6 volatile, 1 mixed/unclear (excluded from H1).
- **H1 supported.** Per-case mean OpenIBIS-R minus BIS: TIVA median +8.1 (n = 22), volatile median +0.8 (n = 6); difference 7.3 points (95% bootstrap CI 3.4 to 12.0); Mann–Whitney one-sided p = 0.0013. The difference exceeds the 5-point threshold set above.
- **H2 supported.** In 18 TIVA cases with enough data in both bands, median difference +14.6 when BIS < 40 vs +6.6 at BIS 40–60; Wilcoxon one-sided p = 4 × 10⁻⁶.
- **Descriptive.** Mean difference by BIS band, TIVA: +13.6 (<40), +6.7 (40–60), +2.2 (60–80), +4.5 (>80). Volatile: +2.7, −1.0, +0.5, +5.4. Per-case difference vs mean propofol Ce (TIVA): Spearman ρ = 0.09. Vs mean MAC (volatile): ρ = 0.66, but only 6 cases.

**Reading.** On VitalDB, OpenIBIS-R agrees closely with the recorded BIS under volatile maintenance, and reads higher under propofol TIVA, increasingly so at deeper levels. The effect is smaller than in the 15 cases that suggested it (median difference 10.9 there), as expected when a hypothesis is tested on fresh data. It is not universal: three of the 22 TIVA cases had a mean difference at or below +0.3.

**Not established.** Why. Candidate explanations, none tested: the commercial BIS engine handles propofol's EEG pattern differently from Connor's reimplementation; Connor's reference recordings may have been mostly volatile anaesthetics; or something specific to VitalDB's BIS module or engine version. Propofol dose itself didn't explain it (ρ = 0.09). The obvious next step is a spectral comparison of TIVA and volatile epochs at matched recorded BIS. *(Done 11 Dec 2026: see [vitaldb_spectra_by_agent.md](vitaldb_spectra_by_agent.md). The gap comes entirely from OpenIBIS-R component 2, mostly because TIVA EEG has less slow-wave power at the same recorded BIS.)*

**Implication for OAM.** Any claim of OpenIBIS-R agreement with BIS needs to be reported by maintenance agent. UK practice uses both, so OAM-DATA should stratify recruitment by TIVA vs volatile (it already plans to) and analyse them separately. No change to OpenIBIS-R is proposed on this evidence.
