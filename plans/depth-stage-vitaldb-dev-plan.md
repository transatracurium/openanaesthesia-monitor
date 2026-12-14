# Development-only check of the ocular flag on VitalDB: plan

*14 Dec 2026. Prepared by Claude Fable 5.2 for Dr Alice Humphreys. Committed to `main` before the detector, the flag or any stage code was run on a VitalDB case. Exploratory development on cases the project has already used; nothing here is a test or clinical validation. Research use only.*

## Purpose

G1 and G1b failed on sleep recordings from other montages. This check asks one question on the montage the data come from: can an ocular flag, with the G1b withheld state and 60 s display rule unchanged, keep drug-free awake patients from displaying D0–E while still displaying D0–E for at least half of maintenance? It is in sample throughout. A pass permits drafting a fresh-data test (G2); it proves nothing by itself.

## Fixed constraints

- Eye movements and EMG only remove or withhold data. They never lower or raise the stage.
- Nothing above 20 Hz changes a stage.
- No extra electrodes.
- The withheld state (`raw_state`) and the display rule (`displayed_state`) in `oam/slowwave.py` stay as frozen for G1b (commit `47cf585`). Their unit tests must still pass.
- British English.

## Cases

Only cases the project has already used. No other case file is opened.

| Set | Cases |
|---|---|
| Listed in the brief | 46 |
| Drawn with `numpy.random.default_rng(2028).choice(eligible, 60, replace=False)` | 60 |
| **Total** | **106** |

- The revision 4 development cases are these same cases (105 of the 106 were analysed then; one lacked a BIS track at the time of that analysis).
- The 60 were not listed in the repository. I reproduced the draw from VitalDB's track index. The same method reproduces the 30 cases recorded for the earlier `default_rng(2027)` draw exactly, which confirms the eligible set and its order.
- Case IDs and the SHA-256 of each file are in `analysis/vitaldb_dev_cases.json`.
- Files are VitalDB open dataset version 1.0.1 from `api.vitaldb.net`, as in the project's earlier work. Their checksums differ from the PhysioNet copy (version 1.0.0), so they cannot be verified against PhysioNet's list; the recorded hashes pin what was used.
- Data: Lee HC et al., *Sci Data* 2022;9:279, CC BY 4.0. No data are committed.

## What has already been looked at

Before this plan was committed, and only on these 106 cases:

1. **Track index.** Which tracks each case has. 83 cases have a propofol or remifentanil pump rate track; 23 have none.
2. **Channel relationship** (see next section): amplitude ratio, correlation and low-frequency content of the two EEG channels, in 20 s segments with recorded BIS 30–60. No detector, flag or stage was run.

From the project's earlier work on these cases, I also know that awake frontal EEG here is dominated by ocular slow activity, and that revision 4 read 35% of valid awake results as D1–E.

## Sensor derivation

**Finding: the two channels are an ipsilateral pair that share an electrode, not a left–right pair. Left–right (bilateral) rules cannot be used and will not be.**

- The dataset paper says only that the monitor is a BIS Vista (BIS 4.1 engine) recording two EEG waves; it gives no electrode positions.
- A two-channel BIS Vista takes the four-electrode single-sided sensor (the bilateral system records four channels). My understanding is that channel 1 is forehead centre to temple and channel 2 is forehead centre to the electrode above the eyebrow. I have not found this stated for VitalDB in a source I could read, so I checked the data.
- In 101 cases with enough anaesthetised EEG, channel 2 was smaller than channel 1 in every case: median delta-band amplitude ratio 0.67 (range 0.45–0.88), with correlation +0.79. Alpha band: ratio 0.62, correlation +0.81. A symmetrical left–right pair would give ratios scattered around 1. A consistent ratio well below 1 with high positive correlation is what a long and a short derivation sharing one electrode would give.
- This is an inference from the signals. The channel-to-electrode mapping and polarity convention are not confirmed.
- The recordings keep low frequencies: power at 0.5–1 Hz is well above power at 2–4 Hz, so there is no 2 Hz high-pass in the path.

Consequences for development: the bilateral rule in `analyse(partner=…)` is not used. Both channels may still be used as two views of the same side. An eye is closer to the eyebrow and temple electrodes than cortex is, so ocular and cortical activity may appear in the two channels in different proportions; whether they do is a development question.

## State definitions (fixed before running)

Times are seconds from the start of the case file. Tracks are read from the case file on one clock.

### Pump records

A case **has pump records** if it has at least one of `Orchestra/PPF20_RATE`, `Orchestra/RFTN20_RATE`, `Orchestra/RFTN50_RATE`. Cases without are excluded from both states and counted (23 by the track index).

**First infusion start** (`t_inf`): the first time any of those rate tracks is above zero.

### Drug-free awake

From the first finite EEG sample to **60 s before `t_inf`**.

- One clarification, needed for "drug-free": the interval also ends 60 s before the first non-zero expired sevoflurane or desflurane reading (`Primus/EXP_SEVO`, `Primus/EXP_DES`), if that comes earlier. The literal definition without it is reported as a sensitivity figure.
- A case contributes if it has at least one display update in the interval.
- **Known weakness, stated now.** Hand-given boluses (propofol, midazolam, fentanyl) have no time stamp. If a bolus was given more than 60 s before the pump started, anaesthetised EEG is counted as awake. This makes the awake condition harder to meet, not easier. Reported sensitivity figures:
  - excluding cases with a recorded midazolam dose (`intraop_mdz` > 0);
  - excluding cases with a recorded propofol bolus (`intraop_ppf` > 0) that are not propofol-pump cases;
  - awake time with recorded BIS ≥ 80 only. The recorded BIS is used as a label here and nowhere else.

### Maintenance

