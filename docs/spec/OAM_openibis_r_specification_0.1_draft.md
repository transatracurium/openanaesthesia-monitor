# OpenIBIS-R: Algorithm Specification (v0.1 draft)

Algorithm lifecycle stage: **Specification** (ALG-LC-002). Risk class: **B**, clinical decision support (governance document §2.10.5). Research use only.

This document specifies what OAM's OpenIBIS implementation computes. It was written from the code in `oam/openibis.py` (version 0.2.0-alpha1) and from the published listing it implements. Where the two could differ, the open items in §10 say so. OpenIBIS-R is the name used in the OAM documents for OAM's implementation of OpenIBIS.

## 1. Provenance and labelling

OpenIBIS is the open reimplementation of the BIS algorithms by Connor [3]. OpenIBIS-R is OAM's Python implementation of that published listing. Both are **approximations** of a proprietary index, not that product, and shall be labelled as such (PHIL-009). The published agreement with the native monitor is r = 0.94 and a Bland-Altman difference of 2.62 ± 12.0 over about 260,000 paired values from 12 patients, with 96.9% of values inside the matching clinical band [3]. OAM has not reproduced that agreement itself.

## 2. Purpose, physiological basis and limits (ALG-LC-001 summary)

- **Intended purpose:** produce a single 0–100 index of hypnotic depth from frontal EEG, with every contributing quantity visible, for research and algorithm development.
- **Physiological basis:** the index combines (a) the fraction of time the EEG is suppressed, (b) the balance of 30–47 Hz power against 11–20 Hz power, (c) the concentration of very-high-frequency power, and (d) low-frequency power relative to mid-band power [3].
- **Known hazards:** the 30–47 Hz band overlaps the EMG spectrum, so muscle activity or neuromuscular blockade can move the score [3]; the algorithm has no artefact rejection; it was developed on 12 adults under customary anaesthesia, so generalisation to children, the very old or atypical agents (for example ketamine, dexmedetomidine) is untested.

## 3. Inputs

| Item | Requirement |
|---|---|
| Signal | One channel of EEG in microvolts |
| Sampling rate | Exactly 128 Hz. OAM resamples from the acquisition rate before the algorithm (`oam/resample.py`). |
| Content | Artefact-free EEG. Artefact handling belongs upstream of the algorithm (§8). |
| Montage | Not defined by the algorithm. A frontal derivation is assumed. The montage changes the output and shall be recorded with it (PHIL-004). |
| Channels | One engine instance per channel (for example left and right). |

## 4. Outputs

One result per 0.5 s hop (one epoch). Each result carries every intermediate quantity (PHIL-002).

| Field | Meaning |
|---|---|
| `depth` | The index, 0–100 |
| `bsr` | Burst-suppression ratio, % (0–100) |
| `c_sedation_db` | Component 1, dB |
| `c_general_db` | Component 2, dB |
| `c_lowmid_db` | Component 3, dB |
| `sedation_score`, `general_score`, `bsr_score` | Component scores before mixing |
| `general_weight`, `bsr_weight` | Mixing weights |
| `mixed_score` | Score after the sedation/general mix, before the burst-suppression mix |
| `epoch_suppressed` | This epoch's 1 s segment stayed within ±5 µV |
| `psd_available` | False if burst suppression was seen recently, so this epoch has no spectrum |
| `sawtooth` | The K-complex detector fired and low frequencies were attenuated |
| `n_window_epochs` | Spectra contributing to the 30 s statistics |
| `valid` | Past warm-up, finite, and not inside an invalidation hold (§8) |
| `psd` | The 128-bin power spectrum in µV², NaN if unavailable |

## 5. Method

Notation: epoch *n* is numbered from 1. The sample at index *i* is *x[i]* (raw, in µV) and *h[i]* is its high-pass-filtered value. All frequencies are in Hz and bins are 0.5 Hz wide.

### 5.1 Pre-filter

A causal second-order Butterworth high-pass filter with a 0.65 Hz cut-off is applied to the 128 Hz signal, giving *h*. The filter state is carried across blocks. The burst-suppression and sawtooth steps use the raw signal *x*; the spectrum uses *h*.

### 5.2 Timing

Epoch *n* needs samples up to index 64*n* + 544. It is emitted as soon as that sample arrives, so the data end time of epoch *n* is (64*n* + 544) / 128 s. The 2 s spectral epoch ends 0.25 s before the 1 s burst-suppression segment.

### 5.3 Burst suppression

1. Take the 1 s (128-sample) segment of the raw signal starting at sample 64*n* + 416.
2. Remove its linear trend.
3. The epoch is *suppressed* if every sample of the detrended segment lies within ±5 µV.
4. BSR is the percentage of suppressed epochs among the last 126 epochs (63 s).

### 5.4 Spectrum

