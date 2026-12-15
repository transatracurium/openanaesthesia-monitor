# Revision 3 re-scored under the 15 Dec 2026 EMG rule (descriptive; NOT a test)

*15 Dec 2026. Script: `analysis/kugler_rev3_alert_explore.py`. VitalDB data (CC BY 4.0).*

## Rule (project lead, 15 Dec 2026)
The presence of EMG may be used as evidence of possible consciousness; its absence is never
evidence of unconsciousness. EMG acts through a **separate alert** ("EMG present: possible
responsiveness"), never through the EEG stage. Eye movements remain remove, withhold or
invalidate only.

## What was done
Revision 3 (commit `7dd67e7`) was loaded unchanged from git and re-run on the 83 already-used
VitalDB cases that have an awake baseline (36 from its development set, 47 from its spent test
set). Its stage output reproduced the stored results exactly (case 306: 7,714 of 7,714).

From revision 3's own epoch labels:
- **Alert:** "beta" epochs (its 30–47 Hz ≥ 1.2 µV or 20–30 Hz arousal/EMG gate) make up ≥ 50% of the
  30 s window (revision 3's own awake-first fraction). 25% reported as a sensitivity check.
- **EEG stage:** "beta" and "eye" epochs are set aside; if they make up ≥ 50% of the window the
  stage is WITHHELD; otherwise revision 3's ladder is applied to the remaining epochs with no
  "awake" term (so neither EMG nor eye movements can produce A0). F still comes first.
- **Dangerous display:** an awake result showing D1–E with no alert.

Periods as in `analysis/kugler_awake_eval.py` (awake: before induction, BIS ≥ 80; maintenance:
≥ 600 s after induction, BIS 30–60; SQI ≥ 50). 95% intervals: cluster bootstrap over cases (500).

## Results (alert at ≥ 50% EMG epochs)

| | Spent test set (45/47 cases) | Development (33/36) | All |
|---|---|---|---|
| Awake: revision 3 as frozen, D1–E | 5.01% | 4.16% | 4.66% |
| **Awake: D1–E with no alert** | **6.75% (2.4–12.2)** | 5.18% (1.3–11.9) | **6.10% (2.8–10.0)** |
| Awake: D0–E with no alert | 9.37% | 5.18% | 7.64% |
| Awake: cases with > 25% D1–E and no alert | 3 | 3 | 6 |
| Awake: alert on | 81.9% | 91.1% | 85.7% |
| Awake: EEG stage withheld | 90.3% | 94.8% | 92.2% |
| Maintenance: alert on (false alarm) | 2.2% | 3.4% | 2.7% |
| Maintenance: EEG stage withheld | 2.8% | 4.8% | 3.6% |
| Maintenance: D0–E | 91.4% | 92.9% | 92.0% |
| Maintenance: A0–A2 (revision 3 as frozen) | 1.3% (4.2%) | 0.1% (4.7%) | 0.8% (4.4%) |

With the alert at ≥ 25%: awake D1–E with no alert 4.73% (2.1–8.5); maintenance alert on 10.9%
(37 of 83 cases above 10%).

## Reading
1. **The alert does all the work of recognising wakefulness.** Awake time is mostly EMG and eye
   epochs, so the EEG stage is withheld 92% of the time and the alert is on 86% of the time.
2. **When the EEG stage is shown in an awake patient, it is almost always deep.** Of the 7.8% of
   awake results that were not withheld, about 97% read D0–E (D2 2.3%, E 2.0%, D1 1.8%, D0 1.5%,
   A0 0.1% of all awake results). The EEG-only stage has no way of recognising an awake EEG on
   this sensor.
3. **This points to the awake, paralysed patient.** With no EMG and no eye movements, there is no
   alert and nothing is set aside, so the stage would be computed from EEG alone. On this evidence
   it would be expected to read D–E. VitalDB cannot test this; Schuller's recordings or OAM-DATA
   with train-of-four timing can. This is an inference, not a measurement.
4. **Maintenance behaves well:** 92% D0–E, with alerts in 2.7% of maintenance time.
5. **Dangerous displays are worse than revision 3 as frozen** (6.1% against 4.7%), because eye
   epochs no longer push the stage to A0. Six cases account for about three-quarters of them.

## Caveats
- In sample on spent data: descriptive only, never a test.
- **Circular selection:** "awake" is defined by recorded BIS ≥ 80, and BIS is itself raised by
  EMG, so awake windows are selected to be EMG-rich. This flatters the alert's sensitivity.
- The 30–47 Hz gate also responds to diathermy and electrical noise (SQI ≥ 50 removes some).
- VitalDB has no labelled awake, paralysed EEG.
