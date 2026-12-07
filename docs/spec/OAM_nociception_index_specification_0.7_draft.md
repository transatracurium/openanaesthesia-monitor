# OAM open nociception index: draft algorithm specification

**Version 0.7, draft for review. Research use only. Not a medical device.**
Licence: CC BY-SA 4.0. Author: drafted with Claude for Alice Humphreys, 1–7 December 2026.

*Naming: this is the module called OpenNOL elsewhere in this repository. NOL is a registered trademark of Medasense, so this document uses the neutral working name "open nociception index", abbreviated **OAM-NI** (working abbreviation only). A final name is still to be chosen.*

*Relation to PHIL-016: the philosophy draft (§2, v0.2) records a decision of 19 November 2026 that the module may be trained against commercial NOL output as a surrogate. This specification proposes a different primary training target: a published pharmacological label (section 2.5). Commercial NOL is kept as an agreement reference. That is a proposal, not a decision. It needs the author's and, once it exists, the Algorithm Governance Board's agreement before PHIL-016 is changed.*

*Sources read in full: Ben-Israel 2013, Huiku 2007, Bouillon 2004, Rantanen 2006, Storm 2000, Storm 2005, Martini 2015. Abstracts only: Shahiri 2022, Logier 2010, Storm 2008. Equations and tables were checked against the page images. Parameters marked TBC still need full texts.*

Each item below is labelled with where it comes from:
- **[Pub]**: published in a paper.
- **[Prop]**: our own proposal, not taken from any source.

## 0. Key findings so far
1. **Huiku 2007** (GE) describes:
   - group-plus-individual normalisation with a 70% individual cap;
   - a "stimulus minus scaled opioid" reference label;
   - a least-squares weighted combination of normalised PPG features.
2. **Rantanen 2006** (GE/Tampere) describes:
   - a multiparameter nociception index (HRV, PPG amplitude and variability, PTT, EEG/EMG);
   - running-baseline normalisation;
   - sigmoid modules;
   - a stimulus + opioid + clinical-signs reference score.
3. **Storm 2000 and 2005** define skin conductance fluctuation counting and apply it to intraoperative stress. **Storm 2000 is the true source of the fluctuation rules NoL uses**: minimum amplitude 0.02 µS, maximum slope 2 µS/s, minimum width 1 s in adults.
4. So the index can be built mainly from **published, transparent methods** plus Ben-Israel's feature definitions.
5. **Bouillon 2004** gives a pharmacologically grounded training label (section 2.5).
6. **Huiku 2007 misquotes Bouillon's opioid C50 (71.01 vs 1.01 ng/ml).** Use Bouillon's own tables.
7. **Hand-ranked stimulus intensities are the weakest part of every reference label.** Pre-register them and test sensitivity.
8. **Skin conductance can separate nociception from arousal (Storm 2005).** This is the basis for a separate arousal flag (section 2.6).
9. **Martini 2015 is the benchmark design for OAM-DATA.**
   - BIS fixed at 45 ± 5.
   - Six randomised remifentanil targets, 0–5 ng/ml.
   - Pre-specified before/after windows.
   - The paper states its raw data are available from the corresponding author (A. Dahan, Leiden).
10. **The PMD-10X sampled its finger probe at only 50 Hz in Martini 2015**, and Storm's skin conductance system also sampled at 50 Hz. So 50 Hz is enough for skin conductance, and NoL works with 50 Hz PPG.

## 1. What the sources say

### 1.1 NoL development: Ben-Israel N, Kliger M, Zuckerman G, Katz Y, Edry R. J Clin Monit Comput 2013;27:659–68. doi:10.1007/s10877-013-9487-9

**Study** [Pub]
- 25 ASA I–II adults; mostly laparoscopic general surgery; Rambam, Haifa.
- Anaesthesia per local practice (volatile + remifentanil or fentanyl).
- **No BIS or entropy.**
- Funded by Medasense; three authors are employees.

**Signals** [Pub]
- PPG and skin conductance from a finger probe (PMD-100), 500 Hz, 16-bit, offline. No ECG.

