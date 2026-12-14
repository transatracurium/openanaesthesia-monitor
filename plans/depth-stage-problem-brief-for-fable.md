# Problem brief: an EMG-independent, frontal-EEG depth-of-anaesthesia stage for the Open Anaesthesia Monitor

*Prepared 14 Dec 2026 for a high-effort run of Claude Fable 5.2. Self-contained: assume no other context. Written for Dr Alice Humphreys (UK consultant anaesthetist, project lead). Use British English.*

---

## 1. What we are asking you to do

Design, and argue for or against the feasibility of, a **rule-based, explainable depth-of-anaesthesia stage** derived from **Kugler's EEG staging scheme**, computed from a **frontal EEG pair alone**, that **never uses muscle activity (EMG) or eye movements (EOG) as evidence of conscious state**.

Please produce:
1. **A diagnosis** of why our attempts so far fail (§6), and whether the core goal is achievable on frontal EEG alone. **"Not achievable safely, and here is why" is an acceptable answer**, if that is what the evidence supports.
2. **A proposed algorithm specification:**
   - stage definitions for a **coarse frontal-only scale** and for a **full 16-substage scale** when optional occipital electrodes are present;
   - features, with frequency bands, amplitude and shape criteria;
   - artefact handling;
   - every threshold, each marked as **(K)** taken from Kugler, **(L)** taken from other literature (cite it), or **(O)** an OAM choice needing calibration;
   - pseudo-code clear enough to implement.
3. **Failure modes and hazards**, ranked by clinical consequence. The most dangerous error is **an awake patient shown as deeply anaesthetised**, especially under neuromuscular block.
4. **A validation plan:**
   - which datasets to use for what;
   - development/test separation;
   - **pre-registrable endpoints with numeric pass criteria**;
   - how to test the paralysed-and-awake case, for which we currently have no data.
5. **What must be learned from data versus fixed in advance**, and the minimum data needed.
6. Clear separation of **established fact, reasonable inference, and speculation**. Cite sources for factual claims, and do not invent references.

## 2. The project

- **Open Anaesthesia Monitor (OAM):** an open-source (GPL-3.0) research monitor for depth of anaesthesia and nociception. It is a research tool, not yet a medical device. The UK regulatory route is being explored with the MHRA.
- **Hardware:** OpenBCI **Cyton**, 8 channels at 250 Hz, with wet or adhesive electrodes. Development data come mainly from VitalDB, recorded at 128 Hz by the BIS sensor.
- **Outputs today:**
  - a **Kugler-type stage** (designated the primary depth output);
  - **OpenIBIS-R**, a port of Connor's open BIS approximation "openibis" (*Anesth Analg* 2022), as the secondary output;
  - **OpenBSR** for burst suppression ratio (Connor, *Anesth Analg* 2025;140:220–3), which matches Connor's own code exactly;
  - band powers, SEF95, and a signal-quality index.
- Both depth outputs are currently **not cleared** for display to clinicians as a measure of conscious state.

## 3. Fixed design constraints (decisions by the project lead; treat as non-negotiable)

1. **EMG and eye movements must never be used as evidence of conscious state, in either direction.** An awake, paralysed patient has neither, so any measure relying on them fails exactly where a depth-of-anaesthesia monitor matters most. They may be measured, displayed and used to **remove or invalidate data**, never to raise or lower the stage.
2. **No extra electrodes may be necessary.** The core is the **frontal EEG pair alone** (Fp1/Fp2 or BIS-sensor equivalent, plus reference and ground).
   - EOG electrodes are optional.
   - Occipital electrodes (O1/O2 or PO7/PO8) are optional.
   - Do not propose any additional electrode as required.
