# Gate G1 results summary

*14 Dec 2026. Prepared by Claude Fable 5.2 for Dr Alice Humphreys. Full write-up: `docs/validation/depth_stage_g1_hmc.md`. Exploratory; sleep recordings, not anaesthesia; research use only.*

**G1 failed.** On 84 locked HMC test nights, the frozen single-channel detector (`detect_waves`, `shape_label`, run rule) met one of four pre-registered primary endpoints.

| Endpoint | Result (95% interval) | Pass criterion | Outcome |
|---|---|---|---|
| P1: wake ocular events accepted as cortical waves | 28.5% (22.5–35.2) | ≤ 2% | Fail |
| P2a: wake epochs reaching raw D0 or deeper | 14.2% (11.3–17.6) | ≤ 3% | Fail |
| P2b: nights with > 10% of wake epochs at D0 or deeper | 57.3% (46.4–67.9) | ≤ 10% | Fail |
| P3: N3 high-wave time kept by the guards | 85.6% (83.4–87.3) | ≥ 85% | Pass |

## Audit trail

| Step | Commit on `main` |
|---|---|
| Brief and response committed as received | `f942e5f` |
| **G1 pre-registration** (`plans/depth-stage-g1-plan.md`, split file) | **`7801579`** |
| Response corrected against Doenicke 2007 Table 1 | `9d5d1be` |
| Code and parameter freeze (`analysis/hmc_g1_frozen.json`) | `5e5c312` |

- The pre-registration and the freeze were both pushed before any test night was downloaded. The script refuses to fetch or score test nights without the freeze file.
- All 302 HMC files matched PhysioNet's SHA-256 list (134 development, 168 test). They came from PhysioNet's S3 bucket, because `physionet.org` was blocked in the build environment.
- The test set was scored once. No night was excluded. No parameter changed after the freeze.

## Main findings

- **The specification's shape tests do not work on real data.** Unipolarity, lobe width, isolation and rise fraction could not tell accepted wake waves from N3 waves (AUC 0.43–0.50 on development nights). The ocular label fired on fewer than 0.1% of waves.
- **The run rule only trades one error for the other.** A stricter rule brought wake errors to 1.7% and kept 25% of N3 slow-wave time. An exploratory polarity rule gave 3.3% and 45%. Both were declared before the test set was opened; neither passes.
- **Development and test agreed** (P2a 15.9% vs 14.2%), so the split is not the explanation.
- **Wake waves at F4 were mostly positive-going, N3 waves mostly negative-going** (AUC 0.75). This is from sleep and may not hold for anaesthetic delta.

## What was not tested

- The bilateral agreement rule (HMC has one frontal channel) and the 60 s display rule. Both target this error, so the full design is not refuted.
- Frontopolar sites, anaesthesia, and awake patients in theatre.
- Sleep-EDF, which the response listed as a secondary G1 test set.

## Caveats on the reference

- Clinic wake includes drowsiness with real slow waves, so part of P2a is not error. P1 does not rely on staging and failed by more.
- The EOG reference under-counts blinks, and some "ocular" events coincide with real cortical waves.

## Decision needed

Under the stopping rule, G1 is closed on these nights. Each way forward needs a new test set:

1. Test the bilateral rule on data with two frontal channels and EOG.
2. Try the auditable logistic regression of response §5, with polarity as a named feature.
3. Reopen the optional-electrode question: the EOG-to-EEG amplitude ratio separated wake from N3 waves better (AUC 0.83) than any single-channel feature.

## Also done: response checked against Doenicke 2007, Table 1

Eleven discrepancies are listed at the top of `plans/depth-stage-fable-response.md` and corrected in place. The three that change the specification:

1. Theta percentages for C0–C2 are Narcotrend's, not Kugler's refined criteria.
2. "High" delta first appears at D1. Table 1's D0 has no amplitude qualifier, so requiring 75 µV waves for D0 is an OAM choice.
3. C1 and C2 are both "abundant frontal beta". The "12–14/s" figure belongs to stage F, not to spindles.