**Features** [Pub]
| Feature | Definition |
|---|---|
| Beat detection | Automatic PPG peak and trough detection; peak-to-peak interval (PPI) series. |
| **HR** | 60 / mean(PPI) over the preceding **10 s**. |
| **HRV-HF** | **Lomb–Scargle** PSD of PPI over the preceding **60 s** (2⁻¹⁰ Hz resolution); area in **0.15–0.4 Hz**. |
| **PA** | Mean (peak − trough) per beat over **10 s**. |
| **SCL** | Mean skin conductance over **10 s**. |
| **NSCF** | Peaks per minute, amplitude ≥ 0.02 µS, slope < 2 µS/s. Cited to Storm 2005; actually from **Storm 2000** (see 1.6). |
| Derivatives | Time derivatives of all five; method not stated. |

**Normalisation** [Pub]

x_norm(t) = α₁ · [x(t) − mean(x over 0 … max(0, t − 10 min))] / std(same) + α₂ · [x(t) − mean(x_population)] / std(x_population)

- Population only for the first 10 min.
- α₁ then ramps to **0.7** over a feature-specific 5–30 min.

**Reference label: CISA** [Pub]

**CISA = Stim_intensity − (1/8) · Ce_opioid + 1.5**

| Stimulus | Stim_intensity |
|---|---|
| None | 0 |
| Minor (stitching, catheter) | 1–2 |
| Moderate (extubation, insufflation, small incisions) | 3–4 |
| Severe (intubation, skin incision, first trocar) | 5–6 |
| Extreme (multiple trauma, sternotomy, head pins) | 7–10 |

- Ce in remifentanil equivalents (Minto; fentanyl via Shafer, × 2).
- Defined only at annotated discrete events.

**Models and scaling** [Pub]
- NoL-linear: ordinary least squares, then **15 · ĈISA − 7.5**.
- NoL-nonlinear: random forest, then **100 / (1 + e^(−1.5 (ĈISA − 3)))**.
- No coefficients published.

**Results** [Pub]

| Event | ΔNoL-linear | ΔNoL-nonlinear |
|---|---|---|
| Intubation | 22.5 | 24 |
| Incision/trocar | 16.3 | 20 |
| Moderate | 14.1 | 16 |
| Minor | 10 (not significant) | 9.5 |
| Non-noxious | −2 / −0.8 | −2.0 / −0.2 |

- AUC 0.96–0.97.
- Thresholds: 12 (linear) and 15 (random forest), each about 90% sensitivity and specificity.
- Single-feature AUCs 0.56–0.74.
- Correlation with CISA: R 0.88 (random forest) vs 0.77 (linear).

**Design implications** [Prop]
1. Linear models detect noxious events as well as random forests but rank intensity less well. See Option A2.
2. Normalisation matters as much as the model.

### 1.2 NoL clinical validation: Martini CH, Boon M, Broens SJL, Hekkelman EF, Oudhoff LA, Buddeke AW, Dahan A. Anesthesiology 2015;123:524–34. doi:10.1097/ALN.0000000000000757

**Study** [Pub]
- Leiden; NCT01912118. 72 ASA I–III adults aged 18–80, mixed surgery.
- Excluded: BMI > 35, difficult airway, rapid-sequence induction, **beta-blockers**, pregnancy.
- **TIVA:**
  - propofol TCI (**Marsh**) to **BIS 45 ± 5 for 10–15 min** before intubation and incision;
  - remifentanil TCI (Remifusor, **Minto**) **randomised to 0, 1, 2, 3, 4 or 5 ng/ml** (12 per group).
  - Rocuronium optional (given in about half).
- A BIS 30/70 sub-protocol was stopped after 4 patients for safety.
- Investigator-initiated. Medasense provided hardware and software; one author received consultancy fees.
- The paper states the full protocol and raw data are available from the corresponding author.

**Signals** [Pub]
- PMD-10X finger probe (PPG, galvanic skin response, skin temperature, accelerometer), **sampled at 50 Hz**; NoL computed by the device.
- Nexfin beat-to-beat blood pressure; BIS VISTA.

**Analysis windows** [Pub]
- **Non-noxious:** a 1 min interval within 5 min free of stimulation; "before" = first 30 s, "after" = last 30 s.
- **Incision and intubation** (intubation includes laryngoscopy): "before" = 30–60 s before; "after" = 10–180 s after.
- Data discarded if vasoactive or vagolytic drugs were given in the window.

**Results** [Pub]

