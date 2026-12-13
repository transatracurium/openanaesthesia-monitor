# Pre-registration: Kugler-type stage revision 3 — awake patients staged as deep anaesthesia

*Written and committed 13 Dec 2026, before any test case was downloaded or run.*

## Problem
Revision 2 staged quiet, awake, pre-induction EEG as D1–E (playback of VitalDB cases 2850 and
3158; on the development cases, 21% of awake results D1–E pooled, and >25% in 13 of 33 cases).
For a primary output this is the hazardous direction.

## Revision 3 (frozen at this commit; `oam/kugler.py`)
Developed on the 45 VitalDB cases already cached (every case used so far):
1. Arousal/EMG gate lowered: 30–47 Hz rms ≥ **1.2 µV** (was 1.5).
2. New epoch label **"eye"**: an epoch that meets the delta criteria but has alpha < **5%** of
   0.5–30 Hz power and a 0.5–3.5 Hz-filtered kurtosis > **0.5** over the last 10 s (transient,
   peaky slow waves: eye movements) is not counted as delta.
3. **Awake first:** if "beta" + "eye" epochs make up ≥ **50%** of the 30 s window, the stage is
   A0, before any delta rule (burst suppression, F, still comes first).

Development results (`analysis/kugler_awake_eval.py`, 33 cases with an awake baseline):

| | Revision 2 | Revision 3 |
|---|---|---|
| Awake results staged D1–E, pooled | 21.4% | 4.2% |
| Cases with > 25% of awake results D1–E | 13/33 | 3/33 |
| Median per-case fraction of awake results staged A0 | 0.32 | 1.00 |
| Maintenance results staged A0, pooled | 0.2% | 4.7% |

## Test sample
From all VitalDB cases with BIS/EEG1_WAV, BIS/BIS and BIS/SQI, excluding the 46 case IDs
cached so far (1, 53, 59, 169, 188, 517, 535, 580, 710, 798, 941, 1142, 1812, 1894, 2264, 2329,
2362, 2434, 2450, 2850, 2974, 3030, 3158, 3209, 3467, 3573, 3958, 4016, 4080, 4109, 4150, 4355,
4496, 4504, 4514, 4613, 4622, 4685, 5046, 5305, 5431, 5437, 5729, 5784, 5848, 6144):
**60 cases drawn with `numpy.random.default_rng(2028).choice(eligible, 60, replace=False)`**.
Cases without an awake baseline (definition in `analysis/kugler_awake_eval.py`) are excluded
and counted. No case is excluded for any other reason except a failed download or missing EEG,
which is reported.

## Endpoints (definitions in `analysis/kugler_awake_eval.py`, frozen)
Revision 3 **passes** only if all four hold on the test cases:
- **P1a (safety):** awake results staged D1, D2 or E, pooled, **≤ 5%**.
- **P1b (safety):** cases with > 25% of awake results staged D1–E **≤ 10%** of cases.
- **P2:** median per-case fraction of awake results staged A0 **≥ 0.80**.
- **P3 (cost):** maintenance results staged A0, pooled, **≤ 10%**.

Revision 2 is run on the same cases for comparison. If revision 3 fails, the result is reported
as a failure; thresholds are not re-tuned on these cases, and any further revision is tested
on another fresh sample.

## Known limits, stated in advance
- The EMG gate depends on muscle activity. **A paralysed, awake patient has no EMG and no eye
  movements**, so this fix does not address awareness under neuromuscular block; VitalDB
  cannot test that (no labelled awake-paralysed EEG).
- Recorded BIS defines "awake" and "maintenance"; it is not a reference standard for stages.
- Abrupt on/off delta bursts with no alpha can be read as "eye" (shown in a unit test).
- Same centre, same sensor as development.