A spectrum is computed for epoch *n* only if *n* ≥ 4 and none of the last four epochs was suppressed.

1. Take the 2 s (256-sample) epoch of the filtered signal *h* starting at sample 64(*n* + 4).
2. Remove its linear trend and multiply by a symmetric Blackman window *w*.
3. Take the FFT and keep bins 0 to 127 (0 to 63.5 Hz).
4. Power spectrum: `P[k] = 2 |F[k]|² / (256 · Σ w²)` in µV².

If a spectrum is not computed, the epoch contributes nothing to the 30 s window (its row is NaN).

### 5.5 K-complex (sawtooth) detector

On the same 2 s epoch of the **raw** signal:

1. Build a template of 64 samples: 59 zeros followed by the ramp 1, 2, 3, 4, 5. Standardise it to zero mean and unit standard deviation. Also use its time reverse.
2. For each of the 192 positions of a 64-sample sliding window, compute the window variance *v* and the squared correlation *m* of the window with each template (the larger of the two is used).
3. Positions with *v* ≤ 10 µV² score 0; otherwise the score is *m* / *v*.
4. The detector fires if the largest score exceeds 0.63.

When it fires, the epoch's power spectrum is multiplied bin by bin by a suppression filter that attenuates frequencies below 6 Hz: `S(f) = g(f)²`, where *g* rises linearly from 0 at 0 Hz to 0.25 at 3 Hz, and from 0.25 at 3 Hz to 1 at 6 Hz, and is 1 above 6 Hz.

### 5.6 The 30 s window

Statistics use the most recent 60 epochs (30 s). Rows without a spectrum are dropped. Let *W* be the remaining rows (*n_window_epochs* of them). If there are none, all three components are undefined (NaN).

Bands are sets of bins: *mid* = 11–20 Hz, *high* = 30–47 Hz, *low* = 0.5–4 Hz, both ends included.

**Mid-band reference.** Convert *W* to decibels (10 log₁₀ of power), average over epochs for each bin of the mid band, then take the mean of the bins at or above the median of those values.

**Component 1 (sedation), dB:** the mean dB power over the high band, over all epochs and bins, minus the mid-band reference.

**Component 3 (low/mid), dB:** the mean dB power over the low band, over all epochs and bins, minus the mid-band reference.

**Component 2 (general anaesthesia), dB:** for each epoch compute

- `vh = sqrt( mean(P[39.5…46.5] · P[40…47]) )`, the root of the mean of products of 15 pairs of bins, 39.5–46.5 Hz paired with 40–47 Hz, and
- `wh = sqrt( mean(P[0.5…46.5] · P[1…47]) )`, the same over 93 pairs, 0.5–46.5 Hz paired with 1–47 Hz. In both, each pair is two neighbouring bins, 0.5 Hz apart.

Then take 10 log₁₀(vh / wh) for each epoch and compute its trimmed mean with 50% trimming (the middle half of the sorted values is averaged).

### 5.7 Mixer

Let `interp(x; xs → ys)` be piecewise-linear interpolation with the input clamped to the range of `xs`, and let *c1*, *c2*, *c3* be the three components and *B* the BSR in %.

```
sedation_score = 104.4 - 49.4 / (1 + exp((c1 + 13.9) / 5.29))

general_score  = interp(c2; [-60.89, -30] -> [-40, 43.1])
               + [61.3 - 72.6 / (1 + exp((c2 + 24.0) / 3.55))] * (c2 >= -30)

bsr_score      = interp(B; [0, 100] -> [50, 0])

general_weight = interp(c3; [0, 5] -> [0.5, 1]) * (general_score < sedation_score)
bsr_weight     = interp(B; [10, 50] -> [0, 1])

mixed          = sedation_score * (1 - general_weight) + general_score * general_weight

depth          = interp(mixed; [-40, 10, 97, 110] -> [0, 10, 97, 100]) * (1 - bsr_weight)
               + bsr_score * bsr_weight
```

The constant 43.1 is taken from the published listing. A third-party repository that implements the same algorithm appears to contain a typo for it (see §10).

## 6. Assumptions and operating limits

- Input is artefact-free EEG at exactly 128 Hz, in µV.
- The first 120 s of a recording are warm-up: the filter and the 63 s burst-suppression window have not filled. `valid` is False until 120 s.
- The effective lag of the score is dominated by the 30 s and 63 s windows, not by the 0.5 s hop.
- Frequencies above 47 Hz do not enter the index, and 50 Hz mains lies outside the 0.5–47 Hz band. EMG, diathermy and movement are not addressed.
- When every epoch in the 30 s window is suppressed, no spectrum remains, the components are undefined, and the score reduces to the burst-suppression term. This follows the listing's use of min/max functions that ignore NaN, and it is reproduced deliberately.
- The algorithm has no age or drug adjustment.

