# Decision: pause the frontal Kugler-type stage; record the missing data; design a relative scheme on paper

*Decided 14 Dec 2026 by Dr Alice Humphreys (project lead), after three failed checks: G1 (`results/depth-stage-g1-results-summary.md`), G1b (`results/depth-stage-g1b-results-summary.md`) and the VitalDB development check (`results/depth-stage-vitaldb-dev-summary.md`). Notes prepared by Claude.*

## What the three checks showed

- **G1 (HMC, F4-M1):** shape and run rules could not tell eye movements from slow waves on one frontal channel.
- **G1b (Sleep-EDF, Fpz-Cz):** a flag based on wave polarity, built on F4-M1, did not transfer to another montage.
- **VitalDB (BIS sensor):** anaesthetic slow waves on the BIS strip are typically 25 µV, far below Kugler's 75 and 100 µV criteria. Large slow waves were more common before induction (36% of windows) than in maintenance (6%). The stage showed A–B1 for 89% of clearly anaesthetised time.
- **Common thread:** below 20 Hz on one frontal derivation, eye movements in an awake patient are larger than anaesthetic slow waves, and absolute amplitude criteria depend on the montage.

## Decision (option C)

1. **Stop developing the absolute-amplitude, frontal-only Kugler-type stage.** It stays in the code as a labelled research display only, and spends no more data.
2. **State the status plainly.** OAM has no depth-of-anaesthesia output fit for clinical display: OpenIBIS-R depends on EMG, and the Kugler-type stage reads "light" through most of anaesthesia on the BIS sensor.
3. **Fix the flat-signal defect.** A dead or flat input must read INVALID, never A–B1.
4. **Record the missing data in OAM-DATA** (`plans/prospective-data-collection-plan.md` §3a, revised 14 Dec 2026): the target montage alongside the BIS sensor, EOG, a scripted eye-movement calibration before induction, and the isolated forearm technique in a subset.
5. **Write a brief for a new scheme with relative depth criteria** (`plans/depth-stage-relative-scheme-brief.md`). It is a paper design exercise: **no test data are spent** until OAM-DATA exists.

## What stays fixed

- EMG and eye movements are never evidence of conscious state, in either direction; they may only remove, withhold or invalidate data.
- No extra electrode is necessary for the device to work.
- The withheld state and the 60 s display rule (G1b, passed their unit tests) are kept: a withheld or invalid window never displays as a lighter stage.

- Stage labels describe the EEG pattern and never claim unconsciousness (Gaskell et al., *Br J Anaesth* 2017;119:664–73).