From **`t_inf` + 600 s** to the **end of surgery** (`opend` in the clinical table), at times that meet the anaesthetic floor:

| Route | Floor | Source |
|---|---|---|
| Propofol | effect-site concentration **≥ 2.0 µg/ml** | `Orchestra/PPF20_CE` |
| Volatile | **age-adjusted MAC ≥ 0.7** | expired sevoflurane or desflurane, see below |

- A time qualifies if either floor is met. Readings are held for up to 30 s.
- Age-adjusted MAC = expired sevoflurane / (1.80 × k) + expired desflurane / (6.6 × k), with k = 10^(−0.00269 × (age − 40)) and age from the clinical table (Nickalls and Mapleson, *Br J Anaesth* 2003;91:170–4). The MAC-40 values are the commonly quoted ones; I have not re-read the paper for this plan. Nitrous oxide is not counted, which makes the floor slightly stricter where it was used. The anaesthetic machine's own MAC track is not used because its age setting is not reliable across cases.
- Times with recorded suppression ratio (`BIS/SR`) ≥ 5 are excluded: stage F belongs to another module. Their share is reported.
- No floor is applied for opioids. Remifentanil is not used to define the state.
- Why these values: 0.7 age-adjusted MAC is the lower alarm limit used in the end-tidal-agent awareness trials; 2.0 µg/ml is at the low end of usual propofol maintenance with remifentanil. Both are floors for "clearly anaesthetised", not targets. They are judgement calls.

**Subgroups.**

- **TIVA case:** at least 90% of the case's qualifying time is by the propofol route with age-adjusted MAC below 0.2.
- **Volatile case:** at least 90% of qualifying time is by the volatile route.
- **Mixed:** anything else; reported, not hidden.
- **Age:** under 70, and 70 or over, from the clinical table.

## Measurement

- Windows of 20 s every 5 s, as in G1b. Each 5 s update has a raw state and a displayed state from `displayed_state` over the last 60 s (13 updates).
- "Time" is counted in display updates. Every update in the interval counts in the denominator, including INVALID and withheld ones, unless stated.
- 95% intervals: cluster bootstrap over cases, 2,000 resamples, seed 20261214. Decisions use point estimates.

## What may change during development, and what may not

| May change | May not change |
|---|---|
| The ocular flag: its features, thresholds and context length, including features that use both channels | `raw_state`, `displayed_state`, the 60 s rule |
| Which channel, or which combination of the two, feeds the slow-wave detector | Stage definitions: 75 µV and 100 µV amplitudes, their frequency ranges, and the 0.10 / 0.30 / 0.50 / 0.80 coverage thresholds |
| The detector's artefact guards (shape, run, isolation, movement, fault limits) | The A–B1 / B2–C rule and its thresholds |
| | Anything in "State definitions" above |

- The first run is the G1b freeze unchanged on channel 1, as the baseline.
- Every configuration evaluated against the stop condition is logged and counted in the write-up. The reported result is the final configuration; the count shows how much choosing went into it.
- The flag must stay invariant to activity above 20 Hz (unit test), and a set flag must never produce A–B1 or B2–C (existing unit tests).

## Stop condition

Evaluated in sample, with the 60 s display rule, on the final configuration. **Both parts must hold.**

**Awake**

1. Awake time displaying D0–E **≤ 2%** (pooled over all awake display updates), and
2. **≤ 10%** of contributing cases with any awake display update at D0–E.

**Maintenance**

3. Maintenance time displaying D0–E **≥ 50%** (pooled over all qualifying display updates).

- Part 3 is reported separately for TIVA, volatile, age under 70 and age 70 or over. My reading of the instruction is that the pooled figure decides and the subgroups are reported. Any subgroup below 50% will be stated in the first lines of the summary, because it would decide how G2 is designed. If the intended reading was that every subgroup must reach 50%, the tables will show whether that stricter condition holds too.
- **If any part fails: stop and report. No fresh test and no G2 draft.**
- **If all hold:** draft, and do not run, a G2 pre-registration on a fresh seeded draw (`plans/depth-stage-g2-plan-draft.md`). No fresh case is opened.

## Also reported

- Total awake minutes, and the number of cases contributing.
- B2–C rate in awake time, by route: theta, low-amplitude delta, beta. The beta route is the project's cortical-beta measure (`oam/beta.py`), computed for every awake window here; it is reported as a route and does not feed the displayed state used in the stop condition.
- A–B1 rate in maintenance.
- Withheld and INVALID rates in both states.
- All of the above raw and with the display rule; maintenance figures by subgroup.
- Case-level spread: per-case share of maintenance time displaying D0–E (median, quartiles, and how many cases are below 50%).
- Before-and-after figures for the flag (D0–E before withholding, in both states).
- Exclusion counts: no pump records, no awake interval, no qualifying maintenance.

## Limits, stated in advance

- **In sample.** Every number is optimistic. That is the point of the stop condition: failing in sample is decisive, passing is not.
- **No awake labels.** "Awake" is defined by pump timing, not by responsiveness. Patients may be drowsy, premedicated or bolus-induced.
- **Awake periods are short**, often a few minutes, and the display rule needs 60 s of history. A handful of cases may carry the awake figures.
- **One centre, one sensor, one population** (Seoul; adults; a single-sided frontal strip).
- **Paralysis.** A flag that depends on eye movements gives no protection to an awake patient whose eyes are still. Nothing here tests that.
- **Agent and age effects** on slow-wave amplitude are expected (older patients and propofol give smaller waves at fixed amplitude criteria), which is why the subgroups are reported.

## Outputs

- `docs/validation/depth_stage_vitaldb_dev.md` and `plans/depth-stage-vitaldb-dev-summary.md`.
- Code in `oam/` and `analysis/`, with tests. Results stay in `results/` and are not committed.
