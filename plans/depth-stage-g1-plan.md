# Gate G1 pre-registration: ocular activity versus slow waves on one frontal channel (HMC)

*Written 14 Dec 2026 by Claude Fable 5.2 for Dr Alice Humphreys. Committed to `main` before any test night was downloaded or opened. It implements gate G1 of `plans/depth-stage-fable-response.md` (§4.1, §4.2, §4.4, §4.6). Exploratory method development; sleep is not anaesthesia; nothing here is clinical validation.*

## 1. Question

Can `detect_waves`, `shape_label` and the run rule (response §2.3, §2.4, §2.8) tell ocular activity from cortical slow waves on a single frontal channel, without EOG, well enough to continue to gate G2?

## 2. Fixed constraints

- EMG and eye movements are never evidence of state. Ocular-type and step-type waves and movement bursts are **removed as data**, from numerator and denominator alike.
- No extra electrodes are required. The detector sees **one channel only: EEG F4-M1**. The EOG channels are used only to build the reference labels and the stress channel of §6; the detector never reads them.
- Nothing above 20 Hz changes a stage. The 25–45 Hz envelope only deletes samples.

## 3. Data and split

- **Database:** HMC sleep staging v1.1 (Alvarez-Estevez & Rijsman, *PLoS ONE* 2021;16:e0256111; PhysioNet, CC BY 4.0). 151 recordings, SN001–SN154 (SN014, SN064 and SN135 do not exist). 256 Hz; AASM stages in 30 s epochs.
- **Source and integrity:** `physionet.org` is not reachable from the build environment, so files are taken from PhysioNet's own open-data bucket, `physionet-open.s3.amazonaws.com/hmc-sleep-staging/1.1/`. Every `.edf` and `_sleepscoring.txt` is checked against `SHA256SUMS.txt` from the same bucket before use. SHA-256 of `SHA256SUMS.txt`: `8089d591e654e8a312012c173a12173251929d522d7955064fa4cae223715db7`; of `RECORDS`: `4fbc32e2fe8f1e7ee3d98da3ea65a8278f9322408ed8501abc27a8e93e44d00b`. This shows the files match PhysioNet's published list; it is not an independent check of the list itself.
- **Split** (`analysis/hmc_g1_split.json`):
  - Development, already examined by the project: SN001–SN018 (17 nights).
  - Development, drawn: `numpy.random.default_rng(20261214).choice(remaining, 50, replace=False)` on the 134 remaining names in sorted order.
  - **Test, locked: the other 84 nights.** (The response said 83; it assumed SN014 existed.)
- **Lock:** `analysis/hmc_g1.py` refuses to download or score a test night until `analysis/hmc_g1_frozen.json` exists. That file is committed, with the frozen parameters, before the test set is fetched.
- **What had been opened when this was written:** `RECORDS`, `SHA256SUMS.txt`, and development nights SN001 and SN002 (to read channel labels and to look at the EOG signals when writing §5). No test night.

## 4. What is run

- F4-M1, resampled from 256 to 128 Hz (`scipy.signal.resample_poly`, 1:2), in µV as recorded. No baseline scaling.
- The chain in `oam/slowwave.py`: hard faults, movement-burst deletion, `detect_waves` on 0.5–4 Hz, `shape_label` on 0.5–30 Hz, the run rule, then coverage fractions `c_any`, `c_high`, `c_E` and the slow-wave part of `raw_stage`.
- **Not tested here:** the bilateral agreement rule (HMC has one frontal channel), theta, beta, burst suppression, and the 60 s display rule. G1 therefore scores the **raw** stage, which is the stricter reading.
- **Windows:** each scored 30 s epoch gives three 20 s windows, starting at 0, 5 and 10 s. An epoch "reaches D0 or deeper" if any valid window has `c_high ≥ 0.10` or `c_E ≥ 0.80`. An epoch is INVALID if all three windows are INVALID (usable time < 50%).
- **All scored epochs of the recording are used**, including wake before lights-off and after lights-on, which is closer to a theatre patient than wake in the dark.

## 5. Reference labels (fixed now)

**AASM stage:** the technician's label for each 30 s epoch (W, N1, N2, N3, R).

**EOG-defined ocular event:** from the two EOG channels at 128 Hz, each band-passed 0.5–10 Hz (2nd-order Butterworth, zero phase), with `d = E2 − E1` (the M2 reference cancels):

1. a local maximum of `|d|` of at least **100 µV**, at least 0.3 s from any larger maximum (`scipy.signal.find_peaks`, `height=100`, `distance=0.3 s`);
2. at that sample the two electrodes are **in antiphase and each carries 25–75% of `d`** (`0.25 ≤ −E1/d ≤ 0.75`).

Rule 2 is what makes this ocular: eye rotation drives the electrode above one eye and the electrode below the other in opposite directions, whereas frontal slow waves reach both with the same sign. On SN001 and SN002 this gave 3–7 events per minute in W and R and almost none in N3.

