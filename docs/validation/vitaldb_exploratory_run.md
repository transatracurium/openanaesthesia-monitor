# OpenIBIS-R on VitalDB: how to run the exploratory comparison

*Draft, 10 Dec 2026; first real run 11 Dec 2026 (see the end of this page).*

This is a worked example of Design A in the [alpha test strategy](OAM_alpha_test_strategy_0.1_draft.md) (section 7.2: the same EEG goes to both algorithms, so differences come from the algorithm), using open data. **It is exploratory, not the validation.** Parameters were chosen by the developer, there is no pre-registered protocol, and no statistician has reviewed the analysis. Do not adjust OpenIBIS-R on these cases and then present them as test data (strategy section 8).

## Run it

```bash
pip install -r requirements.txt          # includes vitaldb (MIT), which reads .vital files
python -m oam.vitaldb_compare --n 15 --seed 2026 --out results/vitaldb_explore
```

This downloads the VitalDB track index, finds every case with `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI`, draws 15 at random (seed 2026), downloads those cases' `.vital` files (tens of MB each) and writes `results/vitaldb_explore/report.md`, `summary.json`, `per_case.csv`, `bland_altman.png` and `traces.png`. Downloads are cached in `~/.cache/oam/vitaldb` (or `$OAM_VITALDB_CACHE`, or `--cache DIR`), with a SHA-256 for each file in `checksums.json`. `results/` is git-ignored: do not commit VitalDB data or outputs that contain it.

Other commands:

```bash
python -m oam.vitaldb_client find --require BIS/EEG1_WAV,BIS/BIS,BIS/SQI --limit 20   # eligible case IDs
python -m oam.vitaldb_client fetch 1 2 3                                              # download only
python -m oam.vitaldb_client info 1                                                   # what a case contains
python -m oam.vitaldb_compare --cases 1 2 3 --out results/x                           # chosen cases
python -m oam.vitaldb_compare --vital-files a.vital --out results/x                   # local files
```

## What it does

