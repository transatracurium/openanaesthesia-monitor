# Response to the depth-stage problem brief: an EMG-independent, frontal-EEG Kugler-type stage

*Prepared 14 Dec 2026 by Claude Fable 5.2, in answer to `plans/depth-stage-problem-brief-for-fable.md`. Sections 1–6 follow the brief's §1 deliverables. This is a design argument and a specification to test; nothing in it has been run on data. It is not regulatory advice.*

**How claims are marked.** **[F]** established fact, with a source. **[I]** reasonable inference from those facts. **[S]** speculation or a design guess. In the threshold table, **(K)** is from Kugler as paraphrased in the brief, **(L)** from other literature, **(O)** an OAM choice needing calibration.

**What I could and could not check.** References were checked in PubMed on 14 Dec 2026. Where a DOI is given I read the abstract in this run; where only a PMID is given I confirmed the paper exists and am describing its content from memory. I have not seen Kugler's 1981 book. The AASM manual and Rechtschaffen & Kales are cited from memory.

**Corrected 14 Dec 2026.** The original of this document took every (K) entry from the brief's paraphrase. The project lead then supplied the full text of Doenicke 2007, and every (K) row of §2.7 and the criteria in §1.4 and §2.6 were checked against its Table 1 (p. 984). The discrepancies are listed in "Corrections after checking Doenicke 2007, Table 1" below, and the affected passages have been changed in place. The original is the previous commit of this file.

---

## Summary

1. **A frontal-only, EMG-independent stage of the EEG *pattern* is probably achievable at seven coarse levels. A frontal-only indicator of *conscious state* is not**, by this or any published method. The first statement is an inference to be tested; the second rests on direct evidence (Gaskell 2017).
2. **There is no dependable positive cortical marker of wakefulness on a frontal pair below 20 Hz.** Wakefulness can only be inferred from the absence of anaesthetic signatures. The design consequence is that the lightest level is the default, every deeper level must be earned by positive, artefact-excluded evidence, and the lightest level is labelled "no anaesthetic pattern", never "awake".
3. **Revisions 2–4 failed for one underlying reason:** they treated slow activity as depth evidence unless something vetoed it. The proposal inverts this. Slow waves count only if they are large, bilateral, rhythmic runs that persist for 60 s.
4. **The paralysed, awake patient is the easy case for this design as far as artefact goes** (no blinks, no EMG, no movement). The remaining risks under paralysis are external rhythmic artefact, a calibration error in µV, and the irreducible one: a connected-conscious patient whose frontal EEG really does show alpha–delta.
5. **Three cheap experiments decide feasibility before any more VitalDB cases are spent** (§4.1): the ocular/slow-wave discriminator on HMC and Sleep-EDF, where EOG gives ground truth; a re-labelling of "awake" in VitalDB by drug timing instead of BIS; and awake-in-theatre negative controls.

## Corrections after checking Doenicke 2007, Table 1

Table 1 has two columns that matter here: **NCT**, the Narcotrend score (2000 and 2002 versions), and **VEC**, Kugler's refined visual criteria. The brief's stage table paraphrases the VEC column. Items 1–3 change the specification; the rest change provenance or wording.

| # | Where | What this document said | What Table 1 says | Change made |
|---|---|---|---|---|
| 1 | §1.4; §2.6 C0; §2.7 row 15 | Theta for 30%, 50% or continuously defines C0–C2, taken from Kugler's 1981 table as "(K)" | The VEC column gives **no theta percentage in C**. "Theta high 30% / 50% / continuous" is the **NCT column** (Narcotrend's C0/C1/C2). In VEC, C0–C2 are told apart by spindles, frontal beta, K-complexes and emerging delta | Relabelled. The 30% figure is "1981 per the brief; Narcotrend in Table 1", not a refined-criteria value |
| 2 | §1.4; §2.1; §2.7 rows 9–11 | 2007 is qualitative for D, so the 1981 table supplies 30/50/80%; D0 is **high** delta 10–30% | VEC gives the figures itself: D0 "δ-waves up to 30%", D1 "**high** δ-waves during 50% of time", D2 "predominating **slow** δ-waves during 80%". "High" first appears at **D1**; D0's delta has no amplitude qualifier. The "≤ 30 / ≤ 50 / ≤ 80%" form is the NCT column | §1.4 rewritten. Requiring 75 µV waves for D0 is now marked (O), not (K). The rule is kept because it errs towards a lighter reading; a `c_any`-based D0 is listed as an alternative to evaluate before G2 |
| 3 | §2.1; §2.4; §2.6 C1, C2; §2.7 row 19 | C1 is "frontal spindles", detected as a 10–14 Hz peak; "Kugler mentions 12–14/s" for spindles; ≥ 6 dB beta is used for C2 only | C1 is "abundant **β-rhythms** of increasing amplitude ('sleep spindles') frontally, and K-complexes, **low δ**". C2 is "abundant β (frontal), temporal transition to δ-waves, slow K-complexes". Spindles are called β or σ rhythms and **no frequency is given**. The only "12–14/s" in the table is in stage F (a 10–30 µV series superimposed on the bursts) | C1 and C2 are now both "abundant frontal beta", separated by delta (low in C1, emerging in C2). The 10–14 Hz spindle rule and its (K) label are withdrawn. The reason given for merging C0–C2 on the frontal pair is restated |
| 4 | §2.6 C0 | Not mentioned | C0 includes "**low β occipital**" alongside precentral β-spindles, and "increasing δ-waves" | Added to the C0 rule for the occipital scale as (K) concept, (O) number |
| 5 | §2.7 row 4 | "Kugler's delta is 0.5–3 /s" | True of E2 and F only. E0 is 2–3/s, E1 1–3/s; **no delta frequency is given for C or D** | Row reworded |
| 6 | §2.7 rows 6, 8, 12 | E amplitude 100 µV; upper range 400 µV; lowest frequencies 2 / 1 / 0.5 Hz | Confirmed. In addition E0's range is **100–300 µV** (E1, E2 and F: 100–400 µV), and E0–E2 all require "continuous" delta with "no (isolated) K-complexes or spindles". The table does not say peak-to-peak; that is assumed | Rows annotated |
| 7 | §2.7 row 11 | "(K) for 80% as the D2 ceiling" | VEC says D2 is slow delta "during 80%", a nominal value. The ceiling reading rests on the NCT column's "≤ 80%" | Row reworded |
| 8 | §2.7 rows 29, 30; brief's F row | Suppression "≤ 20 µV for 1–8 s" | Bursts are "**bilateral**" and "**irregular**" 0.5–3/s delta; the intervals are printed as "1–8/s duration with low 5–7/s activity not exceeding 20 µV". "1–8/s" is almost certainly a misprint for 1–8 s | Rows annotated; "bilateral" added to burst confirmation when two channels are present |
| 9 | §1.4; §2.6 A1 | The A1 conflict between "alpha diffusion" (1981) and "slowing alpha" (2007) | VEC A1 is "wakefulness with mental relaxation; slowing of α-frequency with up to 15% θ". "Alpha diffusion" appears in Table 1 only as Narcotrend's single A stage | Alpha slowing is the primary A1 sign; anteriorisation is kept as an (O) alternative |
| 10 | §1.4; §2.10 | The 2007 criteria are "specific to propofol" | The caption is narrower: adequate for propofol-induced sedation, hypnosis and anaesthesia "**in the absence of other neuroactive drugs**" | Stated in §1.4 and §2.10. Opioids and volatile agents are outside what Table 1 claims |
| 11 | §2.6 A0, B1 | A0 "theta < 15%"; B1 provenance "(O)" | A0: "predominant α-rhythm, low δ, θ, β", no number. B1: "moderate θ-waves of increasing amplitude with low δ, β" | A0's 15% confirmed as (O). B1 relabelled "(K) concept, (O) numbers" |

**Confirmed without change:** the 20 s epoch (row 1); theta "up to 15%" in A1 and "up to 30%" in A2 and B0 (row 15); the five channels Fp2, F4, C4, P4, O2 against A2; grapho-elements counted with a focus on C4, P4 and O2; the 10 min baseline; the footnote that some substages need separate analysis of frontal and non-frontal patterns; the Bland–Altman bias of −0.8 (95% CI −6.2 to 4.5) and −1.9 (−6.3 to 2.5) substages; discordant trends in 9 of 24 administrations; discrepancies concentrated at Narcotrend B2–C2.

**Two points in the paper that bear on the design and were not in the brief:**
- Table 1 lists K-complexes through C0–D0 and then requires "no isolated K-complexes" for E. A K-complex is a large, isolated slow wave, so removing isolated slow waves (the run rule, §2.3) is consistent with Kugler treating them as something other than delta [I].
- The authors found emergence, as scored visually, "accompanied by numerous K complexes", while Narcotrend "was already displaying wakefulness" (p. 990). Grapho-elements carry information that a frontal spectral method misses [F]. This design does not use them as evidence either; it only declines to count them as delta.

---

## 1. Diagnosis

### 1.1 Is the core goal achievable on frontal EEG alone?

It depends on which goal.

| Goal | Verdict | Basis |
|---|---|---|
| A rule-based stage of the frontal EEG pattern that is invariant to EMG and does not use eye movements as evidence | Achievable | [I] All staging features can be confined to 0.5–8 Hz plus the EMG-modelled beta excess already built |
| That stage reading "no anaesthetic pattern" in awake, unparalysed theatre patients at least 98–99% of the time | Uncertain; testable within weeks | [I] It turns on separating ocular, glossokinetic and movement artefact from delta using one or two channels |
| That stage reading "no anaesthetic pattern" in an awake, fully paralysed patient | Likely, but untested | [I] Paralysis removes most of the artefact that causes false delta; needs Schuller's recordings |
| A display that tells the anaesthetist the patient is unconscious | Not achievable safely | [F] Gaskell 2017, below |
| Kugler's 16 substages from the frontal pair | Not achievable | [F] Kugler's own method needs central, parietal and occipital channels |

