# Problem brief: a frontal depth stage with relative criteria (paper design only)

*Prepared 14 Dec 2026 for Dr Alice Humphreys (UK consultant anaesthetist, project lead, Open Anaesthesia Monitor). Use British English. Follows the decision in `plans/depth-stage-decision-pause-and-redesign.md`. Read the original brief (`plans/depth-stage-problem-brief-for-fable.md`) for background on the project and Kugler's scheme; this brief does not repeat it.*

---

## 1. What we are asking for

A **design argument and specification** for a frontal depth-of-anaesthesia stage whose deep levels are defined by **relative** criteria (shape of the spectrum, power above a fitted background, or the patient's own signal) rather than by Kugler's absolute microvolt figures. **"No relative scheme can be made safe on frontal EEG without EMG or EOG evidence, and here is why" is an acceptable answer.**

**This is a paper exercise. Do not spend test data.** You may explore descriptively on data already spent (§6). Every proposal must end in a validation plan to be run on OAM-DATA (§6), with pre-registrable endpoints and stopping rules.

Please produce, with headed sections in this order:
1. **Feasibility verdict**, with the reasoning, before any specification.
2. **Candidate features**, each judged against the failure in §3.
3. **A proposed scheme:** levels, mapping to Kugler's substages (or why the mapping should be dropped), features, artefact handling, thresholds in one table marked **(K)** Kugler, **(L)** other literature with citation, **(O)** OAM choice, and Python-like pseudo-code.
4. **Hazards ranked by clinical consequence.** The most dangerous error remains an awake patient, especially under neuromuscular block, shown as deeply anaesthetised.
5. **A validation plan on OAM-DATA**, including what can be checked on spent data first, numeric pass criteria, and stopping rules.
6. **What is established, what is inferred, and what is speculation.** Cite sources; do not invent references.

## 2. Fixed constraints (unchanged; non-negotiable)

1. **EMG and eye movements are never evidence of conscious state, in either direction.** They may be measured and used to remove, withhold or invalidate data.
2. **No extra electrode may be necessary.** The core is the frontal pair. EOG and occipital electrodes are optional and may improve things, but no step may depend on them.
3. **Nothing above 20 Hz may raise or lower the stage.** The EMG-separated cortical beta measure (12.5–20 Hz, `oam/beta.py`) is allowed.
4. **Withheld and INVALID are their own states.** They never display as a lighter stage. The G1b withheld state and 60 s display rule passed exhaustive unit tests and are kept unless you argue otherwise.
5. **Rule-based and explainable.** A learned component must be justified and auditable (named features, published coefficients).
6. **Safety asymmetry.** When uncertain, show less depth, "withheld" or INVALID, not a confident deep stage.
7. **Labels describe the EEG pattern** and never claim unconsciousness.

## 3. What has been learned (14 Dec 2026)

All three checks were pre-planned and documented in the Project (`results/depth-stage-*`).

| Check | Data | Main finding |
|---|---|---|
| G1 | HMC sleep, F4-M1 | Shape tests (monophasic waves, isolation, rise time) could not tell eye movements from slow waves (AUC 0.43–0.50). 28.5% of wake ocular events accepted as cortical; 14.2% of wake epochs reached D0 or deeper |
| G1b | Sleep-EDF, Fpz-Cz | A window-level polarity flag built on F4-M1 inverted on Fpz-Cz (set in 99.9% of deep sleep). Before withholding, 40% of daytime wake epochs reached D0 or deeper at Fpz |
| VitalDB development | BIS sensor, 81 maintenance and 62 awake cases (in sample) | Anaesthetic slow waves are small: median 25 µV, 90th centile 46 µV peak-to-peak. Windows meeting the D0 amplitude criterion: 36% awake, 6% maintenance (no guards). The stage showed A–B1 for 89% of maintenance (TIVA 96%) |

**The failure any new scheme must address:** on one frontal derivation below 20 Hz, an awake patient's eye movements produce slow activity larger than anaesthetic slow waves, and in a different shape on each montage. A relative scheme removes the dependence on absolute microvolts, but it does not by itself remove the eye movements. Say explicitly how each candidate copes with that.

**Other findings to use:**
- **The BIS sensor's two channels are an ipsilateral pair sharing an electrode** (inferred from the signals: channel 2 is 0.67 of channel 1, correlation +0.79). Left–right rules cannot be used on VitalDB.
- **Per wave, the channel-2/channel-1 slope separated awake from maintenance waves (AUC 0.73).** It was not developed.
- **Window-level polarity separated wake from N3 on F4-M1 (AUC 0.93) but did not transfer.** Any feature with a sign depends on the derivation.
- **Cortical beta excess:** about 0.4 dB awake against 3–5 dB under sedation and anaesthesia (20 VitalDB cases). It did not separate awake from maintenance well enough on its own to be tested.
- **TIVA has 5–8 dB less 1–10 Hz power than volatile anaesthesia at the same recorded BIS** (VitalDB).
- **Older patients have smaller waves** (Purdon et al., *Br J Anaesth* 2015;115 Suppl 1:i46–57).
- **About a third of wake epochs read B2–C** in both sleep checks, mainly through the low-amplitude delta rule.
- **A flat input read as A–B1.** This is being fixed to INVALID.

## 4. Questions to address

1. **Candidate relative features.** Weigh at least:
   - periodic power above a fitted aperiodic background in the slow (about 0.5–2 Hz) and alpha (about 8–12 Hz) bands, i.e. the frontal alpha–delta pattern of propofol and volatile agents, measured the way `oam/beta.py` measures beta;
   - amplitude or power scaled to the patient's own pre-induction baseline (when there is one) or to a running percentile (when there isn't);
   - the aperiodic exponent below 20 Hz;
   - relationships between the two channels of one sensor strip (the slope finding above).
   For each: does it depend on the montage, on agent, on age; does eye movement produce it; does it work if the monitor is started after induction?
