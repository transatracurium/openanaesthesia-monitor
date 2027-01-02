# OAM EEG metrics: SEF, band powers, SQI, EMG, Kugler-type stage, BSR (v0.1 draft)

*13 Dec 2026. Code: `oam/eegmetrics.py`, `oam/kugler.py`, wired into `oam/pipeline.py` and stored in the `metrics` table. Research use only; nothing here is validated. All thresholds are provisional OAM choices for the Algorithm Governance Board.*

## Outputs (every 0.5 s, per derivation, aligned with OpenIBIS-R's stride)

| Output | Definition | Status |
|---|---|---|
| Band power: slow, delta, theta, alpha, beta, gamma | 0.1–1, 1–4, 4–8, 8–12, 12–30, 30–47 Hz, half-open. Absolute dB re 1 µV² and % of 0.25–47 Hz power. Welch over the last 8 s (4 s Hann segments, 50% overlap, linear detrend; 0.25 Hz bins). | Tested on synthetic signals |
| SEF90, SEF95 | Frequency below which 90/95% of 0.5–30 Hz power lies, interpolated within the bin. NaN when 0.5–30 Hz power < 1 µV² (avoids the BIS bug Connor found, which returns 30 Hz for an isoelectric EEG). | Tested on synthetic. **Not comparable with the BIS monitor's SEF**, which is computed after a 2 Hz display high-pass (below). |
| Alpha/delta ratio | alpha ÷ delta power, linear and dB | Tested on synthetic |
| OAM SQI, 0–100 | 100 × fraction of clean 0.5 s steps in the last 60 s × impedance factor. A step is not clean if, in its last 1 s: clipping (≥ 500 µV), flat line (peak-to-peak < 0.5 µV), a sample-to-sample step > 100 µV, mains (±1 Hz of 50/60 Hz) exceeding 0.5–47 Hz power, EMG above threshold, or packet loss. Impedance factor: 1 at ≤ 10 kΩ, 0.5 at 50 kΩ, 0 above 200 kΩ; 1 if never measured (reported as `impedance_known`). **An OAM definition, not comparable with the BIS SQI.** | Tested on synthetic |
| EMG | 70–110 Hz power, dB re 1 µV², 1 s Hann periodogram on the board-rate signal; only when fs ≥ 250 Hz (Cyton yes; VitalDB's 128 Hz EEG no). SQI EMG flag at 15 dB (provisional). | Tested on synthetic |
| Kugler-type stage | **PRIMARY depth output** (decision 13 Dec 2026; OpenIBIS-R secondary). Rule-based, A0–F, revision 2; enabled by default; invalid while the 30 s window fills and during artefact/packet-loss holds. | Revision 1 failed; revision 2 plausible vs BIS on held-out cases, **not validated** |
| BSR (reported) | **OpenBSR** (Connor, Anesth Analg 2025;140:220–3; `oam/openbsr.py`), recommended by Connor over openibis's simplified ±5 µV rule. Adaptive threshold: mean of 1–30 Hz and 31–47 Hz power (dB) against a threshold scaled by the 95th percentile of 1–20 Hz power over 20 min; % suppressed over 63 s. Connor reports Lin's r_c 0.998 against the A-2000. OpenIBIS-R keeps its own simplified BSR internally, as in the published openibis, so the index is unchanged. | Port equals Connor's code in Octave exactly; see below |

**Impedance.** The OpenBCI Cyton measures impedance by injecting a lead-off current, which disturbs the EEG, so it is a separate check rather than continuous. `EegMetrics.set_impedance(kΩ)` takes the latest worst-electrode value; the Cyton check itself is not yet implemented.

**Differences from the OAM specification (section 10):** the specification gives delta as 0.5–4 Hz; here 0.1–1 Hz is reported separately as "slow" and delta is 1–4 Hz. The specification doesn't give an SEF frequency range; 0.5–30 Hz was chosen to match the BIS ceiling. Both are easy to change.

**SEF95 is unfiltered on purpose.** OAM's SEF95 has no high-pass beyond the per-segment linear detrend, so power from 0.5 Hz upwards counts. SEF95 depends heavily on the low cut-off, the device and its filter settings. Absolute values are therefore not comparable between OAM, the BIS monitor, SedLine or published SEF95 targets unless the band and filtering match (Grotti et al., *Anesth Analg* 2026, doi:10.1213/ANE.0000000000008531). Use it for trends within a recording, read alongside the density spectral array.

## Kugler-type stage (`oam/kugler.py`)
**Update 13 Dec 2026:** superseded in detail by revision 2 (rules from Kugler's own comparative table, frontal arousal gate, amplitude criteria; `docs/validation/kugler_revision2.md`) and made OAM's primary depth output, enabled by default. The paragraphs below describe revision 1 and are kept for the record.

Labelled "OAM Kugler-type stage", not Narcotrend. Stage list and descriptions from Kugler as given in Schultz & Schultz, US 6,011,990 (Narcotrend; priority 1995, expired), which matches the OAM specification's A0–A2, B0–B2, C0–C2, D0–D2, E, F. Narcotrend assigns stages with discriminant functions trained on expert-labelled EEG; no open algorithm exists. OAM labels each 2 s epoch by its dominant activity (flat, delta, high or low theta, alpha, beta, mixed) and stages from the fractions over 30 s, using Kugler's 30/50/80% time cut-offs for C and D and provisional thresholds elsewhere. F when BSR ≥ 5%.

## First sanity check on real data (13 Dec 2026; 4 VitalDB cases, 2 TIVA, 2 volatile)
Not tuned on these cases.
- **Kugler stage: fails.** Awake frontal EEG (recorded BIS 80–100) was mostly staged D (eye movements read as delta). Volatile anaesthesia at BIS 40–60 was mostly A (frontal anaesthetic alpha read as awake). Deep TIVA was mostly D0 or "?". Kugler's scheme was built on visual, largely posterior EEG; it does not transfer to frontal anaesthetic EEG by simple rules. This is presumably why Narcotrend uses trained classifiers. Rebuilding it needs expert-labelled frontal EEG; until then its output is flagged invalid.
- **SEF95 vs the recorded BIS SEF: poor agreement.** r 0.16–0.23, OAM lower by 1.6–6.9 Hz, worst under TIVA. In one volatile case, widening the range to 0.5–47 Hz raised r to 0.72–0.76, but not in a TIVA case (r 0.08–0.16, bias −4.6 to −6.5 Hz). The BIS monitor's SEF definition (range, smoothing, artefact handling) is unpublished; Connor's disassembly may answer it.
- **Update 2 Jan 2027 (exploratory): the gap is largely the BIS display filter.** Hight, Kaiser and Schuller (*Anesthesiology* 2026;144:234–6) show that the BIS display filter, on by default, removes activity below 2 Hz from the monitor's SEF95. Grotti et al. (2026) report the same 2 Hz high-pass.

  On 8 already-used VitalDB cases (4 TIVA, 4 volatile; EEG1; pairs with SQI ≥ 50 and BIS SR = 0), each recorded `BIS/SEF` value was compared with OAM's SEF95 from the latest 8 s window:
  - Median per-case bias: −3.9 Hz with OAM's 0.5–30 Hz band (range −5.9 to −1.4), −1.0 Hz with 1–30 Hz, and +0.8 Hz with a hard 2–30 Hz band.
  - With the spectrum weighted by a first-order 2 Hz high-pass: +0.14 Hz (range −0.02 to +0.43), similar under both agents.
  - Moving the upper edge to 47 Hz changed the bias by under 0.6 Hz.
  - A 30 s running median of OAM's value raised the median r from 0.71 to 0.88, consistent with smoothing by the monitor.

  The best variant was chosen from 14 after looking at the data, so this is optimistic. A confirmation on fresh cases is drafted in `docs/validation/sef95_bis_style_prereg.md`.
- **OAM SQI vs BIS SQI:** r 0.11–0.48, median OAM SQI 100. Different definitions are expected to differ; it suggests the OAM flags rarely trigger on VitalDB data, where the BIS SQI reacts to things OAM doesn't detect.

## OpenBSR checks (13 Dec 2026)
- **Against Connor's code:** `reference/connor2022/openBSR.m` (code lines transcribed verbatim from Table 1 of the author manuscript, PMC11649468) run in GNU Octave gives the same BSR and suppression map as `oam/openbsr.py` with **zero difference** on synthetic burst suppression and on six VitalDB cases (152,000 epochs). Octave-gated test in `tests/test_octave_reference.py`. The transcription still needs a person to proof-read it against the Table.
- **Against the BIS monitor's recorded SR in VitalDB** (`analysis/openbsr_crosscheck.py`; six cases chosen for having the most burst suppression; SQI ≥ 50; first 120 s of each segment excluded): Lin's concordance OpenBSR vs recorded SR 0.45–0.94 (median about 0.81), against 0.06–0.65 for openibis's simplified BSR. OpenBSR read slightly higher on average (mean 2.5–5.1% vs 1.2–4.2%). 63–76% of OpenBSR values were within 1% of the recorded SR. Much better than the simplified rule, but well short of Connor's 0.998 against the A-2000: VitalDB records a later BIS model, from noisier intraoperative EEG.

## Next
1. ~~Transcribe OpenBSR and cross-check in Octave.~~ Done. A person to proof-read `openBSR.m` against the paper's Table 1.
2. SEF95: run the pre-registered confirmation of a labelled "BIS-style" SEF95 (`docs/validation/sef95_bis_style_prereg.md`) once it is reviewed and frozen. Still useful to ask Connor about the A-2000's SEF smoothing.
3. Kugler: obtain expert-labelled frontal EEG (or Narcotrend-recorded cases) before rebuilding; consider whether the stage is worth keeping.
4. Implement the Cyton impedance check.
