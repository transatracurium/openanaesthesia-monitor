# Gate G1b results summary

*14 Dec 2026. Prepared by Claude Fable 5.2 for Dr Alice Humphreys. Full write-up: `docs/validation/depth_stage_g1b_sleepedf.md`. Exploratory; sleep recordings, not anaesthesia; research use only.*

**G1b failed.** On 133 Sleep-EDF recordings (Fpz-Cz, staging only), the frozen ocular flag did not keep false deep readings in wake under 2%.

| Endpoint | Result (95% interval) | Pass criterion | Outcome |
|---|---|---|---|
| P1: wake epochs displaying D0 or deeper (not withheld) | 6.13% (5.06–7.32) | ≤ 2% | Fail |
| P2: nights with > 5% of wake epochs at D0 or deeper | 42.1% (33.8–50.4) | ≤ 10% | Fail |
| P3: withheld never maps to A–B1 or B2–C (unit tests) | all pass | 100% | Pass |

## Reported, not gate-deciding

| | Raw | With the 60 s display rule |
|---|---|---|
| Wake epochs displaying D0 or deeper | 6.13% | 0.77% |
| Nights over the 5% limit | 42.1% | 3.0% |
| S3–S4 epochs displaying D0–E | 0.06% | 0.00% |
| S3–S4 epochs withheld | 75.0% | 36.3% |
| S3–S4 epochs invalid | 0.4% | 0.0% |
| Wake epochs reading B2–C | 32.7% | 22.2% |

- **The display-rule column is not a pass.** It meets the wake numbers only because no deep-sleep epoch displayed D0–E at all.
- B2–C in wake with the beta route added (one-in-ten sample): 34.3% against 32.9% without.

## Main findings

- **The flag did not transfer from F4-M1 to Fpz-Cz.** It was set in 99.9% of S3–S4 windows and 93.4% of wake windows, the reverse of its behaviour on HMC (N3 77%, wake 99%). The flag leans on wave polarity, and the pre-registration named this as the main risk.
- **The problem is bigger at a frontopolar site.** Before withholding, 40% of Sleep-EDF wake epochs reached D0 or deeper, against 16% on HMC.
- **On HMC, in sample, the flag worked but was costly.** Wake errors fell from 15.9% to 0.39%, while N3 epochs displaying depth fell from 69% to 26%.
- **The withheld state itself is sound.** The mapping and the 60 s rule pass exhaustive tests that eye movements never lower the stage.

## Audit trail

| Step | Commit on `main` |
|---|---|
| Decision note, as received | `cc1ca2d` |
| **G1b pre-registration** | **`b19f737`** |
| Code and parameter freeze | `47cf585` |

- Both were pushed before any Sleep-EDF file was downloaded. The script refuses to fetch or score without the freeze file.
- Development used the 67 HMC development nights only. The 84 HMC test nights were not opened.
- All 266 Sleep-EDF files matched PhysioNet's SHA-256 list. One scoring pass; no exclusions; no changes after the freeze.
- Departures: the beta route was sampled for speed; the subject count in the plan was corrected from 78 to 77; one excluded, already-examined recording was downloaded after the freeze to check the file reader, without running the detector.

## Not examined

Why the flag fired as it did on Fpz-Cz (which feature, what polarity). Looking would be development on a spent test set, so it was left alone.

## Decision needed

G1b is closed on these recordings and work has stopped. Points that bear on the next step:

1. A polarity-based flag depends on the derivation. Any further version needs development data from the montage it will run on (Fp1/Fp2, or the BIS sensor), and neither sleep database has it.
2. Two gates have now failed on single-channel sleep data, and neither could test the bilateral rule.
3. Sleep-EDF's 20 already-examined recordings and its telemetry study are unused; the 133 scored here and the 84 HMC test nights are spent.
