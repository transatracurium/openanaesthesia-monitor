# Decision: what the research display shows for the depth stage

*Decided by Dr Alice Humphreys, 16 Dec 2026. Recorded by Claude.*

## Decision

After the Narcotrend-equivalent test failed (`docs/validation/kugler_narcotrend_equivalent_results.md`), the alpha software's research display shows:

- **Kugler-type stage:** revision 3 with EMG and eye epochs set aside (the configuration tested on 16 Dec), replacing revision 4. Shown as "depth withheld" when those epochs fill half the 30 s window.
- **EMG alert:** "EMG present: possible responsiveness", shown separately. It never changes the stage, and its absence never means unconsciousness.
- **Notice kept and extended:** intended primary output of the finished monitor; currently non-functional; research display only; failed its pre-registered test, with 20% of awake readings shown D1–E with no alert.

Alongside: OpenIBIS-R (core output, EMG-dependent), OpenBSR, raw EEG (last 10 s), the density spectral array with 30–47 Hz marked, SEF95 and OAM SQI.

## Implementation

`oam/kugler_research.py` (stage and alert); `oam/kugler_rev3.py` (byte-for-byte copy of `oam/kugler.py` at `7dd67e7`); pipeline, dashboard, snapshot and storage (`kugler_alert` column) updated; revision 4 (`oam/kugler.py`) kept but not used. Tests check that the copy is identical to `7dd67e7`, that `variant_stage()` matches the tested analysis script, that streaming output matches the tested loop, that EMG raises the alert without lightening the stage, and that the notice states the failure.

## Not changed

No depth output is fit for clinical display. The design constraints stand, and so does the open question of a redesign (relative-scheme brief) and the awake-paralysed test.