| | Non-noxious | Incision | Intubation |
|---|---|---|---|
| ΔNoL (95% CI) | −1.1 (−3.6 to 2.0) | **8.0** (0.4 to 16.0) | **18.0** (7.8 to 29.0) |
| ΔHR (/min) | −0.13 | 1.3 (not significant) | 7.0 |
| ΔMAP (mmHg) | −0.45 | 7.9 | 13.0 |
| ΔBIS | −0.1 | 0.9 (not significant) | 1.7 (not significant) |

| Discrimination, noxious vs non-noxious (n = 71) | AUC (95% CI) | Sensitivity at 75% specificity |
|---|---|---|
| **ΔNoL** | **0.95 (0.91–0.99)** | **94%** |
| ΔHR | 0.84 | 84% |
| ΔMAP | 0.78 | 75% |
| NoL after stimulus (absolute) | 0.82 | 73% |
| MAP / HR (absolute) | 0.73 / 0.66 | 63% / 63% |

- Absolute NoL cut-off 16: specificity 80%, sensitivity 73%.
- **Remifentanil:**
  - NoL in quiet periods was unrelated to remifentanil (rS about 0);
  - NoL around intubation fell with remifentanil (rS −0.51 after intubation);
  - HR and MAP fell with remifentanil in all conditions.
- **Data loss:** 20–25% of patients missed at least one event (technical, haemodynamic intervention or missing annotation).

**Design implications** [Prop]
1. **Copy Martini's windows exactly** in OAM-DATA so the open index and NoL can be compared directly.
2. **Report absolute and Δ performance separately** (AUC 0.95 vs 0.82 here).
3. **The remifentanil-independence test in quiet periods** is a key test for the index.
4. **Annotation discipline:** event buttons and a second observer for intubation and incision.
5. **Request Martini's raw data** for early calibration and agreement testing. Clarify any restrictions from the device maker on use for an open index.