## 7. Requirements

| ID | Requirement | Verification | State |
|---|---|---|---|
| OIBIS-001 | The implementation shall reproduce the published listing's arithmetic. | Compare with the literal port over test signals | Met against OAM's own literal port (max difference about 1e-13). **Not** compared with the author's output. |
| OIBIS-002 | Output shall not depend on how the input stream is split into blocks. | Test with several block sizes | Met (test) |
| OIBIS-003 | Every intermediate in §4 shall be returned and stored with the index. | Inspection | Met (returned); storage via `oam.db` |
| OIBIS-004 | Outputs shall be marked invalid during warm-up, after packet loss and after artefact, not hidden or replaced. | Test | Met (test) |
| OIBIS-005 | A whole stored recording shall reproduce the live output exactly when replayed. | Replay test | Partly: offline `compute()` matches streaming; replay of stored EDF+ not yet tested. |
| OIBIS-006 | The 30–47 Hz band shall be shown on any spectral display that accompanies the index. | Inspection | Not yet (no display) |
| OIBIS-007 | The montage, sampling chain and thresholds shall be stored with each recording. | Inspection | Partly (policies stored in `meta`; montage derivation recorded) |
| OIBIS-008 | Agreement with the reference shall be reported with limits of agreement, by age band and drug state, before clinician-facing use. | Validation record | **Not met** (no validation yet) |

## 8. Signal-path policies (OAM, provisional)

These are OAM choices, not part of the published algorithm, and are for the Algorithm Governance Board to confirm.

| Condition | Action |
|---|---|
| First 120 s | Output marked invalid |
| Packet loss, 0.1 s or less (gap is filled to keep timing) | Output invalid for 5 s plus a 1 s margin |
| Packet loss over 0.1 s | Output invalid for 65 s plus a 1 s margin (the burst-suppression window is 63 s) |
| Sample beyond ±500 µV, or a flat input chunk | Output invalid for 6 s plus a 1 s margin |

Resampling to 128 Hz uses a Kaiser-window FIR low-pass filter (cut-off 64 Hz, β = 8) through `scipy.signal.resample_poly`. A Cyton with Daisy runs at about 125 Hz per channel and its packet counter may not step by 1; gap filling then disables itself with a warning.

## 9. Performance targets (proposed)

These are proposals for the Algorithm Governance Board, not results.

| Metric | Proposed target | Evidence so far |
|---|---|---|
| Agreement with the native monitor on matched recordings | Reproduce r ≈ 0.94 and mean difference within the published limits of agreement [3] | None |
| Reproducibility | Identical output for the same input, any block size | Met on synthetic data |
| Real-time operation | One epoch computed in well under 0.5 s on a Raspberry Pi 5 | Not measured |
| Artefact sensitivity | Documented false-valid and false-invalid rates for movement, EMG, diathermy | None |
| Signal-quality tolerance | Documented behaviour under packet loss and electrode noise | Partly (loss handling tested) |
| Subgroup performance | Reported for age bands and anaesthetic agents | None |

## 10. Open items and unverified points

1. **Trimmed-mean rounding.** MATLAB's `trimmean(x, 50)` rounding when 25% of the number of epochs is not an integer. The code uses the floor. This affects only partial 30 s windows. Unverified.
2. **Segment offset.** The start of a segment is computed as round(from × stride) in OAM's port. Confirm against the paper's listing.
3. **Constant typo.** The third-party repository's MATLAB appears to write `43-1` where the paper has 43.1, and its Python comments that this equals 42. OAM uses 43.1. Confirm by reading the repository files directly.
4. **Mid-band averaging axis.** The listing, as OAM reads it, averages the mid band over epochs (giving one value per bin) before taking the upper-half mean. The third-party Python appears to average over bins instead. OAM follows its reading of the paper. Both ports in OAM were written by one reader, so agreement between them does not rule out a shared misreading.
5. **Trimmed mean in the third-party Python.** It appears to use `trim_mean(x, 0.5)`, which is not MATLAB's `trimmean(x, 50)`. Not used by OAM.
6. **No comparison with real data.** OAM's output has not been compared with the original author's output or with real BIS values.
7. **Permission to redistribute.** The chain of rights from the published listing to this code is not confirmed (see `THIRD_PARTY.md`).
8. **Artefact handling.** The provisional policies in §8 have no validation behind them.

## 11. Lifecycle status

| Stage | Status |
|---|---|
| Concept | Summarised in §2; a full concept record is still needed |
| Specification | This document (draft) |
| Development | Alpha-1 code in this repository |
| Verification | Partial: see §7. Tests run in CI. |
| Validation | Not started |
| Deployment | Not applicable (research use only) |

## References

[3] Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855–64. [doi:10.1213/ANE.0000000000006119](https://doi.org/10.1213/ANE.0000000000006119)
