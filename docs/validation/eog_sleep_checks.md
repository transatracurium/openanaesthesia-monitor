# Ocular-artefact removal checked on open sleep data (13 Dec 2026)

Exploratory. Nothing was tuned on these data. Sleep is not anaesthesia: these check the
cleaning step (`oam/eog.py`) and the slow-wave definition, not the depth stage.

## Data
- **Sleep-EDF Expanded** (PhysioNet, ODC-By 1.0): sleep-cassette, night 1 of subjects 0–19.
  EEG Fpz–Cz and a single horizontal EOG, 100 Hz. Kemp et al., IEEE TBME 2000.
- **HMC sleep staging database** v1.1 (PhysioNet, CC BY 4.0): SN001–SN018 (17 recordings; SN014
  withdrawn by the database). EEG F4–M1, O2–M1, AASM EOG E1–M2 (below one eye) and E2–M2 (above
  the other), 256 Hz, AASM staging. Alvarez-Estevez & Rijsman, PLoS ONE 2021;16:e0256111.
- All files checked against PhysioNet's SHA-256 lists.

## Findings
1. **Horizontal EOG does not reach the midline frontal electrode.** Sleep-EDF: correlation of
   Fpz–Cz with horizontal EOG in 0.3–4 Hz was −0.04 in wake (example SC4091); the regression
   correctly learned coefficients near zero (|b| ≤ 0.06 in 19/20 nights) and changed nothing.
   Horizontal movements of the two eyes cancel at the midline.
2. **Separate EOG electrodes as regressors remove cortex.** HMC, F4 regressed on E1 and E2
   separately: delta power kept 92% in wake but only **81% in N3**. F4's correlation with the
   EOG electrodes was higher in N3 (0.31/0.40) than in wake (−0.03/0.18): much of what F4 shares
   with electrodes near the eye is cortical slow activity, and the 40 µV gate does not exclude it.
3. **The difference between above- and below-eye electrodes fixes this.** Regressing F4 on
   E2 − E1: delta power kept W 95%, N1 97%, N2 98%, **N3 97%**, REM 92% (most removed in REM,
   when the eyes move most). Gating on anticorrelation between E1 and E2 added nothing (W 94%,
   N3 97%). Vertical eye movements drive above- and below-eye electrodes in opposite
   directions; cortical slow waves drive both the same way.
4. **The VEOG electrode above the eye must be dedicated, not Fp1.** Fp1 − IO is mostly cortical
   signal; in a synthetic paralysed-anaesthetised test it removed > 50% of cortical delta
   (`tests/test_eog.py::test_fp1_as_supraorbital_would_remove_cortex`). Montage changed
   accordingly: a supraorbital (SO) electrode is added to the core.
5. **In sleep-lab wake, most frontal slow activity is not ocular.** Even good cleaning lowered
   wake delta power only ~5%. The bigger problem is the depth stage's definition of "delta":
   delta ≥ 50% of 0.5–15 Hz power is met by almost any EEG because of its 1/f shape (HMC: 69% of
   wake epochs and 100% of N3 epochs "slow-wave" by that rule). An **amplitude criterion** —
   share of each 30 s epoch covered by 0.5–2 Hz waves ≥ 75 µV peak-to-peak (the AASM N3
   definition) — separated far better: ≥ 20% coverage in 24% of wake epochs vs 53% of N3
   epochs (median coverage 0 vs 0.22). Kugler's "delta x% of the time" is a visual, amplitude
   criterion; the depth stage should use one.

## Changes made
- `oam/eog.py`: VEOG = SO − IO with a dedicated supraorbital electrode; documentation of all
  of the above. HEOG = LOC − ROC unchanged.
- ~~Core montage: Fp1, Fp2 (EEG); LOC, ROC, SO, IO (EOG); M1 reference; Fpz bias.~~
  **Superseded 14 Dec 2026 (A. Humphreys): no extra electrodes may be necessary.** Core = the
  frontal EEG pair with reference and ground only. EOG (LOC, ROC, SO, IO) and occipital
  (O1, O2) electrodes are optional extras; EOG subtraction may improve the signal when fitted
  but must never be a required step. Blinks and eye movements are handled first by amplitude
  rejection (they are roughly an order of magnitude larger than EEG).

Scripts: `analysis/sleepedf_eog_check.py`, `analysis/hmc_eog_check.py` (results in `results/`,
not committed).