3. **Frontal-only gives coarser stages; optional occipital enables the full 16 Kugler substages.**
4. **Ocular artefact:** blinks and eye movements are handled primarily by **amplitude and shape**. In the project lead's clinical experience they are roughly an order of magnitude larger than EEG. EOG subtraction may be used when EOG electrodes happen to be fitted, but **no step may depend on it**.
5. **Beta:** Kugler's scheme uses beta. It may be used only as **cortical beta separated from EMG** (§7).
6. **"High" delta (Kugler's D1):** use waves **≥ 75 µV peak-to-peak at 0.5–2 Hz**. This is the AASM/R&K slow-wave criterion, adopted here as an OAM choice and labelled as such.
7. **Baseline:** a short pre-induction awake baseline may be used to scale thresholds **when available**. The monitor must still work if started after induction.
8. **Rule-based and explainable** is preferred over an opaque classifier. If you argue a learned component is needed, justify it and keep it auditable.
9. **Safety asymmetry:** when uncertain, the output must not show deeper anaesthesia than the evidence supports. Showing **"INVALID / cannot assess"** is preferable to a confident wrong stage.

## 4. Kugler's scheme

**Source:** Kugler J. *Elektroenzephalographie in Klinik und Praxis*, 3rd ed. Stuttgart: Thieme, 1981. Refined criteria for propofol are in Doenicke AW, Kugler J, Kochs E, et al. *Anesth Analg* 2007;105:982–92, Table 1. The criteria below are paraphrased.

**Kugler's own method:**
- five referential channels, **Fp2, F4, C4, P4, O2 against A2**, in 20 s epochs;
- 16 substages: A0–A2, B0–B2, C0–C2, D0–D2, E0–E2, F;
- K-complexes, vertex waves and spindles counted mainly at **C4, P4, O2**;
- a 10 min pre-drug baseline;
- the paper notes that some substages need **separate analysis of frontal and non-frontal patterns**.

| Stage | Criteria (paraphrased) |
|---|---|
| A0 | awake; alpha predominates; delta, theta, beta low |
| A1 | relaxed wakefulness; alpha slows; theta ≤ 15% |
| A2 | alpha smaller and sparser; theta ≤ 30% |
| B0 | drowsy; theta ≤ 30% mixed with low alpha, delta, beta |
| B1 | moderate theta of increasing amplitude |
| B2 | small vertex waves; moderate theta; **increasing beta** |
| C0 | diffuse theta; delta increasing; precentral spindles; K-complexes after stimuli |
| C1 | abundant frontal spindles; K-complexes |
| C2 | **abundant frontal beta**; transition to delta; slow K-complexes |
| D0 | delta ≤ 30%; moderate beta; irregular K-complexes |
| D1 | **high** delta 50% of the time |
| D2 | slow delta predominating 80% of the time |
| E0 | continuous **2–3/s delta, 100–300 µV** |
| E1 | continuous **1–3/s delta, 100–400 µV** |
| E2 | continuous **0.5–3/s delta, 100–400 µV** |
| F | bursts of 0.5–3/s delta, 100–400 µV (with 7–9/s 20–80 µV and 12–14/s 10–30 µV), separated by 1–8 s of ≤ 20 µV 5–7/s activity |

**Evidence that frontal-only staging is biased:** in Doenicke 2007, the one-channel frontal **Narcotrend** read **1–2 substages lighter** than Kugler's visual classification during propofol sedation (Bland–Altman bias −0.8 and −1.9 substages), mostly at B2–C2. It showed **opposite trends in 9 of 24** administrations. Narcotrend uses a single A stage, D0–D2 by delta ≤ 30/50/80%, and F0/F1.

**Earlier (1981) comparative table** supplied by the project lead (Abb. 42, p. 55, "Änderung des Bewußtseins"):
- A1 is "alpha diffusion" (forward spread, a topographic finding);
- B0 is low theta with occasional alpha; B1 low–medium theta; B2 medium–high theta with sparse spindles;
- C is high theta for 30%, 50% or continuously; D is delta up to 30/50/80%; E continuous delta; F burst suppression;
- approximate R&K equivalents: W ≈ A0–A1, stage 1 ≈ A2–B2, 2 = C, 3 = D, 4 = E.

The 2007 refined criteria differ in places (for example, A1 is now relaxed wakefulness with slowing alpha). Please reconcile them, or say which to follow and why.

## 5. Key published evidence on EMG and paralysis

- **BIS** fell to 44–47 in fully awake volunteers given neuromuscular block (Schuller et al., *BJA* 2015). Messner et al. (*Anesth Analg* 2003) reported earlier that BIS declines under neuromuscular block in awake persons.
- **GE Entropy** behaved the same way (Schuller et al., *BJA* 2023;131:882–92), as did **Conox** (Schuller et al., 2025).
- **EMG dominates scalp EEG above about 20 Hz:**
  - 10–200-fold power differences above 20 Hz between paralysed and unparalysed states (Whitham et al., *Clin Neurophysiol* 2007;118:1877–88);
  - below 20 Hz and the central scalp are relatively spared (Pope et al. 2009; Fitzgibbon et al.).
- **Paralysed EEG spectra** from Whitham 2007 are published as a Python package (github.com/berndporr/nmb_eeg). They could serve as an EMG-free reference spectrum.

## 6. What we have tried, and what happened

All development used VitalDB frontal BIS-sensor EEG: 2 channels at 128 Hz, in µV, with the BIS monitor's own BIS, SQI, SR and EMG (70–110 Hz) recorded alongside.

**How "awake" and "anaesthetised" were defined:**
- **Awake:** results before induction while the recorded BIS was ≥ 80. Induction is the first sustained BIS < 60 after a BIS > 85.
- **Maintenance:** ≥ 10 min after induction, BIS 30–60.
- BIS is **not** a reference standard for Kugler stages, and there is no direct measure of responsiveness.

| Revision | Approach | Result |
|---|---|---|
| 1 | Rules from the Narcotrend patent's wording | Awake EEG staged D; volatile GA staged A. Failed. |
| 2 | Rules from Kugler's 1981 table; relative-band-power epoch labels (2 s epochs, 30 s window); an **EMG gate** (30–47 Hz) before delta | Plausible against BIS overall (Spearman −0.51), but **quiet awake patients read D1–E**: 30% of pre-induction awake results on 60 fresh cases. **Rejected:** uses EMG. |
| 3 | Lower EMG gate; "eye movement" label counted as awake; awake pattern outranks delta | Awake read D1–E 5.01% against a pre-registered ≤ 5% criterion (narrow fail); maintenance read A0 4.1%. **Rejected:** uses EMG and eye movements as evidence. |
| 4 (current code) | 0.5–15 Hz only; ocular-type and very large slow activity removed as artefact (window INVALID if > 50% artefact); delta counts toward depth only with an anaesthetic-type frontal alpha peak (≥ 2 dB above 1/f); EMG-invariance unit test | Meets the EMG principle, but on 105 development cases awake windows were **45% INVALID** and **35% of valid awake windows read D1–E**. **Fails.** |

**Diagnoses so far:**

1. **The "delta" label is wrong in kind.** Revisions 2–4 called an epoch "delta" if delta held ≥ 50% of 0.5–15 (or 0.5–30) Hz power. Almost any EEG meets that because of its 1/f shape.
   - On the HMC sleep database (F4), **69% of wake epochs and 100% of N3 epochs** met it.
   - An **amplitude** criterion (share of each 30 s epoch covered by 0.5–2 Hz waves ≥ 75 µV peak-to-peak) gave ≥ 20% coverage in **24% of wake epochs vs 53% of N3 epochs** (median coverage 0 vs 0.22).
   - Kugler's "delta x% of the time" is a visual, amplitude-based judgement.
2. **Ocular artefact vs genuine deep delta.** Blinks and eye movements are large (often 100–500 µV), but Kugler's E-stage delta is **100–400 µV**. An amplitude ceiling alone would discard genuine E-stage EEG; revision 4's ~140 µV peak-to-peak ceiling already would. The two have to be told apart by **shape and timing**: isolated, monophasic, frontally maximal transients versus continuous, rhythmic delta.
   - Revision 3's eye test (kurtosis of 0.5–3.5 Hz over 10 s, plus near-absent alpha) also flagged abrupt on/off delta bursts as "eye".
3. **In sleep-lab wake, most frontal slow activity was not ocular** (HMC). F4's correlation with the EOG electrodes was −0.03/0.18 in wake versus 0.31/0.40 in N3, and good EOG regression removed only about 5% of wake delta power. In theatre (VitalDB), awake patients are eyes-open and anxious, and ocular activity is probably larger. We have not separated the two settings.
4. **Some awake patients show frontal alpha** resembling the anaesthetic frontal alpha of propofol and volatile agents. The alpha-signature rule in revision 4 therefore did not protect them.
5. **OpenIBIS-R depends on EMG.** Adding synthetic EMG (> 20 Hz, 2 µV rms) to anaesthetised VitalDB EEG raised it from 44–57 to 79–90. Its 40–47 Hz component lies in the EMG band. Like BIS, it would be expected to fall in an awake, paralysed patient.
6. **Agent dependence.** OpenIBIS-R reads higher than BIS under propofol TIVA than under volatile agents: by 7.3 points (95% CI 3.4–12.0) on 29 pre-registered fresh cases. TIVA EEG has 5–8 dB less 1–10 Hz power at the same recorded BIS. Any frontal scheme using absolute power or amplitude will meet the same agent effect.

## 7. Components already built (usable building blocks)

- **Cortical beta separated from EMG** (`oam/beta.py`, commit 8894146):
  - **Band:** 12.5–20 Hz only.
  - **Background model:** the spectrum is modelled as `A·f^−χ + B·f²/(f² + 30²)` (1/f plus a smooth high-pass EMG floor), fitted to log power over 3–45 Hz with peaks excluded iteratively.
  - **Output:** "excess" is band power over that background, in dB. "Not assessable" is flagged when the fitted EMG floor at 16 Hz exceeds 3× the cortical background.
  - **Synthetic tests:** EMG never raises the excess by more than ~0.15 dB; genuine 15–19 Hz beta reads 0.9 / 2.8 / 5.0 dB at 1 / 2 / 3 µV rms; moderate EMG lowers genuine beta by up to ~1 dB; the estimator's own scatter on 30 s of a pure 1/f background is about ±1 dB.
  - **VitalDB (20 cases):** within-case Spearman with the BIS monitor's EMG was +0.13 for raw 12.5–20 Hz power and −0.14 for the excess. Median excess by recorded BIS: 80–100 → 0.4 dB; 60–80 → 5.3 dB; 40–60 → 3.9 dB; < 40 → 3.1 dB. **Awake patients had EMG but no cortical beta rhythm.**
- **Optional EOG regression** (`oam/eog.py`): event-gated (learns only from 1 s blocks with > 40 µV EOG), using bipolar eye signals only (above-eye minus below-eye; left minus right), with coefficients capped at |b| ≤ 1.
  - Regressing on separate EOG electrodes removed 19% of N3 slow-wave power on HMC; the bipolar difference removed about 3%.
  - Fp1 must not be used as the above-eye electrode.
  - Optional by decision.
- **OpenBSR** for burst suppression (stage F), verified against Connor's code.
- **Playback:** VitalDB cases can be played through the monitor with the recorded BIS overlaid, for inspection.

## 8. Data available

| Dataset | What it offers | Limits |
|---|---|---|
| **VitalDB** (Lee HC et al., *Sci Data* 2022;9:279; CC BY 4.0) | 6,388 cases; 5,867 with raw BIS EEG + BIS + SQI. 2 frontal channels at 128 Hz; BIS, SQI, SR and EMG (70–110 Hz); MAC and propofol effect-site concentration (agent) | No responsiveness labels; BIS is not a reference; no EOG or occipital; awake periods short. **Already used (no longer a clean test set):** 1, 53, 59, 169, 188, 517, 535, 580, 710, 798, 941, 1142, 1812, 1894, 2264, 2329, 2362, 2434, 2450, 2850, 2974, 3030, 3158, 3209, 3467, 3573, 3958, 4016, 4080, 4109, 4150, 4355, 4496, 4504, 4514, 4613, 4622, 4685, 5046, 5305, 5431, 5437, 5729, 5784, 5848, 6144, plus the 60 cases drawn with `numpy.random.default_rng(2028).choice(eligible, 60)` from the eligible set excluding those |
| **HMC sleep staging** (PhysioNet, CC BY 4.0; Alvarez-Estevez & Rijsman, *PLoS ONE* 2021) | 151 nights. F4-M1, C4-M1, **O2-M1**, C3-M2, EOG E1/E2 (AASM), chin EMG; 256 Hz; AASM staging. SN001–SN018 already examined | Sleep is not anaesthesia |
| **Sleep-EDF Expanded** (PhysioNet, ODC-By) | Fpz-Cz, Pz-Oz, horizontal EOG; 100 Hz; R&K staging | Horizontal EOG only |
| **Cambridge propofol sedation** (Chennu et al.; University of Cambridge repository, CC BY 2.0 UK) | 20 volunteers, 91 channels, eyes closed; baseline, mild and moderate sedation, recovery; responsiveness and plasma propofol | Sedation, not GA; already cleaned and average-referenced (ocular artefact probably removed) |
| **Oxford ultra-slow propofol induction** (Ní Mhuircheartaigh et al., *Sci Transl Med* 2013; Zenodo, restricted) | Covers loss of consciousness | On request only |
| **Schuller's awake-paralysed EEG** (BIS sensor) | Decisive test of EMG independence | Not public; would need to be requested |
| **OAM-DATA** (planned UK prospective study) | Frontal BIS EEG plus recorded BIS/NOL, events, agents, and neuromuscular blockade timing; optional extra electrodes and an isolated forearm technique in a subset | Not yet approved; earliest 2027 |

## 9. Specific questions to address

1. **Is a safe frontal-only coarse stage achievable** without EMG or eye-movement evidence? What positive cortical markers of wakefulness exist on frontal EEG below ~20 Hz? (Examples to weigh: absence of large slow waves; beta excess; spectral slope; alpha reactivity, which needs stimuli; and others.) If wakefulness can only be inferred by the absence of anaesthetic signatures, what follows for safety?
2. **Coarse frontal levels:** propose the levels and their mapping to Kugler's substages. Narcotrend used a single A, B/C by theta, D0–D2, E, F0/F1. Which substages are genuinely unobservable frontally?
3. **Delta definition:** operationalise "delta x% of the time" with the ≥ 75 µV peak-to-peak rule. What should the frequency band and wave detection be, and how should D0 (≤ 30%) be handled? Should thresholds scale with a baseline, age, or agent?
4. **Blinks and eye movements versus E-stage delta (100–400 µV):** give a shape- and timing-based discriminator for one or two frontal channels, without EOG. Interhemispheric symmetry and polarity, rise and fall asymmetry, isolation versus rhythmicity, and duration are candidates. What should happen when the two are indistinguishable?
5. **Beta:** how should cortical beta (§7) enter the stages (B2 and C2 "increasing", D0 "moderate")? How do we handle "not assessable"?
6. **Agent and age effects** (propofol vs volatile; elderly patients with low-amplitude EEG): how should thresholds respond without becoming agent-specific guesswork?
7. **The paralysed-awake case:** we cannot test it on any data we have. What argument, simulation (for example, removing EMG from awake recordings, or using the Whitham paralysed spectra) or data request would give adequate assurance? What should the monitor display if it cannot tell?
8. **The full 16-substage scale with optional occipital electrodes:** what should O1/O2 add (posterior alpha and its blocking, anteriorisation of alpha), and how do we develop it given that HMC has O2 and Cambridge has full coverage?
9. **Validation design:**
   - dataset roles;
   - fresh-sample sizes;
   - pre-registered endpoints. Suggested starting points, which you may challenge: awake results staged D1–E ≤ 5% pooled; ≤ 10% of cases with > 25% awake results staged D1–E; maintenance results staged A ≤ 10%; INVALID fractions reported separately and bounded;
   - how to avoid circularity with BIS;
   - stopping rules if the frontal-only stage cannot pass.

## 10. Out of scope

- **Requiring extra electrodes** (decision §3.2).
- **EMG- or EOG-based evidence of state** (decision §3.1).
- **Commercial index internals,** except as published.
- **Nociception** (a separate project component).

## 11. Format of your answer

Use headed sections matching §1 items 1–6. Put thresholds in a single table with (K)/(L)/(O) provenance. Write pseudo-code in Python-like syntax. Keep the clinical-hazard discussion explicit and ranked. State plainly where the evidence runs out.
