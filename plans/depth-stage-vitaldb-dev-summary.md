# VitalDB development check: summary

*14 Dec 2026. Prepared by Claude Fable 5.2 for Dr Alice Humphreys. Full write-up: `docs/validation/depth_stage_vitaldb_dev.md`. In sample, on already-used cases; not a test; research use only.*

**The in-sample stop condition is not met, so work stopped: no fresh test, no G2 draft.** The awake parts are met; the maintenance part fails, and no ocular flag could fix it.

| Part (60 s display rule) | Result | Required | Outcome |
|---|---|---|---|
| Awake time displaying D0–E | 0.00% of 298 min | ≤ 2% | Met |
| Cases with any awake D0–E display | 0 of 62 | ≤ 10% | Met |
| Maintenance time displaying D0–E | 0.03% | ≥ 50% | **Not met** |

| Maintenance subgroup | Cases | Displaying D0–E | Most any flag could reach (raw / display) |
|---|---|---|---|
| All | 81 | 0.03% | 13.2% / 3.0% |
| TIVA | 61 | 0.02% | 10.9% / 1.6% |
| Volatile | 17 | 0.02% | 13.1% / 4.1% |
| Age under 70 | 58 | 0.05% | 19.4% / 4.9% |
| Age 70 or over | 23 | 0.00% | 3.8% / 0.2% |

Every subgroup is far below 50%, so the result is the same under either reading of the condition.

## Why

- **Anaesthetic slow waves on the BIS sensor are too small for the fixed criteria.** D0 needs 75 µV waves. In maintenance (recorded BIS about 42) the typical slow wave on channel 1 is 25 µV, and nine-tenths of slow-wave time is under 46 µV.
- **The last column is an upper bound.** It removes every artefact guard and the flag and takes the best of both channels. A flag only withholds, so nothing built on these stage definitions can exceed it.
- **The ordering is reversed on this sensor.** With no guards, 36% of awake windows meet the D0 criterion against 6% of maintenance windows.
- **Consequence in the unsafe direction:** the scheme displays A–B1 for 89% of maintenance time (TIVA 96%, volatile 80%).

## Sensor derivation

The two channels are an **ipsilateral pair sharing an electrode**, not Fp1/Fp2-like, so left–right rules cannot be used. The dataset paper gives no positions; this rests on the signals: channel 2 was smaller than channel 1 in all 101 cases checked (median ratio 0.67, correlation +0.79). The exact electrode mapping is not confirmed.

## Also reported

| | Awake (raw / display) | Maintenance (raw / display) |
|---|---|---|
| D0–E | 0.06% / 0.00% | 0.39% / 0.03% |
| Withheld | 13.4% / 5.6% | 3.8% / 0.7% |
| INVALID | 21.8% / 18.8% | 2.9% / 1.1% |
| A–B1 | 60.4% / 74.1% | 75.8% / 89.1% |
| B2–C | 4.4% / 1.5% | 17.2% / 9.0% |

- **Awake minutes and cases:** 298 min from 62 cases by the planned definition. Only 204 min (47 cases) is live signal, and 155 min (31 cases) has a recorded BIS of 80 or more.
- **B2–C in awake time by route (raw):** low-amplitude delta 4.4%, theta 0.1%, beta 0.4%.
- **Exclusions:** 23 of 106 cases had no pump records; in one more the pump never ran.
- **The G1b flag does not discriminate here.** It was set in 99.8% of awake and 99.1% of maintenance windows.

## Found along the way

- **A flat signal reads as A–B1.** A third of the planned awake interval is dead input before the sensor is live, and the detector stages it as lightest instead of INVALID. This is a defect for monitor use, whatever happens to the stage scheme.
- **The second channel carries some information.** Waves in awake time appear relatively smaller on channel 2 than waves in maintenance (per-wave AUC 0.73). I did not build on it, because the stop condition had already failed for a reason a flag cannot address.

## Audit trail

| Step | Commit on `main` |
|---|---|
| Plan, before any detector run on VitalDB | `f62a23d` |
| Code and write-up | see repository log |

- Only the 106 already-used cases were opened. The 60 from the `default_rng(2028)` draw were not listed in the repository; I reproduced them from VitalDB's track index and confirmed the method against the recorded 2027 draw.
- Two configurations were scored (the G1b freeze on each channel). Nothing was tuned.
- Departures: no flag development beyond the baseline; the flat-signal figures are post hoc.

## Decision needed

Three gates have now failed on absolute slow-wave amplitude from one frontal derivation. Points that bear on the next step:

1. **The amplitude criteria are tied to the montage.** Keeping Kugler's microvolt figures on a short frontal strip gives a stage that stays at A–B1 under anaesthesia. Lowering them brings in more awake ocular activity, not less.
2. **A relative or spectral definition of the deep stages would be a new scheme,** not a repair of this one, and would need its own brief.
3. **The flat-signal defect should be fixed regardless** if `oam/slowwave.py` is kept.