**The decisive fact.** In an isolated forearm study with frontal EEG, six of 90 patients responded to command after intubation, and three of those six did so while showing an alpha–delta dominant frontal EEG whose spectra matched non-responders at the same sites. None of the derived indices discriminated responders (Gaskell et al., *Br J Anaesth* 2017;119:664–73, [doi](https://doi.org/10.1093/bja/aex170)) [F]. A perfect Kugler stage would have read D in those patients. So even if every rule below works, stage D or E does not exclude connected consciousness. This is not rare: response on the isolated forearm after intubation occurred in 4.6% of 260 adults (Sanders et al., *Anesthesiology* 2017;126:214–22, [doi](https://doi.org/10.1097/ALN.0000000000001479)) and 11% of 338 adults aged 18–40 (Lennertz et al., *Br J Anaesth* 2023;130:e217–24, [doi](https://doi.org/10.1016/j.bja.2022.04.010)) [F].

It follows that the output should be described and validated as **a stage of the EEG pattern produced by GABAergic anaesthetics**, which is what Kugler's scale is, and not as a measure of conscious state [I].

### 1.2 Why revisions 1–4 failed

The brief's own diagnoses (§6, 1–6) are sound. I would add five points and reorder them by importance.

**(a) The logic ran the wrong way round.** Revisions 2–4 accepted slow activity as evidence of depth and then tried to veto it (EMG gate, eye label, alpha requirement). Any veto that fails gives the dangerous error. With no positive marker of wakefulness available (§1.3), the only safe structure is the reverse: depth is shown only when a strict positive definition of cortical delta is met [I].

**(b) Frontal EEG lacks Kugler's wake marker.** Kugler's A stages are defined by posterior alpha: its amount, frequency and spread. At Fp1/Fp2, once EMG and ocular activity are excluded by decision, an awake eyes-open patient leaves a low-amplitude, featureless background. Revision 4's 45% INVALID rate in awake windows is that fact showing through [I].

**(c) The alpha gate in revision 4 was both unsafe and insensitive.** Unsafe, because awake eyes-closed alpha reaches the frontal electrodes by volume conduction (the brief's diagnosis 4). Insensitive, because older patients lose alpha power disproportionately under propofol and sevoflurane (Purdon et al., *Br J Anaesth* 2015;115 Suppl 1:i46–57, [doi](https://doi.org/10.1093/bja/aev213)) [F], and ketamine and nitrous oxide do not produce it (Akeju et al., *Clin Neurophysiol* 2016;127:2414–22, PMID 27178861; Foster & Liley, *Anesth Analg* 2011;113:758–65, PMID 21788312; from memory). On a frontal pair alone, alpha should not gate or raise the stage.

**(d) Some "awake" windows may not have been awake.** [S] "Awake" was defined as recorded BIS ≥ 80 before the first sustained BIS < 60. The BIS is smoothed and lags the raw EEG, so the last 30–60 s of such a window can contain induction slow waves that the BIS has not yet registered. A propofol bolus produces large frontal delta within about half a minute. Part of the 35% (revision 4) and of revision 3's 5.01% may therefore be correct readings scored as errors. This is checkable today: in TCI cases, define awake as "before the propofol and remifentanil pumps start" (§4.3).

**(e) Slow artefact in an awake theatre patient is not only ocular.** Talking and swallowing produce glossokinetic potentials (the tongue is a dipole), which are rhythmic, bilateral and in the delta band. Mask application, head movement, bag-mask ventilation and electrode pressure do the same. HMC wake, recorded lying still in a sleep laboratory, under-represents all of these, which fits the brief's diagnosis 3 that most HMC wake slow activity was not ocular [I]. A blink detector alone will not fix the theatre problem.

**(f) The amplitude criterion is montage-dependent.** [F, from memory of the AASM manual] The ≥ 75 µV slow-wave criterion is defined on a frontal derivation referenced to the contralateral mastoid (F4–M1). Kugler referenced to A2. A BIS sensor derivation spans a much shorter distance (forehead to temple) and will give smaller cortical amplitudes for the same brain state [I]. Thresholds tuned on VitalDB will not transfer unchanged to a Cyton montage, in either direction.

### 1.3 Brief question 1: positive cortical markers of wakefulness below 20 Hz

| Candidate | Evidence | Verdict for a frontal pair |
|---|---|---|
| Posterior alpha and its blocking | Textbook; Kugler's A stages | Not observable frontally in a dependable way; confounded with anaesthetic frontal alpha. Usable only with occipital electrodes |
| Absence of large slow waves | Sleep staging; the brief's HMC result | A negative marker. Necessary, not sufficient |
| Cortical beta excess (12.5–20 Hz) | OAM's own data: 0.4 dB awake vs 5.3 dB at BIS 60–80 (brief §7); light sedation raises frontal and central beta (Gugino et al., *Br J Anaesth* 2001;87:421–8, [doi](https://doi.org/10.1093/bja/87.3.421)) [F] | A marker of sedative drug effect, not of wakefulness. Beta is absent in the awake state, so its absence says nothing |
| Aperiodic spectral slope | The exponent separated wakefulness and ketamine from propofol and xenon unresponsiveness, in 5 subjects per agent with high-density EEG (Colombo et al., *NeuroImage* 2019;189:631–44, [doi](https://doi.org/10.1016/j.neuroimage.2019.01.024)) [F]. Lendner et al. (*eLife* 2020;9:e55092, [doi](https://doi.org/10.7554/eLife.55092)) fitted the slope at 30–45 Hz, as I recall from the full text | Promising but not ready. The Lendner band is EMG-dominated and is ruled out by decision §3.1. Below 20 Hz the slope is largely a restatement of how much delta there is, so it is not independent evidence. Evidence base is tiny. Record it as a research output only [I] |
| Alpha reactivity, evoked responses | Need stimuli | Out of scope for a passive monitor |
| Complexity measures (permutation entropy and similar) | Did not discriminate responders in Gaskell 2017 [F] | Not explainable, usually EMG-sensitive, and no evidence of benefit |
| Low overall amplitude | Awake frontal EEG is low voltage | Negative marker; also true of suppression and of low-voltage anaesthetised EEG in older patients |

**Conclusion [I].** Wakefulness on frontal EEG below 20 Hz is an inference from absence. What follows for safety:

1. **Default light.** With no evidence, the stage is the lightest level.
2. **Depth needs positive evidence** that has survived artefact exclusion, appears on both channels, and persists.
3. **Asymmetric timing.** Slow to deepen, immediate to lighten.
4. **Anything that mimics an anaesthetic signature in an awake brain produces the dangerous error**: surviving artefact, pathological slowing, natural sleep, dexmedetomidine. These define the hazard list (§3).
5. **Labels describe the pattern.** "No anaesthetic pattern" and "slow-wave pattern", not "awake" and "unconscious".

### 1.4 Reconciling the 1981 table with the 2007 criteria

Follow **Doenicke 2007 Table 1 (VEC column) as normative** (*Anesth Analg* 2007;105:982–92, PMID 17898377): it is the later, peer-reviewed refinement and it carries the amplitude and frequency figures for E and F. Its caption limits it to propofol "in the absence of other neuroactive drugs", which is narrower than the scope proposed in §2.10.

**Delta in D.** Table 1 gives the figures itself: D0 "δ-waves up to 30%", D1 "high δ-waves during 50% of time", D2 "predominating slow δ-waves during 80%". Read literally, 50% and 80% are nominal values, not bounds. The banding used here (D0 up to 30%, D1 30–50%, D2 50–80%, E above 80% and continuous) treats them as upper anchors. Support for that reading comes from the brief's 1981 table and from the Narcotrend column of Table 1 ("≤ 30%, ≤ 50%, ≤ 80%"), not from Kugler's refined wording, so the band edges are (K) for the numbers and (O) for their use as boundaries.

**"High" delta starts at D1, not D0.** Table 1 puts no amplitude qualifier on D0's delta. Requiring 75 µV waves for D0 (§2.1) is therefore an OAM choice. It reads lighter than Kugler would, which is the safe direction, and it is kept for that reason.

**Theta in C.** Table 1's refined criteria give no theta percentage for C0–C2. "Theta high 30% / 50% / continuous" is what Narcotrend uses, and what the brief reports from the 1981 table. Kugler's refined C substages rest on spindles, frontal beta, K-complexes and emerging delta. The 30% theta figure is kept as one route into the merged B2–C level, labelled accordingly.

**A1.** Table 1 defines A1 by slowing of the alpha frequency with up to 15% theta. "Alpha diffusion" survives in Table 1 only as Narcotrend's single A stage. The conflict is moot on the frontal pair, where A is not subdivided. With occipital electrodes, alpha slowing is the primary sign and anteriorisation an (O) alternative (§2.6).

One mismatch should be stated plainly. Applying Kugler's 30/50/80% to waves that must each reach 75 µV is **not Kugler-equivalent**. A visual rater counts lower-amplitude delta as delta time, and by the sleep convention only 20% coverage with such waves already makes stage N3 (roughly Kugler D). The combination will read lighter than Kugler at the same EEG [I], and more so at D0, where Kugler does not ask for "high" waves at all. That is the safe direction for awareness, but the D0 lower bound and possibly the percentages will need calibration (O).

---

## 2. Proposed algorithm specification (revision 5 candidate)

### 2.1 Coarse frontal-only scale (brief question 2)

| Coarse level | Display label | Kugler substages covered | Frontal evidence required |
|---|---|---|---|
| 0 | **A–B1** "no anaesthetic pattern" | A0, A1, A2, B0, B1 | None (default) |
| 1 | **B2–C** "sedative pattern" | B2, C0, C1, C2 | Cortical beta excess, or theta ≥ 30% of the time, or some qualifying delta |
| 2 | **D0** | D0 | High delta 10–30% of the time. (O): Table 1 does not require D0's delta to be high |
| 3 | **D1** | D1 | High delta 30–50% |
| 4 | **D2** | D2 | High delta ≥ 50% |
| 5 | **E** | E0, E1, E2 | Continuous delta of ≥ 100 µV |
| 6 | **F** | F | Burst suppression (OpenBSR) with confirmed burst pattern |
| – | **INVALID** | – | Too little usable signal, or contradictory evidence |

**Substages that are not observable frontally:**

- **A0 / A1 / A2.** They differ in the amount, frequency and spread of posterior alpha [F, Kugler's definitions].
- **B0 / B1.** Low theta against residual low alpha. On Fp channels this is not separable from background and residual ocular activity [I].
- **B2 against C0 by Kugler's own signs.** Vertex waves, precentral spindles and K-complexes after stimuli are central phenomena, and the last needs a stimulus [F]. The frontal surrogates are beta and theta.
- **C0 / C1 / C2.** Table 1 describes abundant frontal beta rhythms in both C1 ("sleep spindles", with low delta) and C2 (with transition to delta), so these are observable in principle, and the EMG-separated beta excess is the nearest existing measure. I merge them on the frontal pair because C0's signs are precentral and occipital, because the C1/C2 boundary then rests on a small delta difference that is not yet calibrated, and because Doenicke 2007 found the single-channel Narcotrend's errors concentrated at B2–C2 [F]. *(Corrected: the original gave "frontal spindles cannot be told from awake alpha" as the reason. Kugler's frontal spindles are beta-range rhythms, so that reason applies to an alpha-band detector, not to his criterion.)*
- **E0 / E1 / E2.** They differ only in the lowest delta frequency (2, 1, 0.5 /s). This is measurable frontally, but it depends on the amplifier's high-pass corner and on residual ocular drift below 1 Hz. Merged until validated [I].

D0–D2, E and F are the frontally observable part of the scale: anaesthetic delta is frontally dominant [F; Purdon et al., *PNAS* 2013;110:E1142–51, PMID 23487781, from memory].

### 2.2 Signal chain and montage

- **Channels:** left and right frontal (Fp1, Fp2), each against a common reference, plus ground.
- **Reference position [S, recommendation]:** place the reference on a mastoid. It is not an extra electrode, and it brings the derivation close to Kugler's (A2) and the AASM's (M1), so that the 75 µV and 100–400 µV criteria mean what their sources meant. If the reference stays on the forehead, all amplitude thresholds become (O) and must be recalibrated.
- **Sampling:** specify every filter in Hz. Develop at 128 Hz. Decimate the Cyton's 250 Hz to 125 Hz and show by test that stages are identical on the same signal resampled both ways (O).
- **Bands used for staging:** `slow` 0.5–4 Hz for wave detection; `theta` 4–7.5 Hz; `wide` 0.5–30 Hz for wave shape only; 12.5–20 Hz beta excess from `oam/beta.py`. **Nothing above 20 Hz changes the stage.** Activity at 25–45 Hz is used once, to delete movement-contaminated samples (§2.3).
- **Calibration is safety-critical.** Because thresholds are in absolute µV, a gain error of 2× turns a 40 µV background into "high delta". The Cyton needs a calibration signal check at start-up and an impedance check; failure gives INVALID.
- **A caveat on VitalDB [I, to verify].** To my knowledge the BIS Quatro sensor's two channels are ipsilateral and share electrodes; they are not Fp1 and Fp2. The bilateral agreement test below is therefore much weaker on VitalDB than it will be on the Cyton montage, and horizontal eye movements will look different. Check which sensor and derivation VitalDB recorded (this is already on the project's to-do list for the engine version).

### 2.3 Artefact handling

Constraint §3.1 is read strictly: artefact **removes time from both numerator and denominator**. It never counts as "not delta", because that would let eye movements lower the stage.

| Step | Rule | Effect |
|---|---|---|
| Hard faults | Saturation, lead-off, failed calibration, absolute value > 250 µV, step > 150 µV within 20 ms | Samples removed |
| Movement bursts | A slow deflection coinciding with a 25–45 Hz envelope above 5× its running median | Samples ± 0.5 s removed. Removal only |
| Ocular-type transient (blink, vertical movement) | On `wide`: monophasic (unipolarity ≥ 0.6), main lobe ≤ 400 ms at half height, and ≥ 4× the local background | Wave ± 0.1 s removed |
| Step-type transient (saccade, electrode pop) | Steepest flank's 10–90% rise time ≤ 10% of the wave period (a sinusoid gives 30%) | Removed |
| Unilateral activity | Wave on one channel without a partner on the other: overlap < 50%, amplitude ratio outside 0.5–2, or correlation < 0.7 | Removed |
| Isolated slow waves | Any surviving wave that is not part of a run of ≥ 3 abutting waves with period CV ≤ 0.5 | Removed, not counted either way |
| Too little left | Usable time < 50% of the 20 s epoch | Epoch INVALID |

**Brief question 4: telling blinks from E-stage delta.** What the physics allows:

- **Polarity and distribution.** Blinks give positive, bifrontal potentials maximal at Fp1 and Fp2 (Iwasaki et al., *Clin Neurophysiol* 2005;116:878–85, [doi](https://doi.org/10.1016/j.clinph.2004.11.001)) [F]. They are monophasic with a return to baseline. Cortical slow waves are biphasic.
- **Isolation.** A blink stands on a flat background, the "order of magnitude" in the project lead's observation. E-stage delta is continuous, so each wave's neighbours are other waves and the isolation ratio is near 1.
- **Rhythmicity.** Continuous delta forms abutting runs with similar periods. Blinks and saccades are irregular.
- **Interhemispheric symmetry is a weak discriminator for blinks** [I]. Blinks, vertical eye movements and frontal delta are all bilateral and in phase at Fp1/Fp2. Symmetry is useful for the opposite purpose: rejecting horizontal eye movements (antiphase), electrode artefacts and one-sided movement.
- **Shape must be measured on the wideband signal.** A 0.5–4 Hz filter turns a blink into a biphasic wavelet. This is probably why revision 3's kurtosis test, computed on 0.5–3.5 Hz, confused abrupt delta bursts with eye movements [I].

**When the two cannot be told apart,** the wave is removed as data. If removals exceed half the epoch the result is INVALID. A run of real delta misread as ocular therefore gives INVALID, not a lighter stage, and a missed ocular wave still has to pass the run, bilateral and 60 s persistence tests before it can deepen the display.

**Residual weaknesses, stated plainly [I]:**
- Rhythmic vertical eye movements, eyelid flutter and glossokinetic potentials can form bilateral runs. The run rule will not stop them; only the 60 s persistence rule and the EMG-coincidence deletion stand in the way.
- Slow rolling eye movements of drowsiness are mainly horizontal. A bilateral montage rejects them as antiphase; a unilateral BIS sensor cannot.
- A unilateral frontal lesion, a craniotomy flap or a displaced sensor will fail the bilateral test continuously and give persistent INVALID.

### 2.4 Features

**Slow waves (brief question 3).** Detect waves on `slow` between successive positive-going zero crossings; keep periods of 0.25–2 s (0.5–4 Hz); measure peak-to-peak amplitude within the wave. This is the standard zero-crossing family of detectors used for sleep slow waves (Massimini et al., *J Neurosci* 2004;24:6862–70, PMID 15295020, from memory; Carrier et al., *Eur J Neurosci* 2011;33:758–66, [doi](https://doi.org/10.1111/j.1460-9568.2010.07543.x), who use > 75 µV and < 4 Hz) [F]. After the exclusions in §2.3, surviving waves in runs are "cortical". Three coverage fractions are computed over usable time, requiring the wave on both channels:

- `c_any`: cortical waves ≥ 40 µV, 0.5–4 Hz.
- `c_high`: cortical waves ≥ 75 µV, 0.5–2 Hz (decision §3.6).
- `c_E`: cortical waves ≥ 100 µV, 0.5–3 Hz (Kugler's E criterion).

**D0** is the band `0.10 ≤ c_high < 0.30`. The lower bound is the one number here with no source at all; it exists so that a single run in 20 s does not make a stage.

**Theta.** Fraction of usable time in which the 4–7.5 Hz envelope exceeds a threshold (20 µV peak-to-peak equivalent as a starting value). Kugler gives only "low", "moderate" and "high", so the amplitude is (O).

**Beta (brief question 5).** Use the built excess over the 1/f + EMG background.
- Excess ≥ 3 dB, sustained, raises A–B1 to **B2–C**. The value sits above the estimator's ± 1 dB scatter and between OAM's awake (0.4 dB) and sedated (5.3 dB) medians.
- Excess ≥ 6 dB is "abundant" and is used only in the 16-substage scale (C1 and C2, which Table 1 both describe as abundant frontal beta).
- Table 1 calls spindles "β-spindles (σ-rhythms)" without a frequency. Conventional sigma is about 11–15 Hz (from memory), which straddles the lower edge of the 12.5–20 Hz band. Whether the band should reach down to 11 Hz is an open (O) question; lowering it brings it closer to awake and anaesthetic alpha.
- Use the **level**, not a trend. "Increasing" needs a baseline the monitor may not have.
- Beta **never gates D, E or F**. Kugler's "moderate beta" in D0 is descriptive.
- **"Not assessable"** means beta is unknown. The stage is then computed without it and the display carries a flag. The only possible consequence is reading A–B1 where B2–C was true, which is the harmless direction.
- A patient given midazolam who is awake and talking will read B2–C. That is a correct statement about the EEG pattern and another reason the label must not say "awake" or "asleep".

**Alpha and spindles.** Measured and displayed. **Not used for staging on the frontal pair**, for the reasons in §1.2(c).

**Burst suppression.** OpenBSR as built. F additionally requires a confirmed burst pattern (§2.5).

### 2.5 Stage logic and timing

1. Compute a raw stage every 5 s from the last 20 s (Kugler's epoch length).
2. Priority: INVALID → F → E → D2 → D1 → D0 → B2–C → A–B1.
3. **Displayed stage = the lightest raw stage in the last 60 s.** One rule gives both behaviours: lightening shows at the next update, and deepening needs 60 s of agreement.
4. If more than half of the last 60 s is INVALID, display INVALID. A stale stage is never held.
5. **F needs more than low amplitude.** A flat trace is also what a detached electrode, a low-voltage awake EEG and a dead amplifier look like. F is shown only if OpenBSR reports suppression **and** at least three burst–suppression alternations are seen with bursts ≥ 4× the suppression amplitude, **or** the display was at D0 or deeper within the previous 5 min. A flat trace with neither is shown as "INVALID: low amplitude, suppression or signal fault?".

### 2.6 Full 16-substage scale with optional occipital electrodes (brief question 8)

**What O1/O2 add:**
- **Posterior alpha**: its presence, the fraction of time present, its peak frequency, and its loss. This is Kugler's A0–A2 and B0.
- **Anteriorisation index**: frontal alpha power over occipital alpha power, in dB. Alpha that is larger occipitally is the awake rhythm; alpha that is larger frontally is the anaesthetic one (Tinker et al., *Anesthesiology* 1977;46:252–9, PMID 402870; Purdon 2013; Vijayan et al., *J Neurosci* 2013;33:11070–5, PMID 23825412; all from memory) [F]. This resolves the awake-alpha problem that defeated revision 4.
- **Occipital beta**: Table 1's C0 includes "low β occipital" beside precentral β-spindles. An occipital channel can test that directly.
- **Posterior delta**: loss of consciousness was accompanied by spread of delta and theta to posterior regions (Gugino 2001) [F]. A second, non-ocular view of slow waves helps D and E and corroborates that a frontal wave is cortical. The converse does not hold: a frontal wave with no occipital partner is not thereby ocular.

| Substage | Rule with occipital electrodes | Provenance |
|---|---|---|
| A0 | Occipital alpha ≥ 50% of the time, posterior-dominant; theta < 15% | (K) concept, (O) numbers |
| A1 | As A0, but alpha peak ≥ 0.5 Hz below baseline (Table 1's sign), or anteriorisation index risen ≥ 3 dB from baseline (1981 "alpha diffusion", per the brief); theta ≤ 15% | (K) alpha slowing and 15%; (O) rest. Needs a baseline; without one, report "A0–A1" |
| A2 | Occipital alpha 10–50% of the time; theta ≤ 30% | (K) 30%; (O) |
| B0 | Occipital alpha < 10%; theta ≤ 30%, below amplitude threshold | (K), (O) |
| B1 | As B0 with theta above amplitude threshold | (K) concept ("moderate θ of increasing amplitude"), (O) numbers |
| B2 | B-level theta plus beta excess ≥ 3 dB | (K) concept, (O) |
| C0 | Theta ≥ 30% of the time; `c_any` ≥ 0.05; occipital beta excess < 3 dB | Theta 30%: 1981 table per the brief, Narcotrend column in Table 1; not in the refined criteria. "Diffuse θ, increasing δ, low β occipital": (K) concept. Numbers (O) |
| C1 | Frontal beta excess ≥ 6 dB with `c_any` < 0.10 | (K) concept ("abundant β-rhythms ('sleep spindles') frontally, low δ"), (O) numbers. *Corrected: was a 10–14 Hz peak rule* |
| C2 | Frontal beta excess ≥ 6 dB with `c_any` ≥ 0.10 and `c_high` < 0.10 | (K) concept ("abundant β (frontal), transition to δ-waves"), (O) numbers |
| D0–D2 | As the coarse scale | |
| E0 / E1 / E2 | E, with ≥ 80% of waves at 2–3 Hz / all waves ≥ 1 Hz / waves below 1 Hz present for ≥ 20% of the time | (K) bands, (O) fractions. Table 1 also caps E0 at 300 µV (400 µV for E1, E2); not used |
| F | As the coarse scale | |

Where several C rules hold, take the deepest. K-complexes and vertex waves, which Table 1 uses in B2–D0, are not detected by any rule here.

**Limits of this scale, stated plainly:**
- Fp plus O is **not Kugler's montage**. C4 and P4 are missing, so vertex waves, precentral spindles and K-complexes remain unobserved. The B2, C0 and C1 rules are OAM surrogates. This yields 16 labels, and whether they agree with Kugler's visual classification is unknown.
- **There may be no reference standard to validate it against** [I]. Validation as "Kugler" needs raters trained in his visual method scoring five-channel recordings. If none can be found, the 16-substage scale can only be offered as "Kugler-derived", with agreement against a Narcotrend recorded alongside as a weak substitute (itself single-channel and proprietary).

**How to develop it:**
- **HMC (O2-M1 with F4-M1):** posterior alpha in wake, its loss at sleep onset, and slow-wave spread in N3. Good for A0–B1 and for the posterior delta rule. Sleep is not anaesthesia, and there is no anteriorisation.
- **Cambridge (Chennu et al., *PLoS Comput Biol* 2016;12:e1004669, PMID 26764466):** anteriorisation through propofol sedation, with responsiveness and plasma concentrations. Re-reference to approximate the OAM derivation. Twenty subjects, already cleaned; use leave-one-subject-out and treat as development only.
- **Neither covers general anaesthesia with occipital leads.** D–F with occipital corroboration has to wait for the optional-electrode subset of OAM-DATA.

### 2.7 Thresholds, with provenance

| # | Parameter | Value | Source |
|---|---|---|---|
| 1 | Epoch length | 20 s | (K) |
| 2 | Update interval | 5 s | (O) |
| 3 | Highest frequency allowed to change the stage | 20 Hz | (O), motivated by (L) Whitham 2007: 10–200-fold EMG effect above 20 Hz |
| 4 | Slow-wave detection band | 0.5–4 Hz | (O). Table 1 gives delta frequencies only for E and F (2–3, 1–3, 0.5–3 /s) (K); none for C or D |
| 5 | "High" delta wave | ≥ 75 µV p-p, 0.5–2 Hz | (O) by decision §3.6; (L) AASM/R&K criterion, defined for a frontal–mastoid derivation |
| 6 | E-grade delta wave | ≥ 100 µV p-p, 0.5–3 Hz | (K): 100–300 µV in E0, 100–400 µV in E1 and E2. Peak-to-peak is assumed; the table does not say |
| 7 | Low-grade delta wave (`c_any`) | ≥ 40 µV p-p, 0.5–4 Hz | (O) |
| 8 | Absolute amplitude limit | ± 250 µV (500 µV p-p) | (O); Kugler's upper range is 400 µV in E1, E2 and F (K) |
| 9 | D0 lower bound | `c_high` ≥ 0.10 | (O), no source. Using high waves for D0 at all is (O): Table 1's D0 is "δ-waves up to 30%" with no amplitude qualifier |
| 10 | D0 / D1 / D2 boundaries | `c_high` 0.30 / 0.50 | (K) for the figures 30% and 50%; (O) for reading "high δ during 50%" as the D1 ceiling (supported by the Narcotrend column's ≤ 50%) |
| 11 | E "continuous" | `c_E` ≥ 0.80 | (K) for 80% as D2's nominal value ("slow δ during 80%"); (O) as a D2 ceiling and as the meaning of "continuous" |
| 12 | E0 / E1 / E2 lowest frequency | 2 / 1 / 0.5 Hz | (K), confirmed |
| 13 | Theta band | 4–7.5 Hz | (O); band edges not given in the brief |
| 14 | Theta amplitude threshold | 20 µV p-p equivalent | (O) |
| 15 | Theta time for A1 / A2–B0 / C | ≤ 15% / ≤ 30% / ≥ 30% | (K) for 15% and 30% in A1, A2 and B0. The ≥ 30% for C is **not** in the refined criteria: Narcotrend column of Table 1; 1981 table per the brief |
| 16 | Beta band and background model | 12.5–20 Hz; 1/f + EMG floor | (O), built |
| 17 | Beta "present" (B2) / "abundant" (C1, C2) | ≥ 3 dB / ≥ 6 dB | (O); the words "increasing" and "abundant" are (K) |
| 18 | Beta "not assessable" | EMG floor at 16 Hz > 3× cortical background | (O), built |
| 19 | Alpha peak (occipital scale only) | 7.5–12.5 Hz, ≥ 3 dB over aperiodic fit | (O); peak-over-background method (L) Donoghue et al., *Nat Neurosci* 2020;23:1655–65, PMID 33230329. *Corrected: the 10–14 Hz spindle band and its "(K) 12–14 /s" label are withdrawn. Table 1 gives spindles no frequency; its 12–14/s is a feature of stage F* |
| 20 | Anteriorisation index for "anaesthetic alpha" | ≥ 0 dB | (O); concept (L) Tinker 1977, Purdon 2013 |
| 21 | Ocular transient | unipolarity ≥ 0.6; lobe ≤ 400 ms; ≥ 4× background | (O); polarity and distribution (L) Iwasaki 2005 |
| 22 | Step transient | 10–90% rise ≤ 10% of period | (O) |
| 23 | Bilateral agreement | overlap ≥ 50%; amplitude ratio 0.5–2; r ≥ 0.7 | (O) |
| 24 | Run | ≥ 3 waves; gap ≤ 0.5 s; period CV ≤ 0.5 | (O) |
| 25 | Movement-burst deletion | 25–45 Hz envelope > 5× running median, ± 0.5 s | (O); deletion only |
| 26 | Usable fraction for a valid epoch | ≥ 50% | (O), as revision 4 |
| 27 | Deepening persistence | 60 s | (O) |
| 28 | Lightening persistence | none | (O) |
| 29 | F: suppression | OpenBSR ≥ 10% over 60 s | (L) Connor 2025 for the method; (O) for 10%. Kugler: intervals of low 5–7/s activity not exceeding 20 µV (K), used as a cross-check. Their duration is printed as "1–8/s", taken to mean 1–8 s |
| 30 | F: burst confirmation | ≥ 3 alternations, bursts ≥ 4× suppression amplitude and, with two channels, present on both; or D0+ within 5 min | (O); "bilateral bursts" is (K) |
| 31 | Baseline scaling | Amplitude thresholds may be **raised** to 1.5× the baseline's 95th-percentile slow-wave amplitude; never lowered | (O) |

Twenty-seven of the 31 rows are wholly or partly (O). (The original count was 26; the check against Table 1 moved row 10 to "partly (O)" and showed that row 15's figure for C is not from the refined criteria.) Only the epoch length, the E amplitude, the E0/E1/E2 frequencies and the 15% and 30% theta figures are Kugler's without qualification. That is the true state of the evidence: Kugler supplies the structure, the E and F figures and the 15/30/50/80% values, and almost every number needed to turn a visual scheme into code is an OAM choice.

### 2.8 Pseudo-code

```python
FS = 128                      # Hz, after resampling
EPOCH_S, HOP_S, HOLD_S = 20, 5, 60
A_ANY, A_HIGH, A_E = 40.0, 75.0, 100.0      # µV p-p; may be RAISED by baseline, never lowered
ORDER = ["A-B1", "B2-C", "D0", "D1", "D2", "E", "F"]   # light -> deep

def bands(x):                                  # x: one channel, µV
    return dict(wide=bandpass(x, 0.5, 30),     # shape tests only
                slow=bandpass(x, 0.5, 4),      # wave detection
                theta=bandpass(x, 4, 7.5),
                hf=envelope(bandpass(x, 25, 45)))   # used ONLY to delete samples

def detect_waves(slow):
    zc = positive_going_zero_crossings(slow)
    waves = []
    for a, b in zip(zc[:-1], zc[1:]):
        period = (b - a) / FS
        if 0.25 <= period <= 2.0:              # 0.5-4 Hz
            seg = slow[a:b]
            waves.append(Wave(a, b, freq=1 / period, pp=seg.max() - seg.min()))
    return waves

def shape_label(w, wide, background_pp):
    seg = wide[w.start - FS // 4 : w.end + FS // 4]
    seg = seg - median(flanks(seg))
    pos, neg = area(seg.clip(min=0)), area((-seg).clip(min=0))
    unipolarity = abs(pos - neg) / (pos + neg)          # 1 = monophasic, 0 = symmetric
    lobe_ms = half_height_width_ms(dominant_lobe(seg))
    isolation = w.pp / background_pp                    # background: usable `wide` in the 4 s either side
    rise_frac = fastest_10_90_rise_s(seg) / (1 / w.freq)
    if unipolarity >= 0.6 and lobe_ms <= 400 and isolation >= 4:
        return "OCULAR"                                 # blink / vertical eye movement type
    if rise_frac <= 0.10:
        return "STEP"                                   # saccade or electrode pop
    return "CANDIDATE"

def epoch_features(L, R):                               # 20 s of each channel
    bL, bR = bands(L), bands(R)
    bad = hard_fault_mask(L, R)                         # saturation, lead-off, |x| > 250 µV, steps
    bad |= movement_burst_mask(bL, bR)                  # slow deflection + hf burst, +/- 0.5 s

    wavesL = [(w, shape_label(w, bL["wide"], local_bg(bL, w))) for w in detect_waves(bL["slow"])]
    wavesR = [(w, shape_label(w, bR["wide"], local_bg(bR, w))) for w in detect_waves(bR["slow"])]

    candidates = []
    for w, label in wavesL:
        partner = match(w, wavesR)                      # overlap >= 50 %, pp ratio 0.5-2, r >= 0.7
        if label != "CANDIDATE" or partner is None or partner.label != "CANDIDATE":
            bad[w.start - FS // 10 : w.end + FS // 10] = True      # removed as data
        else:
            candidates.append(merge(w, partner))        # pp = the smaller of the two
    bad |= unmatched_span(wavesR, wavesL)               # right-only waves are removed too

    cortical = []
    for run in group_runs(candidates, max_gap_s=0.5):
        if len(run) >= 3 and cv([1 / w.freq for w in run]) <= 0.5:
            cortical += run
        else:
            for w in run:                               # isolated slow waves: removed, not counted
                bad[w.start:w.end] = True

    usable_s = EPOCH_S - bad.sum() / FS
    if usable_s < 0.5 * EPOCH_S:
        return None                                     # INVALID epoch

    def coverage(min_pp, fmin, fmax):
        return sum(w.duration_s for w in cortical
                   if w.pp >= min_pp and fmin <= w.freq <= fmax and not bad[w.start:w.end].any()) / usable_s

    return dict(c_any=coverage(A_ANY, 0.5, 4),
                c_high=coverage(A_HIGH, 0.5, 2),
                c_E=coverage(A_E, 0.5, 3),
                theta_cov=fraction_above(theta_envelope(bL, bR), 20.0, exclude=bad),
                beta=beta_excess_db(L, R),              # oam/beta.py; None if not assessable
                bsr=openbsr(L, R))

def raw_stage(f, recent_display):
    if f is None:
        return "INVALID"
    if f["bsr"] >= 0.10:
        if burst_pattern_confirmed() or was_D0_or_deeper(recent_display, within_s=300):
            return "F"
        return "INVALID"                                # flat trace of unknown cause
    if f["c_E"] >= 0.80:    return "E"
    if f["c_high"] >= 0.50: return "D2"
    if f["c_high"] >= 0.30: return "D1"
    if f["c_high"] >= 0.10: return "D0"
    if f["theta_cov"] >= 0.30 or f["c_any"] >= 0.10 or (f["beta"] is not None and f["beta"] >= 3.0):
        return "B2-C"
    return "A-B1"

def displayed_stage(raw_history):                       # raw stages from the last HOLD_S seconds
    if raw_history.count("INVALID") > len(raw_history) / 2:
        return "INVALID"
    valid = [s for s in raw_history if s != "INVALID"]
    return min(valid, key=ORDER.index)                  # lightest in the last 60 s
```

Notes for the implementer:
- `bad` removes time from numerator and denominator alike. No artefact class lowers a coverage figure.
- `merge` takes the smaller of the two channels' amplitudes, so one loud channel cannot carry a wave over a threshold.
- The 25–45 Hz envelope touches only `bad`. A unit test should confirm that adding stationary synthetic EMG changes no D, E or F decision, and can change B2–C to A–B1 only via "beta not assessable".
- INVALID epochs are ignored by the running minimum unless they are the majority of the window. A stricter variant, in which any INVALID epoch in the last 60 s blocks deepening, is worth testing (O).

### 2.9 Display

- Show the level, the label ("no anaesthetic pattern", "sedative pattern", "slow-wave pattern", "burst suppression") and the evidence that produced it: `c_high`, `c_E`, beta excess, BSR, and percent of time removed.
- A permanent line: **"EEG pattern only. Does not exclude awareness."**
- INVALID always carries its reason.
- **OpenIBIS-R must not sit beside the stage as a co-equal number** while it depends on EMG (brief §6, diagnosis 5). Under neuromuscular block it would be expected to fall while the stage stays at A–B1, and a clinician shown both will tend to believe the familiar 0–100 number [I].

### 2.10 Age and agent (brief question 6)

- **Age.** Older patients have EEG amplitudes two- to three-fold smaller under propofol and sevoflurane (Purdon 2015) and smaller delta power in deep stages after age 70 (Schultz et al., *Acta Anaesthesiol Scand* 2004;48:27–34, [doi](https://doi.org/10.1111/j.1399-6576.2004.00258.x)); slow-wave amplitude in sleep already falls by middle age (Carrier 2011); power at slow-wave saturation falls with age (Warnaby et al., *Anesthesiology* 2017;127:645–57, [doi](https://doi.org/10.1097/ALN.0000000000001759)) [F]. A fixed 75 µV rule will therefore read older patients lighter than they are [I].
- **Do not lower thresholds by age or baseline in the version that goes to validation.** Lowering moves errors towards the dangerous side, and there is no evidence that an awake baseline predicts the slow-wave amplitude a brain can reach [S]. Baseline may only raise thresholds (row 31), which protects the patient whose awake EEG already contains large slow activity.
- **Instead, compute a second, relative coverage** (threshold scaled to the patient's own background) as a research output, and compare the two in OAM-DATA across age strata. Individual saturation (Ní Mhuircheartaigh et al., *Sci Transl Med* 2013;5:208ra148, PMID 24154602; Warnaby 2017) is the most principled individual scale, but it can only be identified after the patient has passed through it.
- **Agent.** No agent-specific thresholds. Declare the intended scope as propofol and the volatile ethers. Note that this is wider than the source: Table 1's caption offers the refined criteria for propofol "in the absence of other neuroactive drugs", so their use with volatile agents or alongside opioids is an extension by OAM [I]. The extension rests on the frontal signatures of propofol and sevoflurane being alike (Akeju et al., *Anesthesiology* 2014;121:990–8, [doi](https://doi.org/10.1097/ALN.0000000000000436)) [F]. Outside that scope the stage still describes the pattern but its relation to drug effect breaks down: ketamine and nitrous oxide (little slow-wave or alpha signature), dexmedetomidine (sleep-like spindles and slow waves in a rousable patient; Akeju et al., *Anesthesiology* 2014;121:978–89, PMID 25187999, from memory), and opioid-dominant techniques.
- **The TIVA finding.** OAM found 5–8 dB less 1–10 Hz power under TIVA than under volatile agents at the same recorded BIS. With absolute thresholds the stage will read TIVA lighter at equal BIS [I]. Whether that is an error cannot be decided from these data, because BIS is not the truth. It needs response data (§4). Report all results by agent.

---

## 3. Failure modes and hazards, ranked by clinical consequence

**Rank 1. A patient who is awake or connected-conscious is shown at D, E or F.**

| # | Mechanism | Can this design prevent it? | Mitigation |
|---|---|---|---|
| 1a | Real alpha–delta EEG in a connected-conscious patient (Gaskell 2017) | **No.** Irreducible on frontal EEG | Pattern labels; permanent caveat; never claim unconsciousness; isolated forearm subset in OAM-DATA to measure how often it happens |
| 1b | External rhythmic artefact under paralysis (ventilation, surgical movement, warming devices, pulse under an electrode) counted as delta | Partly | Bilateral agreement, amplitude ≥ 75 µV, persistence. **Not testable on anaesthetised patients**, where the truth is "deep" anyway; needs awake-in-theatre controls (§4.4) |
| 1c | Ocular, glossokinetic or movement artefact in an awake, unparalysed patient passing as rhythmic delta | Partly | §2.3 chain, 60 s persistence. This is what the HMC and VitalDB endpoints measure |
| 1d | Amplitude scale error (gain, electrode, montage) inflating µV | Yes, if engineered | Start-up calibration and impedance checks; INVALID on failure |
| 1e | Flat trace (lead fault, low-voltage awake EEG) read as F | Largely | Burst confirmation rule (§2.5) |
| 1f | Pathological awake slowing: encephalopathy, dementia, delirium, post-ictal state, raised intracranial pressure, young children | No | Exclusions in the intended use; baseline may raise thresholds; a large-delta baseline should trigger a warning |
| 1g | Rousable states with a slow-wave pattern: natural sleep, dexmedetomidine | No. The pattern reading is correct | Scope statement; pattern labels |
| 1h | A stale deep stage held through signal loss | Yes | No hold; INVALID after 30 s of majority-invalid data |

**Rank 2. Lightening is shown late.** The running-minimum rule shows lightening at the next 5 s update, limited by the 20 s epoch. Abrupt emergence is real: 31% of 100 patients went straight from slow-wave anaesthesia to waking (Chander et al., *PLoS One* 2014;9:e106291, [doi](https://doi.org/10.1371/journal.pone.0106291)) [F]. No frontal stage gives warning of that.

**Rank 3. A deeply anaesthetised patient is shown as light**, encouraging more drug (hypotension, burst suppression, slower emergence).
- Older patients below the amplitude thresholds (§2.10).
- TIVA with remifentanil, ketamine, nitrous oxide.
- "Non-slow-wave anaesthesia", a maintenance pattern with low delta and spindle power described by Chander 2014 [F]. It will read A–B1 or B2–C.
- **Suppression that OpenBSR misses.** A suppressed EEG has no delta and no beta and would read "no anaesthetic pattern". The stage is only as safe at the deep end as the suppression detector, whose concordance with the BIS monitor's SR on VitalDB was 0.45–0.94 in OAM's check.

**Rank 4. Too much INVALID.** Not directly harmful, but an often-blank primary output will be ignored in favour of whatever number is always present. On this monitor that is OpenIBIS-R, which carries the very EMG dependence the stage was built to avoid [I].

**Rank 5. Misreading of labels.** Letters A–F look like a consciousness scale. Mitigated by wording and by training, and worth testing in the usability study (phase 2 of the routing plan).

**Rank 6. Over-trust in the paralysed case because the stage is "EMG-independent".** EMG independence removes one known failure of BIS, Entropy and Conox. It does not make the stage a detector of awareness under paralysis (1a, 1b).

---

## 4. Validation plan

### 4.1 Order of work, with go/no-go gates

| Gate | Question | Data | Cost |
|---|---|---|---|
| **G0** | Does the code obey the EMG rule and the calibration rule? | Synthetic and bench | Days |
| **G1** | Can one or two frontal channels separate ocular activity from slow waves? | HMC, Sleep-EDF | Days to weeks |
| **G2** | Does the stage read light in awake theatre patients and not light in maintenance? | VitalDB, fresh, pre-registered | Weeks |
| **G3** | Is it unchanged by paralysis in awake volunteers? | Schuller's recordings | Depends on access |
| **G4** | Prospective confirmation, awake-in-theatre controls, response under anaesthesia, age and agent strata, optional electrodes | OAM-DATA | 2027 onwards |

Each gate uses data the previous gates never touched. Failure at G1 or G2 triggers the stopping rules in §4.6. **Display to clinicians should not be considered before G4.**

### 4.2 Dataset roles and separation

| Dataset | Role | Split |
|---|---|---|
| HMC | G1 development and test. EOG gives independent labels for ocular events; AASM stages give wake and N3 | SN001–SN018 (already examined) plus a seeded draw of 50 further nights for development; the remaining 83 nights locked as the test set |
| Sleep-EDF Expanded | G1 secondary test. Fpz is closer to the OAM site than F4 | Test only; horizontal EOG only, so vertical events are unlabelled |
| VitalDB, cases already used | Development and threshold calibration | The 46 listed cases, the 60 seeded cases, and any others already opened |
| VitalDB, fresh | G2 test | One seeded, pre-registered draw per attempt; record the seed and the exclusion list before opening any file |
| VitalDB regional or sedation cases | Awake-in-theatre negative controls [S: as I recall, the clinical table has an anaesthesia-type field that includes spinal and sedation cases; check how many have BIS EEG] | Half development, half test |
| Cambridge | Development of the occipital rules; check that the stage rises through sedation and returns on recovery | Leave-one-subject-out; not a test set |
| Oxford ultra-slow induction | Test that the stage deepens monotonically across loss of response | Test only, on request |
| Wisconsin/Finland serial-awakening data (Wehrman 2025, in `plans/prior-work.md`) | Relation of stage to connected, disconnected and unconscious states under propofol and dexmedetomidine | Test only, if the authors will share |
| Schuller's awake-paralysed recordings | G3 | **Test only, never development.** Pre-register before requesting |
| OAM-DATA | G4 | Prospective |

### 4.3 Avoiding circularity with BIS

No endpoint uses BIS. States are defined by drug and event timing:

- **Drug-free awake (primary):** in VitalDB cases with propofol and remifentanil pump records, the period from the start of EEG to 60 s before the first pump starts.
- **Awake, BIS-defined (secondary, for comparison with revisions 2–4):** the previous definition, but ending 120 s before the first BIS < 80, to allow for BIS lag (§1.2(d)).
- **Maintenance:** from 10 min after induction to the end of surgery, with propofol effect-site concentration or age-adjusted MAC above a pre-registered floor.
- Drug-defined states are not responsiveness either; they are at least independent of any EEG index. BIS agreement is reported descriptively only.

### 4.4 Pre-registrable endpoints

Proportions are tested with exact (Clopper–Pearson) two-sided 95% intervals at case level, or cluster bootstrap by case at epoch level.

**G0 (software and bench)**
- Adding synthetic EMG above 20 Hz at 2 and 5 µV rms to 100 development segments: D, E and F decisions identical in 100% of epochs; no epoch deeper.
- A signal scaled by 0.5× or 2× without a matching calibration change is flagged INVALID.
- Stages identical for the same signal at 125 and 128 Hz in ≥ 99% of epochs.

**G1 (HMC test set, 83 nights)**
- EOG-defined ocular events accepted as cortical waves: ≤ 2%.
- AASM wake epochs reaching raw D0 or deeper: ≤ 3% pooled, and ≤ 10% of nights with more than 10% of wake epochs so read.
- N3 epochs: the guarded detector keeps ≥ 85% of the `c_high` coverage that the unguarded 75 µV detector finds. (The brief reports that the unguarded rule put only 53% of N3 epochs above 20% coverage, so an absolute sensitivity target would be a guess.)

**G2 (VitalDB fresh: 150 TCI cases and 150 volatile cases)**
- **Primary safety:** drug-free awake periods in which D1 or deeper is ever displayed: **at most 2 of 150 cases** (1.3%; exact upper 95% limit 4.7%).
- Displayed D1 or deeper as a share of valid drug-free awake time: ≤ 1% pooled, bootstrap upper limit ≤ 2.5%.
- **Primary sensitivity:** maintenance time displayed as A–B1: ≤ 10% overall, and ≤ 20% in each of four strata (TIVA, volatile, age < 70, age ≥ 70).
- Case-level prediction probability (Smith et al., *Anesthesiology* 1996;84:38–51, PMID 8572353) for drug-free awake against maintenance: ≥ 0.90.
- INVALID: ≤ 30% of drug-free awake time; ≤ 10% of maintenance time; ≤ 5% of cases with more than half of maintenance INVALID.
- Reported, not tested: the distribution of stages by agent and age; agreement with BIS.

**G3 (Schuller: 10 volunteers, 19 trials per the published reports)**
- No trial with D0 or deeper displayed at any time during awake paralysis.
- Within volunteer, the stage distribution during paralysis is within one coarse level of the pre-paralysis distribution.
- **What this can and cannot show:** it is a falsification test. One sustained D reading in an awake paralysed volunteer fails the design outright. Passing bounds the per-trial failure rate only loosely: 0 of 19 gives an upper 95% limit of 17.6%, and 0 of 10 volunteers gives 30.8%.

**G4 (OAM-DATA)**
- Awake patients under regional anaesthesia without sedation, BIS sensor on, in theatre: at least 150 cases; D1 or deeper ever displayed in at most 2 (same criterion as G2). This is the only practical source of long awake recordings in the real artefact environment, and it also addresses hazard 1b in part.
- Isolated forearm subset: report the stage at each response. With response rates of 5–11%, 300 patients would yield roughly 15–33 responders. The endpoint is descriptive; the expected finding, after Gaskell, is that some responders read D.
- Age-stratified and agent-stratified sensitivity, with neuromuscular block timing.
- Optional electrodes: what occipital leads add to A–C substaging.

**On the brief's suggested criteria.** I would tighten two and replace one.
- "Awake results staged D1–E ≤ 5% pooled" is too lax for the error ranked most dangerous, and pooling epochs ignores clustering within patients. The proposal is ≤ 1% of time and a case-level limit.
- "≤ 10% of cases with > 25% of awake results at D1–E" is replaced by "any displayed D1 or deeper", since with a 60 s persistence rule a single display is already a sustained event.
- "Maintenance staged A ≤ 10%" is kept, and stratified.
- All of these figures are judgements. There is no accepted standard for an acceptable false-deep rate, and the sponsor, a statistician and the MHRA should set the final numbers.

### 4.5 The paralysed-and-awake case (brief question 7)

In ascending order of strength:

1. **Structural argument.** The stage is a function of 0.5–8 Hz waveforms plus an EMG-modelled beta term. In the Flinders paralysis experiments the large effect of paralysis was above 20 Hz, in two subjects (Whitham et al., *Clin Neurophysiol* 2007;118:1877–88, [doi](https://doi.org/10.1016/j.clinph.2007.04.027)) and five (Pope et al., *Brain Topogr* 2009;22:13–7, [doi](https://doi.org/10.1007/s10548-009-0081-x)); contamination was greatest over the peripheral scalp, which includes the forehead [F]. That frequencies below 20 Hz are relatively spared is taken from the brief; I did not confirm it in the abstracts. This is an argument, not a test.
2. **Simulation.** (a) Synthetic EMG added and removed (G0). (b) Surrogate signals generated from the published paralysed spectra (`nmb_eeg`) must read A–B1. Surrogates carry the spectrum but not the waveform, so this shows only that paralysed-awake spectral content does not trigger the rules.
3. **Real recordings.** Schuller's BIS-sensor EEGs from awake paralysed volunteers (Schuller et al., *Br J Anaesth* 2015;115 Suppl 1:i95–103, [doi](https://doi.org/10.1093/bja/aev072); replayed to Entropy, *Br J Anaesth* 2023;131:882–92, [doi](https://doi.org/10.1016/j.bja.2023.08.013); and to Conox, *Br J Anaesth* 2025;135:660–7, [doi](https://doi.org/10.1016/j.bja.2025.05.023)) [F]. These are the decisive test of EMG independence and should be requested now, with the G3 criteria attached to the request. The Flinders group's full-cap recordings are a second possible source.
4. **What none of these covers.** Volunteers in a quiet room are not patients in theatre. Hazard 1b (external artefact under paralysis) and hazard 1a (alpha–delta with connected consciousness) need the regional-anaesthesia controls and the isolated forearm subset.

**What the monitor should display if it cannot tell.** It can never tell, in the sense that matters, so the caveat is permanent and not conditional on detecting paralysis. Operationally: INVALID with a reason when the signal is unusable; "no anaesthetic pattern" when the signal is good and no evidence of depth is found; and no wording anywhere that equates a deep stage with unconsciousness.

### 4.6 Stopping rules

- **G1 fails** after development on the HMC development nights: conclude that amplitude and shape on a frontal pair cannot separate ocular activity from delta well enough. Stop, and take the optional-electrode question back to the project lead as an explicit design decision, as the risk table in `plans/prospective-data-collection-plan.md` already provides.
- **G2:** at most two attempts, each on a new fresh draw, with all changes between attempts pre-registered. A second failure ends the frontal-only stage as a depth output. It may continue as a labelled research display of EEG pattern.
- **G3:** any sustained D0 or deeper in an awake paralysed volunteer is a stop, whatever G2 showed.
- **No threshold is changed after a test set is opened** without consuming a new test set.

---

## 5. What must be learned from data, and what is fixed in advance

**Fixed in advance (not tuned):**
- The architecture: default light, positive evidence for depth, removal-only artefact handling, running-minimum display.
- The prohibition on anything above 20 Hz changing the stage.
- Kugler's percentages (15, 30, 50, 80%) and the 100 µV E criterion. Their use as band edges on 75 µV waves is an OAM reading (§1.4).
- The 75 µV, 0.5–2 Hz definition of high delta (decision §3.6).
- The rule that a baseline may raise thresholds and never lower them.
- The endpoints and stopping rules.

**Calibrated on development data, then frozen before testing:**

| Item | Learn from | Minimum data (planning estimates, (O)) |
|---|---|---|
| Ocular and step thresholds (rows 21–22) | HMC and Sleep-EDF with EOG labels; hand-labelled VitalDB awake segments | ≥ 2,000 labelled ocular events and ≥ 2,000 slow waves, from ≥ 30 subjects each; two raters on 30 awake and 30 deep VitalDB cases, with agreement reported |
| Run and bilateral parameters (rows 23–24) | Same | Same |
| D0 lower bound, `c_any` amplitude (rows 7, 9) | VitalDB development cases | About 100 cases, stratified by agent and age |
| Theta amplitude threshold (row 14) | VitalDB development; Cambridge | As above |
| Beta thresholds (row 17) | VitalDB development (20 cases so far) | Extend to about 100 |
| Persistence (row 27) | VitalDB development: trade false-deep rate against delay at induction | As above |
| Montage scaling of all µV thresholds | Simultaneous BIS-sensor and Cyton-montage recording | 10–20 subjects; bench first |
| F confirmation (row 30) | VitalDB cases with suppression | The six already identified, plus about 20 |
| Occipital rules (§2.6) | HMC, Cambridge, then OAM-DATA subset | Cannot be completed before OAM-DATA |

**Is a learned component needed?** Not at the outset. The one place it may be justified is the ocular-versus-cortical decision. If the fixed rules miss G1, the next step is a logistic regression over the same five or six named features (unipolarity, lobe width, isolation, rise fraction, bilateral correlation, run membership), trained on EOG-labelled events and published with its coefficients. It stays auditable: each decision can be shown as a weighted sum of named quantities. I would not go further than that; a deep model on raw EEG would discard the explainability the project is built on, and the labelled data to train one safely do not exist.

**What cannot be learned from any data now available:**
- The relation of stage to responsiveness under surgical anaesthesia.
- Behaviour under paralysis in theatre.
- Age-appropriate amplitude scaling.
- Whether the 16-substage scale agrees with Kugler's visual classification.

---

## 6. Fact, inference and speculation; where the evidence runs out

**Established fact (sources above)**
- BIS, Entropy and Conox read "anaesthetised" in awake paralysed volunteers (Messner et al., *Anesth Analg* 2003;97:488–91, [doi](https://doi.org/10.1213/01.ANE.0000072741.78244.C0); Schuller 2015, 2023, 2025).
- Scalp activity above 20 Hz is mostly EMG (Whitham 2007). A surface Laplacian over the central scalp is EMG-insensitive (Fitzgibbon et al., *IEEE Trans Biomed Eng* 2013;60:4–9, [doi](https://doi.org/10.1109/TBME.2012.2195662)), which is no help to a two-electrode frontal montage.
- Connected consciousness occurs with a frontal alpha–delta EEG, and frontal indices do not discriminate it (Gaskell 2017).
- Response to command after intubation occurs in roughly 5–11% of patients (Sanders 2017; Lennertz 2023); a meta-analysis of 22 heterogeneous, mostly low-quality studies found 34.8% responding at some point (Linassi et al., *Br J Anaesth* 2018;121:198–209, [doi](https://doi.org/10.1016/j.bja.2018.02.019)).
- EEG amplitude under anaesthesia falls markedly with age (Purdon 2015; Schultz 2004; Warnaby 2017). Schultz also found that no single spectral parameter distinguished all stages.
- Blinks give positive bifrontal potentials maximal at Fp1/Fp2 (Iwasaki 2005).
- Kugler's method uses five channels and central grapho-elements; single-channel Narcotrend read 0.8 and 1.9 substages lighter on average, with wide limits (Doenicke 2007, full text read).

**Reasonable inference**
- No dependable positive marker of wakefulness exists on a frontal pair below 20 Hz; the default-light architecture follows from that.
- Paralysis removes most sources of false delta, so the awake paralysed EEG should read "no anaesthetic pattern".
- Interhemispheric symmetry separates horizontal eye movements and unilateral artefact from delta, but not blinks.
- A fixed 75 µV threshold will under-read depth in older patients and under TIVA relative to volatile agents.
- Thresholds calibrated on the BIS sensor will not transfer unchanged to a different derivation.

**Speculation, to be tested**
- That the shape, bilateral, run and persistence rules together can bring awake false-deep readings to about 1%. Nothing in the literature I know of shows this for one or two frontal channels without EOG.
- That part of the revision 3 and 4 failure rate was BIS-lag mislabelling.
- That VitalDB holds enough regional or sedation cases with BIS EEG to serve as awake controls.
- That an awake baseline is useless for predicting attainable slow-wave amplitude.
- Every (O) number in §2.7.

**Where the evidence runs out**
1. **No dataset available to OAM links frontal EEG pattern to responsiveness during surgical anaesthesia under neuromuscular block.** Until the isolated forearm subset of OAM-DATA exists, the stage can be validated as a pattern classifier and no further.
2. **I know of no published frontal-only ocular discriminator validated against deep anaesthetic delta.** G1 is new work. I did not run a structured search for one in this session; that is worth an hour in IEEE Xplore before coding.
3. **The spectral-slope evidence is five subjects per agent**, on high-density EEG, over a band that includes EMG.
4. **Kugler's criteria now reach this document second-hand.** The (K) rows were checked against Doenicke's Table 1 on 14 Dec 2026 (see "Corrections" above). The 1981 book has still not been seen, so everything attributed to the 1981 table rests on the brief. Table 1 is itself terse and has at least one misprint ("1–8/s duration"); a reader of the German original should confirm the D-stage wording and what "temporal transition to δ-waves" in C2 means.
5. **Agent dependence cannot be adjudicated with BIS as the comparator.** Whether TIVA patients at "BIS 45" are lighter, as the stage will say, or the same, as BIS says, is not answerable from VitalDB.

### Suggested first three steps

1. **G1 on HMC:** implement `detect_waves`, `shape_label` and the run rule; score against EOG-defined events and AASM stages. It needs no new data and settles the main uncertainty.
2. **Re-label awake in VitalDB by pump timing** on the development cases and recompute the revision 4 result. If the 35% falls sharply, diagnosis §1.2(d) is confirmed and the earlier failure was partly a labelling artefact.
3. **Send the request to Peter Schuller** with the G3 criteria attached, and ask the Flinders group about their recordings. Check VitalDB for regional and sedation cases with BIS EEG, and confirm the sensor derivation.

---

## References

*Verified in PubMed on 14 Dec 2026. "Abstract read" means the claim attributed to the paper was checked against its abstract in this run. "From memory" means existence was confirmed but content was not re-read.*

**Abstract read**
- Carrier J, et al. Sleep slow wave changes during the middle years of life. *Eur J Neurosci* 2011;33:758–66. [doi:10.1111/j.1460-9568.2010.07543.x](https://doi.org/10.1111/j.1460-9568.2010.07543.x)
- Chander D, et al. Electroencephalographic variation during end maintenance and emergence from surgical anesthesia. *PLoS One* 2014;9:e106291. [doi:10.1371/journal.pone.0106291](https://doi.org/10.1371/journal.pone.0106291)
- Colombo MA, et al. The spectral exponent of the resting EEG indexes the presence of consciousness during unresponsiveness induced by propofol, xenon, and ketamine. *NeuroImage* 2019;189:631–44. [doi:10.1016/j.neuroimage.2019.01.024](https://doi.org/10.1016/j.neuroimage.2019.01.024)
- Fitzgibbon SP, et al. Surface Laplacian of central scalp electrical signals is insensitive to muscle contamination. *IEEE Trans Biomed Eng* 2013;60:4–9. [doi:10.1109/TBME.2012.2195662](https://doi.org/10.1109/TBME.2012.2195662)
- Gaskell AL, et al. Frontal alpha-delta EEG does not preclude volitional response during anaesthesia: prospective cohort study of the isolated forearm technique. *Br J Anaesth* 2017;119:664–73. [doi:10.1093/bja/aex170](https://doi.org/10.1093/bja/aex170)
- Gugino LD, et al. Quantitative EEG changes associated with loss and return of consciousness in healthy adult volunteers anaesthetized with propofol or sevoflurane. *Br J Anaesth* 2001;87:421–8. [doi:10.1093/bja/87.3.421](https://doi.org/10.1093/bja/87.3.421)
- Iwasaki M, et al. Effects of eyelid closure, blinks, and eye movements on the electroencephalogram. *Clin Neurophysiol* 2005;116:878–85. [doi:10.1016/j.clinph.2004.11.001](https://doi.org/10.1016/j.clinph.2004.11.001)
- Lendner JD, et al. An electrophysiological marker of arousal level in humans. *eLife* 2020;9:e55092. [doi:10.7554/eLife.55092](https://doi.org/10.7554/eLife.55092) (the 30–45 Hz fitting range is from memory of the full text)
- Lennertz R, et al. Connected consciousness after tracheal intubation in young adults: an international multicentre cohort study. *Br J Anaesth* 2023;130:e217–24. [doi:10.1016/j.bja.2022.04.010](https://doi.org/10.1016/j.bja.2022.04.010)
- Linassi F, et al. Isolated forearm technique: a meta-analysis of connected consciousness during different general anaesthesia regimens. *Br J Anaesth* 2018;121:198–209. [doi:10.1016/j.bja.2018.02.019](https://doi.org/10.1016/j.bja.2018.02.019)
- Messner M, et al. The bispectral index declines during neuromuscular block in fully awake persons. *Anesth Analg* 2003;97:488–91. [doi:10.1213/01.ANE.0000072741.78244.C0](https://doi.org/10.1213/01.ANE.0000072741.78244.C0)
- Pope KJ, et al. Relation of gamma oscillations in scalp recordings to muscular activity. *Brain Topogr* 2009;22:13–7. [doi:10.1007/s10548-009-0081-x](https://doi.org/10.1007/s10548-009-0081-x)
- Purdon PL, et al. The ageing brain: age-dependent changes in the electroencephalogram during propofol and sevoflurane general anaesthesia. *Br J Anaesth* 2015;115 Suppl 1:i46–57. [doi:10.1093/bja/aev213](https://doi.org/10.1093/bja/aev213)
- Akeju O, et al. Effects of sevoflurane and propofol on frontal electroencephalogram power and coherence. *Anesthesiology* 2014;121:990–8. [doi:10.1097/ALN.0000000000000436](https://doi.org/10.1097/ALN.0000000000000436)
- Sanders RD, et al. Incidence of connected consciousness after tracheal intubation: a prospective, international, multicenter cohort study of the isolated forearm technique. *Anesthesiology* 2017;126:214–22. [doi:10.1097/ALN.0000000000001479](https://doi.org/10.1097/ALN.0000000000001479)
- Schuller PJ, et al. Response of bispectral index to neuromuscular block in awake volunteers. *Br J Anaesth* 2015;115 Suppl 1:i95–103. [doi:10.1093/bja/aev072](https://doi.org/10.1093/bja/aev072)
- Schuller PJ, Pretorius JPG, Newbery KB. Response of the GE Entropy monitor to neuromuscular block in awake volunteers. *Br J Anaesth* 2023;131:882–92. [doi:10.1016/j.bja.2023.08.013](https://doi.org/10.1016/j.bja.2023.08.013)
- Schuller PJ, Pretorius JPG, Newbery KB. Response of the Conox quantitative electroencephalographic monitor to neuromuscular block in awake volunteers. *Br J Anaesth* 2025;135:660–7. [doi:10.1016/j.bja.2025.05.023](https://doi.org/10.1016/j.bja.2025.05.023)
- Schultz A, et al. Age-related effects in the EEG during propofol anaesthesia. *Acta Anaesthesiol Scand* 2004;48:27–34. [doi:10.1111/j.1399-6576.2004.00258.x](https://doi.org/10.1111/j.1399-6576.2004.00258.x)
- Warnaby CE, et al. Investigation of slow-wave activity saturation during surgical anesthesia reveals a signature of neural inertia in humans. *Anesthesiology* 2017;127:645–57. [doi:10.1097/ALN.0000000000001759](https://doi.org/10.1097/ALN.0000000000001759)
- Whitham EM, et al. Scalp electrical recording during paralysis: quantitative evidence that EEG frequencies above 20 Hz are contaminated by EMG. *Clin Neurophysiol* 2007;118:1877–88. [doi:10.1016/j.clinph.2007.04.027](https://doi.org/10.1016/j.clinph.2007.04.027)

**Full text read (PDF supplied by the project lead, 14 Dec 2026)**
- Doenicke AW, Kugler J, Kochs E, Rau J, Mückter H, Hoernecke R, Conzen P, Bromber H, Schneider G. The Narcotrend monitor and the electroencephalogram in propofol-induced sedation. *Anesth Analg* 2007;105:982–92. doi:10.1213/01.ane.0000281145.46541.de

**Existence confirmed (journal, year, volume, first page); content and end pages from memory**
- Akeju O, et al. *Anesthesiology* 2014;121:978–89 (propofol and dexmedetomidine EEG dynamics). PMID 25187999
- Akeju O, et al. *Clin Neurophysiol* 2016;127:2414–22 (ketamine EEG signatures). PMID 27178861
- Chennu S, et al. *PLoS Comput Biol* 2016;12:e1004669. PMID 26764466
- Donoghue T, et al. *Nat Neurosci* 2020;23:1655–65. PMID 33230329
- Foster BL, Liley DTJ. *Anesth Analg* 2011;113:758–65. PMID 21788312
- Massimini M, et al. *J Neurosci* 2004;24:6862–70. PMID 15295020
- Ní Mhuircheartaigh R, et al. *Sci Transl Med* 2013;5:208ra148. PMID 24154602
- Purdon PL, et al. *Proc Natl Acad Sci USA* 2013;110:E1142–51. PMID 23487781
- Smith WD, Dutton RC, Smith NT. *Anesthesiology* 1996;84:38–51. PMID 8572353
- Tinker JH, Sharbrough FW, Michenfelder JD. *Anesthesiology* 1977;46:252–9. PMID 402870
- Vijayan S, et al. *J Neurosci* 2013;33:11070–5. PMID 23825412

**Not checked in this run**
- Kugler J. *Elektroenzephalographie in Klinik und Praxis*, 3rd ed. Stuttgart: Thieme, 1981 (as cited in the brief).
- The AASM Manual for the Scoring of Sleep and Associated Events, and Rechtschaffen & Kales 1968: the 75 µV, 0.5–2 Hz, frontal–mastoid slow-wave criterion and the 20% and 50% epoch fractions.
- Connor CW. *Anesth Analg* 2022 (openibis) and 2025;140:220–3 (OpenBSR); Lee HC et al. *Sci Data* 2022;9:279; Alvarez-Estevez & Rijsman, *PLoS One* 2021; Wehrman et al., *Br J Anaesth* 2025: as cited in the brief and in `plans/prior-work.md`.