- An event is **visible at F4** if its peak sample lies inside a detected slow-band wave of at least 40 µV peak-to-peak on F4-M1, whatever its label.
- An event is **accepted as cortical** if that wave is counted as cortical by the chain (CANDIDATE, in a run, not deleted).

**Known weakness of the reference.** F4 is not a frontopolar site. On SN001 and SN002 the F4 deflection at an event was only 10–17% of `d`, so most events will not be visible at F4, and some "visible" events will be cortical waves that merely coincide with an eye movement. That biases P1 towards failure, not towards passing. The stress channel of §6 addresses the opposite weakness, that F4 is too easy.

## 6. Endpoints

Decisions use the point estimates on the 84 test nights. Each is reported with a 95% interval from a cluster bootstrap over nights (2,000 resamples, seed 20261214).

### Primary: all four must be met to pass G1

| # | Endpoint | Pass |
|---|---|---|
| P1 | Of EOG-defined ocular events in **W** epochs that are visible at F4, the share accepted as cortical | **≤ 2%** |
| P2a | Of valid **W** epochs, pooled, the share reaching raw D0 or deeper | **≤ 3%** |
| P2b | Of nights with at least 10 valid W epochs, the share in which more than 10% of valid W epochs reach raw D0 or deeper | **≤ 10%** |
| P3 | Over all **N3** epochs, seconds of ≥ 75 µV, 0.5–2 Hz waves kept by the guarded chain, divided by seconds of such waves found by the unguarded detector (zero-crossing detection and hard-fault mask only). Time in INVALID windows counts as not kept | **≥ 85%** |

P1–P3 are the response's §4.4 G1 criteria, made operational. The thresholds are unchanged.

### Secondary: reported, with stated bounds, not gate-deciding

| # | Endpoint | Bound |
|---|---|---|
| S1 | P1 computed over all W ocular events, visible or not, and separately for R | report |
| S2 | INVALID epochs | W ≤ 30%; N3 ≤ 10% |
| S3 | Share of N1, N2, N3 and R epochs reaching raw D0 or deeper; N3 epochs with guarded `c_high ≥ 0.20` against unguarded | report |
| S4 | **Frontopolar stress channel.** `F4 + 0.5 × (E2 − E1)`, the EOG difference taken unfiltered at 128 Hz, puts real eye movements and blinks on real EEG at roughly half their EOG size, as a rough stand-in for Fp1/Fp2. P1, P2a, P2b and P3 are recomputed on it | P1 ≤ 2%, P2a ≤ 3%, P2b ≤ 10%, P3 ≥ 85%; INVALID as S2 |
| S5 | Counts of waves by label (OCULAR, STEP, MOVEMENT, ISOLATED, cortical) by stage | report |

S4 was added in this plan; it is not in the response. It is secondary because it is a constructed signal, and `E2 − E1` carries a little cortical activity (the project found about 3% of N3 slow-wave power). A pass on P1–P3 with a failure on S4 will be reported as "passes on F4, unproven for frontopolar sites", not as a clean pass.

## 7. Development and freeze

- Parameters that may be tuned on the 67 development nights: every (O) value in `SlowWaveParams` (response §2.7 rows 7, 21, 22, 24, 25, 26, and the amplitude limit, padding and background-window values the response left open), except those in the next line.
- **Not tuned:** the 75 µV / 0.5–2 Hz and 100 µV / 0.5–3 Hz wave definitions, the 0.10 / 0.30 / 0.50 / 0.80 stage boundaries, the 20 s window, the reference labels of §5, and the endpoints of §6.
- The response's pseudo-code lets any abutting waves form a run. Because zero-crossing detection makes neighbouring waves abut almost everywhere, the run rule needs a minimum size for run members (`run_member_min_pp`, starting at 40 µV). This is a development parameter and will be reported as a departure from the pseudo-code.
- **Freeze:** the final parameters become the defaults in `oam/slowwave.py` and are written to `analysis/hmc_g1_frozen.json`. That commit is pushed to `main` before the first test night is fetched. Its hash is quoted in the results.
- **One pass over the test set.** If a software fault (crash, unreadable file, plainly wrong unit) is found during the test run, it may be fixed and the run repeated; the fix is listed in the write-up. No parameter, reference label or endpoint changes after the freeze.
- Nights with a missing channel or unreadable scoring are excluded and listed. No other exclusions.

## 8. Stopping rule (response §4.6)

- **Pass:** proceed to G2 planning. A G1 pass says nothing about anaesthesia, theatre artefact or the bilateral rule.
- **Fail on any primary endpoint:** report it as a failure. No second attempt on these 84 nights. The fixed-rule detector is then not sufficient on one frontal channel; the options (the auditable logistic regression of response §5, or taking the optional-electrode question back to the project lead) are a decision for the project lead, and need a new test set.

## 9. Outputs

- Code: `oam/slowwave.py`, `tests/test_slowwave.py`, `analysis/hmc_g1.py`.
- Write-up: `docs/validation/depth_stage_g1_hmc.md`. Summary: `plans/depth-stage-g1-results-summary.md`.
- Recordings and everything under `results/` stay out of the repository.
