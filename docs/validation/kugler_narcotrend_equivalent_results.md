# Narcotrend-equivalent test: results (16 Dec 2026)

**Verdict: milestone NOT MET.** E2a and E2b met; **E1 and S not met.** Scored once, as pre-registered (`kugler_narcotrend_equivalent_prereg.md`; plan `5e506ce`, draw `bfa7d1b`, scoring script `891de8f`). The 60 cases are now spent. Research use only; not a clinical validation. VitalDB data (CC BY 4.0).

Run: `python analysis/ne_eval.py`, 16 Dec 2026, 1,202 s, exit 0; output in `results/narcotrend_eq/` (git-ignored). Every figure below is from `summary.json` of that run. No deviation from the plan or script.

## Primary endpoints (40 TIVA cases)

| Endpoint | Narcotrend (published) | Criterion | OAM candidate | Recorded BIS | OpenIBIS-R | Outcome |
|---|---|---|---|---|---|---|
| **E1** drug tracking, first 420 s: median per-case ρ (stage-only), evaluable cases | −0.95 (Schultz 2004) | ≥ 0.80 and ≥ 75% of cases ≥ 0.60; ≥ 15 evaluable | **0.09**; 19% of cases ≥ 0.60; 16 of 40 evaluable | 0.45 (sign reversed) | 0.43 | **Not met** |
| **E2a** awake vs steady state, Pk (stage + alert) | 1.00 (Schmidt 2003) | ≥ 0.90 and ≥ BIS − 0.05 | **0.972** (95% CI 0.923–1.000), n 40; −0.028 vs BIS | 1.000 | 1.000 (n 35) | **Met** |
| **E2b** steady state vs emergence, Pk (stage + alert) | 0.94 (Schmidt, extubation) | ≥ 0.85 and ≥ BIS − 0.05 | **0.947** (0.879–1.000), n 40; −0.019 vs BIS | 0.966 | 0.966 | **Met** |
| **S** awake results shown D1–E with no alert | — | ≤ 5% pooled and ≤ 10% of cases > 25% | **19.5%** (0.038–0.386); 4 of 40 cases > 25% (10%) | — | — | **Not met** |

## What each result means

1. **The separation comes from the EMG alert, not the EEG stage.** With the stage alone, Pk was 0.639 for awake vs steady state (only 6 cases had any awake stage shown; −0.361 vs BIS) and 0.833 for steady state vs emergence (15 cases), so neither E2 endpoint would have been met. In the awake period the alert was on 72% of the time and the stage was withheld for most of the rest; at emergence (last 120 s) the alert was on 82%. This is what the 15 Dec re-scoring predicted.
2. **When the EEG stage is shown in an awake patient, it is deep.** Awake results with a stage shown and no alert: 20.2% of awake results, almost all D2 or E (D2 715, E 488, D1 144, D0 49 results; no A, B or C). This is the S failure.
3. **S is concentrated but not explained away.** Four cases (1365, 3488, 5317, 2296) give 85% of the dangerous awake results; 10 of 40 cases have any. Excluding awake results with recorded BIS < 80 (pre-registered sensitivity, for an undocumented bolus before the pump) lowers the rate to 8.6% (2.7–16.7%), still above 5%. Whether some "awake" EEG in these cases was after a hand-given bolus cannot be settled from VitalDB; that is a post-hoc question and does not change the verdict.
4. **E1 fails, but VitalDB inductions are hard for every index.** Only 16 of 40 cases had ≥ 30 stage results over ≥ 1 µg/ml in the first 420 s (much of the window is withheld or alerted around intubation). Over the 900 s sensitivity window (30 evaluable): candidate 0.23, BIS 0.05, OpenIBIS-R 0.13. The 14-level stage also mostly jumps straight to D2/E during induction (induction results: E 2,289, D2 2,118, D1 321, D0 120, C or lighter 8), so it does not grade the transition. Schultz's slow 6 min infusion is a different test from TCI induction; the plan expected this and set the threshold low, and the candidate still failed it.
5. **Maintenance looks as before:** 95% of maintenance results showed a stage (D2 42%, E 29%, F 15%, D1 8%), alert 3.7%.

## Volatile (20 cases; secondary, descriptive)

- E2b: Pk 0.950 (n 20) vs BIS 1.000, difference −0.050: at the margin, "not met" by the TIVA rule applied here (the plan does not require it).
- E2a: Pk 1.000 (9 cases with a BIS-defined awake period; circular for BIS and OpenIBIS-R).
- S: 0.0% (10 cases with awake results); every awake result was alerted (98%) or withheld: no stage was shown.

## What this does and does not show

- Revision 3 with the EMG alert is **not** Narcotrend-equivalent on fresh VitalDB data, by the pre-registered rules: it fails the drug-tracking claim and the safety guard.
- It does separate gross states about as well as BIS when the alert counts, which the Narcotrend also does with waking artefacts. Without the alert it does not.
- Nothing here bears on awake, paralysed patients, except that the EEG stage, shown without an alert in awake patients, read D2–E: the failure the alert cannot cover.

## Limits

One centre; BIS sensor at 128 Hz with reduced bandwidth; TIVA cases restricted to recordings that began before the pumps; emergence is a proxy for extubation; no statistician review; the thresholds were the project's choices, set before the draw.