### 1.3 SSI/SPI: Huiku M, et al. Br J Anaesth 2007;98:447–55. doi:10.1093/bja/aem004
- [Pub] 54 + 12 women; propofol TCI to state entropy 50; **remifentanil TCI cycled 1/3/5 ng/ml**; GE authors.
- [Pub] **Normalisation:** histogram transform to 0–100 (50 = patient's average). Group and individual normal distributions; individual weight **70% after 5 min**; fixed SD. [Prop] Our reading: CDF(x) = 0.3·Φ((x − μ_group)/σ_group) + 0.7·Φ((x − μ_individual(t))/σ_fixed).
- [Pub] **Label:** TSS = PreIntensity − Ce_remi / (3 ng/ml).

| Event or period | PreIntensity |
|---|---|
| Before incision | 0.25* |
| Laparoscopic incision / tetanic 30 s | 0.8* |
| Laryngoscopy | 0.83 |
| Laparoscopy surgery | 1.0* |
| Breast surgery | 1.21 |
| Laparotomy incision / trocar | 1.25 / 1.25* |
| Laparotomy surgery | 1.38 |
| Intense abdominal exploration | 1.5* |
| Laryngoscopy + intubation | 1.57 |

(* = subjective estimate.)

- [Pub] **SSI = 100 − (0.7 · PPGA_norm + 0.3 · HBI_norm)**.
  - Fitted within patients, equally weighted.
  - The HBI weight varied: 0.44 (SD 0.22).
  - Spearman with TSS 0.48.
  - ΔSSI 11–17 at incision.
  - SSI 15–19 lower at remifentanil 5 vs 1 ng/ml during surgery.

### 1.4 Validation review: Shahiri 2022 (J Clin Monit Comput 36:623–35; doi:10.1007/s10877-021-00772-3)
- [Pub] 15 ANI and NOL validation studies; AUCs 0.83–0.99; no gold standard; recommends test–retest reliability.
- **TBC (full text):** per-study AUCs, stimuli and cut-offs.

### 1.5 Skin conductance in anaesthesia: Storm H, Shafiei M, Myre K, Ræder J. Acta Anaesthesiol Scand 2005;49:798–803. doi:10.1111/j.1399-6576.2005.00665.x
- [Pub] 13 laparoscopic cholecystectomy patients.
  - TIVA: remifentanil adjusted to systolic BP 85–130; propofol to BIS 40–50.
  - **No neuromuscular blocker.**
- [Pub] Palmar electrodes; 20 s window; Storm 2000 method with 0.02 µS minimum amplitude.
- [Pub] Stress defined as ≥ 1 fluctuation per 20 s (**3/min**).
- [Pub] Against a 0–5 Clinical Stress Score (SBP > 130, cough, tears, forehead EMG > 50, movement): **sensitivity 86%, specificity 86%**; 100% specificity before intubation.
- [Pub] **Arousal vs nociception:**

| | BIS > 50 | BIS < 50 |
|---|---|---|
| Change in SC level | +47% | 0% (maximum +2.7%) |
| Fluctuation amplitude | 0.37 µS | 0.08 µS (range 0.02–0.12) |

- [Pub] One patient excluded after atropine.

### 1.6 Skin conductance method: Storm H, Fremming A, Ødegaard S, Martinsen ØG, Mørkrid L. Clin Neurophysiol 2000;111:1889–98. doi:10.1016/S1388-2457(00)00421-1

**Hardware** [Pub]
- **AC conductance at 88 Hz, 50 mV**, three-electrode unipolar system (hypothenar measuring, thenar counter, dorsal reference).
- Optical isolation to IEC 60601.
- **Sampled at 50 Hz, 12-bit.**
- AC gives higher absolute levels than DC methods, so **absolute SCL isn't comparable across methods**; counts and amplitudes are.

**Fluctuation detection** [Pub]
- Peaks and valleys where the derivative is zero, using a **quadratic fit over successive groups of points** (group size = "width").
- **Amplitude** = valley before the peak to the peak.
- **Slope** = amplitude ÷ rise time.
- Accept a wave if amplitude ≥ minimum, slope ≤ maximum (rejects artefacts such as electrodes slipping), and width ≥ minimum.

**Optimised against manual counting** [Pub]
- Forehead (no sweat activity) noise SD 0.0017–0.0036 µS. **0.02 µS is about 10× the noise SD.**
- **Adults:**
  - **minimum amplitude 0.02 µS** (r² 0.996 against manual counting);
  - **maximum slope 2 µS/s**;
  - **minimum width 1 s**, which removes brief 1.1–5.6 Hz "sine-like" waves.
- **Infants:** same amplitude and slope; width unlimited.
- Awake adult resting values: level 8.1 µS; **0.08 waves/s (about 5/min)**; amplitude 0.19 µS.

**Design implications** [Prop]
1. This is the reference fluctuation detector. Unit-test our implementation against Storm's settings with synthetic waves.
2. Set the minimum amplitude from our own sensor: max(0.02 µS, 10 × measured noise SD). Pre-register it.
3. Use SCL only in normalised form.
4. Skin conductance sampling ≥ 50 Hz, ≥ 12-bit.
5. Expect near-zero fluctuation counts with bursts under anaesthesia; use a count-appropriate normalisation.

### 1.7 ANI: Logier 2010; skin conductance reviews: Storm 2002, 2008
- [Pub] ANI is based on ECG HRV (respiratory sinus arrhythmia).
- [Pub] Storm 2008 review (abstract): skin conductance isn't affected by haemodynamic variability or neuromuscular block.
- **TBC (full text):** ANI method.

### 1.8 Bouillon TW, Bruhn J, Radulescu L, Andresen C, Shafer TJ, Cohane C, Shafer SL. Anesthesiology 2004;100:1353–72. doi:10.1097/00000542-200406000-00006
- [Pub] 20 healthy volunteers; crisscross propofol/remifentanil TCI (Schnider, Minto); stimuli up to laryngoscopy; NONMEM.
- [Pub] **Hierarchical model:**
  - PostIntensity = PreIntensity × [1 − Ce^γ / (Ce^γ + (C50 · PreIntensity)^γ)]
  - P(no response) = Ce_prop^φ / (Ce_prop^φ + (C50_prop · PostIntensity)^φ)

| Parameter (Table 4) | TCI concentrations | Bayesian concentrations |
|---|---|---|
| C50 remifentanil (ng/ml) | **1.07** | **1.01** |
| γ remifentanil | **0.97** | **0.72** |
| C50 propofol (µg/ml) | 8.04 | 6.68 |
| φ propofol | 5.1 | 6.9 |
| PreIntensity, shaking and shouting | 0.60 | 0.48 |
| PreIntensity, laryngoscopy | **1.05** | **0.83** |

- [Pub] **BIS:** additive interaction. TCI parameters: baseline 97.4; C50 remifentanil 19.3 ng/ml; C50 propofol 4.47 µg/ml; γ 1.43. Remifentanil barely moves BIS at clinical concentrations.
- [Prop] Worked example (TCI set): transmitted intensity of laryngoscopy is about 1.05, 0.55, 0.38 and 0.24 at 0, 1, 2 and 4 ng/ml.
- [Prop] Propofol Ce for any label must use a stated model. Bouillon used Schnider; Martini used Marsh.

### 1.9 Rantanen M, et al. Br J Anaesth 2006;96:367–76. doi:10.1093/bja/ael005
- [Pub] 55 women; propofol to state entropy 50; remifentanil randomised 1/3/5 ng/ml; skin incision only. GE-funded.
- [Pub] **CSSA (0–12):** clinical signs 0/2/4 + stimulus 0–4 + analgesic 0 to −4 (Ce bands) + 4.
- [Pub] Features as post/pre relative to the last 300 s mean: RRI; Poincaré HRV; PPG amplitude, notch and variability; PTT; RE and RE − SE.
- [Pub] Three modules; RN = 10 × CSSA_est. No constants published.
- [Pub] Results:
  - pk 0.78;
  - RN 43/36/32 at 1/3/5 ng/ml;
  - AUC 0.82 for movement and 0.85 for remifentanil 1 vs > 1 ng/ml;
  - PPG amplitude fell about 27%; HRV variability measures rose;
  - all 5 movers had small incisions at 1 ng/ml.

## 2. Proposed design (v0.7)

### 2.1 Inputs [Prop]
| Signal | Minimum rate | Use |
|---|---|---|
| Finger PPG | ≥ 100 Hz preferred (NoL runs at 50 Hz; VitalDB has 500 Hz) | Beat detection, amplitude, notch, inter-beat intervals |
| Skin conductance (finger or palm; same site and preparation throughout) | ≥ 50 Hz, ≥ 12-bit, resolution ≪ 0.002 µS | SCL (normalised only), fluctuation count, fluctuation amplitude |
| Finger temperature | 1 Hz | Context, signal quality |
| 3-axis accelerometer | ≥ 25 Hz | Artefact flag only |
| ECG (optional) | ≥ 250 Hz | Better beat intervals; PTT; a check on PPG-derived HRV |
| Frontal EEG/EMG (OpenIBIS sensor) | as for OpenIBIS | Optional EMG-power feature; OpenIBIS for the arousal flag |

### 2.2 Features
Core features:
1. **HR** = 60 / mean(PPI), 10 s. [Pub Ben-Israel]
2. **HRV-HF** = Lomb–Scargle PSD of PPI over 60 s; area in 0.15–0.4 Hz. [Pub Ben-Israel] [Prop] Detrended and raw versions both tested, because Rantanen found short-window variability rises after incision.
3. **PA** = mean peak − trough per beat, 10 s. [Pub Ben-Israel, Huiku]
4. **SCL** = mean skin conductance, 10 s; normalised before use. [Pub Ben-Israel, Storm 2000]
5. **NSCF** = accepted fluctuations per minute, using the **Storm 2000 detector** (amplitude ≥ A_min, slope ≤ 2 µS/s, width ≥ 1 s). [Pub] [Prop] 60 s window updated every 10 s; 20 s as a sensitivity analysis.
6. **Derivatives** [Prop]: (current − 30 s earlier) / 30 s.

Candidate extras:
7. **Fluctuation amplitude**. [Pub Storm 2000, 2005]
8. **PTT**: ECG R-wave to maximum PPG upslope, when ECG is available. [Pub Rantanen]
9. **PPG amplitude variability** (Poincaré SD2, 60 s). [Pub Rantanen]
10. **Frontal EMG power** (OpenIBIS sensor; needs TOF context). [Prop]

- Update every 10 s [Prop].
- Open, documented, unit-tested beat and fluctuation detection with reported rejection rates [Prop].

### 2.3 Normalisation [Pub schemes; Prop choice]
| | Rantanen 2006 running ratio | Huiku 2007 CDF | Ben-Israel 2013 hybrid z-score |
|---|---|---|---|
| Output | Ratio or difference to own 300 s mean | 0–100; 50 = patient's average | Unbounded z-score |
| Population data | None | Group mean and SD | Population mean and SD |
| Individual weight | 100% (last 300 s) | 70% after 5 min | Ramps to 0.7 after 10 min |

- [Prop] **Default: Huiku CDF normalisation**, with a lag on the individual history (test 0, 5, 10 min) and per-feature ramp times.
- [Prop] **For NSCF**, a rank-based or Poisson-type transform.
- [Prop] Comparators: Rantanen running ratio; Ben-Israel hybrid; simple post-induction baseline.
- [Prop] Publish group statistics.

### 2.4 Combination [Prop]
- **A0 (benchmark: SSI reimplementation):** 100 − (0.7·PA_norm + 0.3·HBI_norm). Buildable on VitalDB now.
- **A1:** linear model on the core features; within-patient fit with equal patient weights; coefficients published.
- **A2 (default candidate):** monotonic generalised additive model with plotted shape functions and a few pre-specified interactions. Aim: close the ranking gap between linear models and random forests (R 0.77 vs 0.88 in Ben-Israel) while staying transparent.
- **A3 (display variant):** separate "stimulus" and "analgesic effect" sub-indices (after Rantanen).
- **B (research comparison only):** random forest or gradient boosting, to measure what the transparent models give up.
- **Output:** 0–100; smoothing (e.g. 20 s Hanning); signal-quality flag; suppress output during artefact.

### 2.5 Training labels [Pub; Prop]
1. Benchmarks only: **CISA**, **TSS**, **CSSA**, **Clinical Stress Score**, and Martini's **event classes**.
2. [Prop] **Primary label: Bouillon PostIntensity**
   - TCI set: C50 1.07 ng/ml, γ 0.97; laryngoscopy = 1.05.
   - Ce in remifentanil equivalents (Minto).
   - PreIntensity(t): Huiku's table rescaled × 1.265 and extended, with values for ongoing surgery and a decay after events.
   - Sensitivity analyses: (a) as specified; (b) all incisions equal; (c) Ben-Israel ordinal scale rescaled.
   - Map to 0–100 and clip.
3. [Prop] **Secondary label: P(response)**, from propofol Ce (TIVA only; fixed, stated PK model). Reported, not used for fitting.
4. **Event labels**, with Martini's exact windows.
5. **Clinical signs** and **systolic BP > 130** events.
6. **Reference NOL** (PMD-200 in OAM-DATA; Martini raw data if obtained), for agreement only. See the note on PHIL-016 at the top.

### 2.6 Arousal flag [Pub basis Storm 2005; Prop design]
- **Flag "possible arousal / inadequate hypnosis"** when NSCF is raised **and** (SCL rising > X% over 60 s **or** mean fluctuation amplitude > Y µS) **and/or** OpenIBIS rising above 50.
- Raised NSCF with a flat SCL and small amplitudes contributes to the index as nociception.
- Starting values: **X about 10–20%**, **Y about 0.15 µS** (Storm 2005). Pre-register; validate against BIS and emergence.
- Shown separately from the index.

## 3. Development path [Prop]
| Stage | Data | Work |
|---|---|---|
| 1a | VitalDB (PPG 500 Hz, ECG, BIS raw EEG, TCI pump records, case events) | A0 SSI reimplementation; PostIntensity labels where possible; PPG features + PTT; A1/A2 cardiovascular sub-indices; compare normalisations; OpenIBIS vs Bouillon BIS surface; NSRI comparator (Luginbühl 2010); HRV-HF detrended vs raw. |
| 1b | PhysioNet EDA datasets; synthetic test signals | Implement and unit-test the Storm 2000 detector. Check behaviour under propofol and at loss and return of consciousness (first arousal-flag test). |
| 1c | Martini 2015 raw data (Leiden), if released | First fit or calibration including skin conductance; agreement with device NOL at 50 Hz; reproduce Martini's Table 3; remifentanil-independence test in quiet periods. |
| 3 | OAM-DATA (PMD-200 + marked EDA sensor + VitalRecorder; BIS-controlled propofol TCI; remifentanil TCI recorded; TOF; clinical-signs and BP log; noise-floor segment; event buttons + second observer) | Full model; fit A1/A2/A3/B to PostIntensity; arousal flag; agreement with reference NOL; reproduce the published tables. Consider a remifentanil-target randomisation sub-study (Martini design) if the routing plan allows. |

## 4. Validation targets [Prop; benchmarks Pub]
| Test | Benchmark from literature | Target |
|---|---|---|
| ΔIndex AUC, noxious vs non-noxious (Martini windows) | ΔNoL 0.95 (0.91–0.99); ΔHR 0.84; ΔMAP 0.78 | ≥ 0.90; non-inferior to ΔNoL on the same patients; > ΔHR and ΔMAP |
| Absolute index AUC | NoL 0.82; MAP 0.73; HR 0.66 | ≥ 0.80 |
| Sensitivity at 75% specificity | ΔNoL 94% | ≥ 90% |
| Absolute cut-off | NoL 16 (Martini); 12–15 (Ben-Israel) | Report our own |
| Grading non-noxious < incision < intubation | Only NoL graded all three (Martini) | Significant grading |
| Event Δ | NoL −1.1 / +8.0 / +18.0 (Martini) | Same ordering; non-noxious change within ±3 |
| Remifentanil independence without stimulation | NoL rS about 0; HR and MAP fall (Martini) | \|rS\| < 0.15 in quiet periods |
| Opioid dose–response with stimulation | NoL rS −0.51 after intubation; SSI 15–19 lower at 5 vs 1 ng/ml; RN 43/36/32 | rS ≤ −0.4; steepest fall from 0 to 2 ng/ml |
| pk vs ordinal reference | RN pk 0.78 | > RN |
| Clinical stress score | NFSC alone 86% / 86% (Storm 2005) | ≥ NFSC alone |
| Correlation with CISA / TSS / PostIntensity | R 0.77–0.88 (CISA); SSI Spearman 0.48 (TSS) | A2 ≥ 0.85 (CISA); > A0 (TSS) |
| Arousal vs nociception | SCL +47% vs 0%; amplitude 0.37 vs 0.08 µS | Arousal-flag AUC ≥ 0.85 |
| Independence from hypnosis index | Remifentanil hardly moves BIS (Bouillon); ΔBIS not significant at events (Martini) | Index responds, OpenIBIS doesn't |
| Better than drug-only model | NSRI (Luginbühl 2010) | Index better |
| Agreement with reference NOL | n/a | Bland–Altman, concordance correlation, event-Δ agreement |
| Fluctuation detector vs manual count | Storm 2000: r² 0.996 | r² ≥ 0.95 on a manually counted subset |
| Data completeness | Martini: events missing in 20–25% of patients | ≥ 90% of planned events analysable |
| Reliability; artefact handling | Shahiri; Rantanen used manual correction | Report |
| Subgroups | Beta-blockers excluded (Martini); pacing; skin tone; arrhythmia; women only (Huiku, Rantanen); no neuromuscular block (Storm 2005) | Report beta-blockers, pacing, arrhythmia, skin tone, sex, age, diabetes/neuropathy, anticholinergics, vasopressors, hypovolaemia, hypothermia, neuromuscular block, volatile vs TIVA |

## 5. Open items
1. Full texts still needed:
   - Storm 2002 and 2008;
   - Logier 2010 (ANI);
   - Shahiri 2022;
   - Martini 2015 Supplemental Digital Content;
   - Huiku 2007 online supplement;
   - Luginbühl 2010 (NSRI);
   - a volatile-agent equivalent of the Bouillon model (e.g. Heyse 2012);
   - Seitsonen 2005;
   - Smith 1996 (pk);
   - Treister 2012.
2. Contact the Leiden group for Martini 2015's protocol and raw data.
3. Check whether VitalDB records remifentanil Ce, and how good its event annotations are.
4. Choose a skin conductance sensor (≥ 50 Hz, ≥ 12-bit, resolution ≪ 0.002 µS) and electrode site; record a noise-floor segment each case.
5. Pre-register the constants before fitting on OAM-DATA:
   - normalisation (including the count transform), lag and ramp;
   - derivatives;
   - HRV detrending;
   - fluctuation detector settings;
   - arousal-flag thresholds;
   - the PreIntensity table and its variants;
   - the Bouillon parameter set;
   - opioid conversions;
   - the propofol PK model.
6. Implement and unit-test the Minto, Schnider/Eleveld, Marsh and Shafer PK models (or adopt an open, validated implementation).
7. OAM-DATA case report form:
   - clinical-signs log;
   - SBP > 130 events;
   - TOF;
   - anticholinergic and vasoactive drug times;
   - EDA electrode site;
   - event buttons with a second observer.
8. Choose a final name for the module (see the naming note at the top).
9. Decide whether to revise PHIL-016 (see the note at the top).