Per case (`oam/vitaldb_compare.py`):
1. Reads `BIS/EEG1_WAV` at its native 128 Hz, in µV, and the monitor's `BIS/BIS`, `BIS/SQI` and `BIS/SR` tracks from the case's `.vital` file. All tracks in a `.vital` file share one clock. (The official `vitaldb` package marks the older per-track CSV endpoint as deprecated and says it could be offset by a per-case constant, so it isn't used.)
2. Splits the EEG at missing samples. Each contiguous segment of at least 180 s runs through the streaming engine from a fresh start with its 120 s warm-up. No gap filling, so no OpenIBIS-R value depends on data from both sides of a gap.
3. Pairs each recorded BIS value at time *t* with the latest valid OpenIBIS-R epoch whose data end at or before *t* (within 1 s).
4. Excludes pairs where SQI < 50, the recorded BIS is outside 0–100, or there is no valid OpenIBIS-R value, and counts each reason.
5. Estimates how far the recorded BIS lags OpenIBIS-R by cross-correlation (±60 s, 1 s grid). This is reported separately; agreement is computed at zero lag (strategy 7.3).

Pooled (`oam/agreement.py`, all checked against hand-worked examples in `tests/test_agreement.py`):
- Bland–Altman bias and 95% limits of agreement for repeated measures, case as the unit (Bland & Altman 2007, variance components), with 95% CIs from a bootstrap that resamples whole cases.
- Pearson r pooled and per case.
- Clinical-band agreement (<40, 40–60, 60–80, >80): confusion matrix, exact agreement, linear weighted kappa.
- Pk (Smith, Dutton & Smith 1996) for OpenIBIS-R predicting the recorded BIS band, per case and pooled (strategy 7.4a (b)). Implemented in OAM rather than via pk4adi, whose licence is unchecked.

Every output records the git commit, whether `oam/` had uncommitted changes, package versions, parameters, case IDs, the random seed and each file's SHA-256 (strategy 8).

## Things to check on the first real run

- **Units and scaling.** The code assumes `BIS/EEG1_WAV` is in µV; the unit read from the file is in the report. OpenIBIS-R's suppression test uses ±5 µV, so a scaling error would show up as wrong burst suppression.
- **Sample rate.** The engine refuses anything but 128 Hz.
- **Lag.** OpenIBIS-R itself responds slowly: on a synthetic awake-to-anaesthetised step its output is halfway across about 18 s after the change, because of its 30 s and 63 s windows. So the recorded BIS can lead OpenIBIS-R (a negative lag here) without any alignment error. A lag at the ±60 s search limit means the estimate failed for that case, not that the lag is 60 s.
- **The monitor's own artefact handling.** The recorded BIS comes from a commercial module with smoothing and artefact rejection that OpenIBIS-R lacks; differences during diathermy or muscle activity are expected.
- **Which BIS engine.** VitalDB doesn't record the monitor's BIS engine version here, so this comparison can't separate algorithm generations.

## Known limits

- VitalDB is one centre and one population (Lee et al. 2022), so results may not transfer.
- SQI threshold, pairing tolerance, minimum segment length and band edges are provisional OAM choices, for the Algorithm Governance Board to confirm.
- Pk here ranks the recorded BIS band, not clinical state.

## Licence and attribution

VitalDB data are licensed CC BY 4.0. Anything published from these outputs must credit VitalDB (Lee HC et al., Sci Data 2022;9:279, doi:10.1038/s41597-022-01411-5), link the licence and say what was changed. Don't attempt to re-identify anyone in the data.

## First run: 11 Dec 2026 (15 random cases, seed 2026, commit 19da184)

Exploratory, not validation. Outputs are in `results/vitaldb_explore/` on the machine that ran it, not in the repository.

- 5,867 cases have `BIS/EEG1_WAV`, `BIS/BIS` and `BIS/SQI`. In the 15 sampled, the EEG was in µV at 128 Hz as expected; 149,939 paired values after excluding SQI < 50.
- **Bias** (OpenIBIS-R minus BIS) +6.7 (95% CI 1.2 to 12.8); **limits of agreement** −20.2 to +33.7 (case as unit).
- **Correlation** pooled 0.59; per case median 0.63 (range 0.23 to 0.93). Five cases had r ≥ 0.92; four had r < 0.4.
- **Pk** for OpenIBIS-R ranking the recorded BIS band: per case median 0.81 (0.52 to 0.95). Exact band agreement 53.5%, linear weighted kappa 0.37.
- **Lag:** recorded BIS leads OpenIBIS-R by a median 11 s, consistent with OpenIBIS-R's own slower windows. Two cases hit the ±60 s limit (estimate failed).

What the traces show (first four cases):
1. **Sustained upward offset at deeper levels.** In some long stretches the recorded BIS sits at 25–40 while OpenIBIS-R reads 45–65 (case 169, 20–55 min; case 1142, 35–93 min). The confusion matrix agrees: about 28,000 pairs with BIS < 40 had OpenIBIS-R 40–60.
2. **Brief upward spikes in OpenIBIS-R** that the recorded BIS doesn't show (case 517, case 1142). These look like artefact, probably diathermy or muscle activity, which the commercial monitor rejects and OpenIBIS-R doesn't.
3. Elsewhere the two track closely, including induction and emergence.

For comparison, Wehrman et al. (BJA 2025) reported r = 0.675 between OpenIBIS and a BIS Vista replaying volunteer EEG.

**Follow-up (11 Dec 2026):** the offset is mainly a propofol TIVA effect. It was found in these 15 cases and then confirmed on 29 fresh cases under a pre-registered plan: OpenIBIS-R reads a median 7 points higher than BIS under TIVA, and agrees under volatile anaesthesia. See [vitaldb_prereg_agent_offset.md](vitaldb_prereg_agent_offset.md).

Original next questions (don't tune on these 15 cases; use a fresh sample to test any change):
- Does the deep-level offset coincide with the BIS monitor's burst suppression (`BIS/SR`), its EMG, or a particular drug (volatile vs TIVA)? Pull SR, EMG and the case's anaesthetic from `/cases`.
- Which BIS engine and module VitalDB recorded from; Connor's reference was BIS Vista.
- Whether a simple artefact rejection would remove the spikes, as a pre-registered change tested on new cases.
