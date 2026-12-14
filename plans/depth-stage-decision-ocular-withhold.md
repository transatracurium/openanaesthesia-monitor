# Decision: withhold D–E in frontal-only mode when ocular activity is present

*Decided 14 Dec 2026 by Dr Alice Humphreys (project lead), after gate G1 failed (`results/depth-stage-g1-results-summary.md`). Amends `plans/depth-stage-fable-response.md` §2.3, §2.5 and §4. Notes prepared by Claude.*

## Decision

In frontal-only mode (no EOG electrodes fitted), the depth stage **does not display D0, D1, D2 or E while ocular activity is detected**. It shows a distinct state instead: **"Depth withheld: eye movement"**.

## Why

- G1 showed that amplitude, shape and run rules on one frontal channel cannot tell blinks and eye movements from cortical slow waves (wake ocular events accepted as cortical 28.5%; target ≤ 2%).
- The two cases this separates are clinically different:
  - **Awake and able to move the eyes:** ocular artefact is present, and so is the risk of a false deep reading. The stage now withholds D–E.
  - **Awake under full neuromuscular block:** no blinks or eye movements, so nothing triggers withholding. This is the case ranked most dangerous, and it has to be tested directly (gate G3, Schuller's recordings).
- G1's trade-off was between false deep readings in wake and lost slow-wave time in deep sleep. Withholding changes the cost of a false alarm: a detector that fires during real anaesthetic delta costs availability (more "withheld"), not safety. The detector can therefore be tuned towards sensitivity.

## Rules that follow from the fixed constraints

1. **Withholding never shows a lighter stage.** "Depth withheld" is its own state, like INVALID. It must not display as A–B1 or B2–C; otherwise eye movements would lower the stage, which constraint §3.1 forbids. Ocular activity is used only to invalidate data, never as evidence of state.
2. **No extra electrode becomes necessary.** With EOG fitted, ocular activity can be measured directly and D–E withheld only when it is present; without EOG, the frontal-only detector decides. Neither path is required for the device to work.
3. **F (burst suppression) is not withheld.** Ocular artefact does not create suppression; F keeps its own burst-confirmation rule.
4. **A–B1 and B2–C are not withheld.** Ocular artefact can push A–B1 to B2–C falsely, which is the less dangerous direction; the rate is to be reported.
5. **Lightening is immediate, as before.** The 60 s rule applies to leaving "withheld" for a D–E reading, as to any deepening.

## Open questions for the next gate

- **What triggers withholding.** It must be a window-level flag that is sensitive, not a per-wave label. Candidates from G1 development data: positive-polarity dominance of large waves (AUC 0.75 per wave, possibly better aggregated over a window); antiphase activity between Fp1 and Fp2 (horizontal movements); large isolated transients. All are to be developed on the HMC development nights only.
- **Availability during anaesthesia.** How often real anaesthetic delta triggers the flag is unknown; sleep N3 is only a proxy. VitalDB maintenance is the real test.
- **Test data.** The 84 HMC test nights are spent. Sleep-EDF (Fpz-Cz, frontopolar) can test the wake and N3 endpoints, which need only the sleep staging, not EOG labels.
