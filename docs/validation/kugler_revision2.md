# OAM Kugler-type stage — revision 2 (13 Dec 2026)

**Status: experimental. `valid=False` unless `KuglerStager(experimental=True)`. Not for clinical use.**

## Why
Revision 1 took its stage descriptions from US 6,011,990. Its first sanity check failed: awake
EEG was staged D (eye movements read as delta) and volatile anaesthesia at BIS 40–60 was staged A.
Alice Humphreys then supplied Kugler's own comparative table (Abb. 42, p. 55, "Änderung des
Bewußtseins"; probably Kugler J, *Elektroenzephalographie in Klinik und Praxis*, Thieme —
edition and year to confirm). The full transcription is in the `oam/kugler.py` docstring.

## What the table changed
| | Revision 1 (patent wording) | Kugler's table | Revision 2 |
|---|---|---|---|
| A1 | slow alpha (< 9 Hz) | alpha *diffusion* (topographic) | not assigned: one frontal channel cannot see topography |
| A2 | some alpha + theta | alpha low, sparse, **slow**; theta low | slow alpha, or alpha ≥ 20 % with theta |
| B0 | theta ≥ 30 % | theta low, alpha occasional | low theta with occasional alpha |
| B1 | alpha ≥ 10 % | theta low to medium | low–medium theta |
| B2 | **flat ≥ 50 %** | theta medium-high, sparse spindles | medium/high theta with high theta or spindles |
| C, D, E, F | — | unchanged (30/50/80 %, continuous, burst suppression) | unchanged |

The table's "reaction" column (visual blocking, vertex waves, K-complexes) needs stimuli or wave
morphology and is not used. Low-voltage EEG that is not burst suppression is now "?" rather than B2.

## What the data changed (OAM additions, not Kugler)
Band amplitudes in 16 VitalDB cases showed that on single-channel frontal EEG, delta carries
most of the 0.5–30 Hz power in every state, awake included, and theta is never dominant. So:
1. **Arousal/EMG gate before delta:** an epoch is "beta" if 30–47 Hz rms ≥ 1.5 µV or 15–30 Hz
   ≥ 30 % of power. (15 Hz rather than 12.5 Hz, so that spindles are not read as arousal.)
2. **Delta needs amplitude as well as share:** ≥ 50 % of power *and* ≥ 6 µV rms.
3. **Theta graded by amplitude:** low < 3, medium 3–5, high ≥ 5 µV rms (Kugler's niedrig / mittelhoch / hoch).
4. Flat threshold lowered from 5 to 2 µV rms, so that low theta can exist.

All numbers are provisional choices for the Algorithm Governance Board.

## Results (`analysis/kugler_eval.py`; F from recorded BIS/SR ≥ 5 %; BIS SQI ≥ 50; one result per 2 s)
Thresholds were chosen by looking at band-amplitude distributions in the **16 development cases**,
then run **unchanged on 29 held-out cases**.

| Held-out (29 cases) | A0 | D0 | D1 | D2 | E | F |
|---|---|---|---|---|---|---|
| TIVA, BIS 80–100 | 0.70 | 0.13 | 0.08 | 0.08 | 0.01 | 0 |
| TIVA, BIS 40–60 | 0 | 0.04 | 0.21 | 0.51 | 0.23 | 0 |
| TIVA, BIS < 40 | 0 | 0.01 | 0.06 | 0.44 | 0.45 | 0.05 |
| Volatile, BIS 80–100 | 0.57 | 0.22 | 0.08 | 0.06 | 0.04 | 0 |
| Volatile, BIS 40–60 | 0.01 | 0.17 | 0.29 | 0.40 | 0.11 | 0 |
| Volatile, BIS < 40 | 0 | 0.04 | 0.14 | 0.52 | 0.30 | 0 |

Stage-order vs BIS Spearman: development −0.54, held-out −0.51 (per-case medians). Revision 1,
re-run approximately, gave about −0.3 with 18–28 % unclassified.

## Limits
- **BIS is not a reference standard for Kugler stages.** This shows plausibility, not validity.
- B and C stages are almost never assigned; in practice the scale collapses to A0 / D0–E / F.
  Whether that reflects anaesthetic EEG or the rules needs expert-labelled data (Narcotrend-scored
  or visually staged frontal EEG).
- 13–22 % of awake epochs at BIS 80–100 are still staged D0–D1 (eye movements without EMG).
- Thresholds were set by inspection of the same kind of data, not fitted; there may be optimism
  even on held-out cases because they come from the same centre and device.
- Possible proxy calibration: Sleep-EDF (PhysioNet; R&K-scored Fpz-Cz) for the C/D/E boundaries,
  using the R&K equivalents in Kugler's table. Sleep is not anaesthesia.

## Decision, 13 Dec 2026 (later)
Alice Humphreys decided that the OAM Kugler-type stage is **OAM's primary depth-of-anaesthesia
output, enabled by default**, with OpenIBIS-R as the secondary output. The dashboard and snapshot
now lead with the stage and its trend; OpenIBIS-R, BSR, SEF95 and SQI sit beneath it. The stage
is invalid (shown greyed, "INVALID") while its 30 s window fills, during artefact holds (6 s + 1)
and after packet loss (up to 31 s). The limits above still apply; validation against
expert-staged frontal EEG is now the priority for the primary output.
