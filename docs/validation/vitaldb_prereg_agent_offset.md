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