2. **Eye movements.** Are blinks and eye movements broadband (aperiodic-like) or peaked in the spectrum on a frontal derivation, and would a periodic-above-background measure therefore be less sensitive to them? Say what is known and what would need to be measured.
3. **Baseline.** The earlier rule allowed a baseline only to raise thresholds. A relative scheme may need it to set the scale. How can a baseline be used without letting an unusual awake recording make the stage read deeper?
4. **Kugler.** Is a relative scheme still "Kugler-type"? Propose a mapping, or argue for different, plainly named levels.
5. **Agent and age.** How should the scheme behave across TIVA, volatile agents and older patients without agent-specific thresholds?
6. **The awake, paralysed patient.** No eye movements and no EMG: what does the scheme show, and what evidence would test it (Schuller's recordings; gate G3 of the original response)?
7. **What can be checked on spent data** before OAM-DATA, and what can only be settled there.

## 5. Out of scope

- Requiring extra electrodes; EMG- or EOG-based evidence of state.
- Commercial index internals, except as published.
- Nociception.

## 6. Data

**Spent (descriptive exploration only, never a test):**
- HMC: all 151 nights (67 development, 84 test, both now used).
- Sleep-EDF: the 133 sleep-cassette recordings scored in G1b, and the 20 examined earlier.
- VitalDB: the 106 cases already used (46 listed in the original brief plus 60 from `default_rng(2028)`).

**Not yet used:** the rest of VitalDB (keep for a future pre-registered test on the BIS sensor); Cambridge propofol sedation; Oxford ultra-slow induction (on request); Schuller's awake-paralysed recordings (on request).

**OAM-DATA (planned, earliest 2027), revised 14 Dec 2026** (`plans/prospective-data-collection-plan.md` §3a). In a subset: frontopolar EEG referenced to the mastoid alongside the BIS sensor, EOG, a scripted eye-movement calibration before induction, neuromuscular block timing, the isolated forearm technique, and awake patients under regional anaesthesia. This is where any scheme would first be tested on its target montage.

## 7. Format

Headed sections in the order of §1. One thresholds table with (K)/(L)/(O) provenance. Python-like pseudo-code. Hazards explicit and ranked. State plainly where the evidence runs out.
