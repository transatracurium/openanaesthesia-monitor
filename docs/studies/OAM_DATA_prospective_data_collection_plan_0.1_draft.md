# OAM-DATA: plan for collecting prospective data

**Version 0.1, draft for review. Research use only. Not a medical device.**
Licence: CC BY-SA 4.0. Author: drafted with Claude for Alice Humphreys, 1 December 2026. This is not regulatory advice. Confirm the design with the sponsor, a statistician and the MHRA.

*Naming: "the open nociception index" is a working name for the module called OpenNOL elsewhere in this repository; NOL is a registered trademark of Medasense. Later protocol details for nociception (Martini-style event windows, skin conductance noise floor, extra case report form items) are in `docs/spec/OAM_nociception_index_specification_0.7_draft.md` section 5 and should be folded into the next version of this plan.*

## 1. Purpose
Build an openly licensed, UK, multi-site dataset of synchronised raw intraoperative signals alongside **reference BIS and NOL values** and clinical event labels. It would let us:
- validate **OpenIBIS** against BIS on UK patients;
- develop and calibrate the **open nociception index** against clinical events and pharmacological labels, and test its agreement with reference NOL. No open dataset found so far supports this;
- share the dataset openly (VitalDB format, CC BY 4.0) so others can check our work.

## 2. Central design decision: record only, using marked devices
Collect data **only with UKCA/CE-marked devices used within their intended purpose**, recorded passively. Run OpenIBIS and the nociception index **offline, after surgery**. Nothing unmarked touches the patient or affects care.

The aim is that this is then **not** a clinical investigation of our device. That would mean no MHRA notification and no 60-day clock: just a standard non-CTIMP IRAS application (REC + HRA/HCRW approval). **Confirm this with the MHRA and the sponsor before relying on it.**

Our own hardware isn't used until phases 3 and 4 of the routing plan. OAM-DATA then becomes their reference dataset and comparison arm.

## 3. Signals and equipment
| Signal | Source (marked device) | Notes |
|---|---|---|
| Frontal EEG (2 channels, raw) + BIS, SQI, SR, EMG | Medtronic BIS (standalone Vista or a Philips/GE module) | Raw EEG is needed for OpenIBIS |
| NOL index + its inputs (PPG, skin conductance, temperature, movement) | Medasense PMD-200 (CE marked; distributed by Medtronic in Western Europe; connects to Philips and Mindray monitors) | **Key question for Medasense/Medtronic:** can raw sensor signals be exported, or only the NOL value? If only NOL, add a separate marked skin conductance sensor on the other hand |
| ECG, PPG/SpO₂, blood pressure, temperature | Theatre patient monitor (e.g. Philips IntelliVue, GE) | 500 Hz waveforms where available |
| End-tidal agent, MAC, ventilation | Anaesthetic machine | |
| Drug infusions (propofol, remifentanil, TCI targets) | Infusion pumps | |
| **Recording** | **VitalRecorder** (free; from the VitalDB team; supports Philips, GE, Dräger, BIS, Fresenius, B. Braun and others) | Output files are compatible with VitalDB. Check PMD-200 support. Needs clinical engineering and IT approval, and isolation for the laptop if it's in the patient environment |

## 4. Labels and annotations
- **Timestamped events** on a tablet, for example induction, loss of response, laryngoscopy and intubation, skin incision, major surgical stimuli, extubation and eye opening.
- **Drug boluses:** opioids, ketamine, vasoactive drugs, local or regional anaesthetic blocks.
- **Recovery (PACU):** pain scores (NRS) at fixed times, rescue opioid doses, and optionally delirium screening.
- **Covariates:** age, sex, BMI, ASA grade, type of surgery, maintenance technique (TIVA or volatile), regional anaesthesia, beta-blockers and other relevant drugs, and **skin tone** (Monk or Fitzpatrick scale). PPG-based indices may be biased by skin pigmentation, so this matters for the nociception index.

## 5. Population and sample size (placeholders for the statistician)
- **Adults** having elective surgery under general anaesthesia, expected to last at least 60 minutes, with capacity to consent.
- **Exclusions:** emergency surgery, lack of capacity, and conditions that make skin conductance or PPG unreliable (e.g. severe peripheral vascular disease, an arrhythmia like AF). Treat paediatrics as a separate later study.
- **Pilot:** about 30 cases at the lead site to prove the pipeline end to end.
- **Main study:** about 300–500 cases across 3–5 sites in at least 2 UK nations. Use stratified recruitment for age, TIVA versus volatile, regional anaesthesia, and skin tone.
- **OpenIBIS:** size for Bland–Altman limits of agreement against BIS, with repeated measures within patients.
- **Nociception index:** size by the number of standardised noxious events (intubation, incision) and for discrimination against NOL.

## 6. Consent and open data
- **Written consent** at pre-assessment or on the day of surgery (allow reflection time), **including explicit consent to share the anonymised data openly**. Using routine data without consent (via CAG) would not support open release.
- **Anonymisation for release:** remove dates, shift timings, band ages, and run a k-anonymity check on demographics. The Barcelona SICU dataset on PhysioNet is a good model.
- **Data governance:** a DPIA, a data management plan, pseudonymised storage within the NHS, and transfer to a university or open repository only after anonymisation.

## 7. Approvals route
1. Confirm the sponsor. This is still a blocker.
2. Get a written view from the MHRA, or from the sponsor's regulatory lead, that OAM-DATA is **not** a device clinical investigation.
3. Submit an **IRAS non-CTIMP application** for REC review + HRA/HCRW approval, with NHS R&D in Scotland and Northern Ireland.
4. Arrange local capacity and capability sign-off, and clinical engineering approval for the recording set-up, at each site.

This would be the project's **first IRAS application**. It's lower risk and builds the sponsor relationship and site network before the clinical investigation.

## 8. Indicative timeline
| When | Milestone |
|---|---|
| Dec 2026 – Feb 2027 | Agree sponsor; MHRA/regulatory opinion; approach Medasense/Medtronic about raw data export and equipment loan; consult a statistician |
| Feb – Apr 2027 | Protocol, PIS/consent form, DPIA, data management plan; IRAS submission |
| Apr – Jul 2027 | REC, HRA and devolved approvals; site set-up; VitalRecorder bench testing |
| Q3 2027 | Pilot (about 30 cases) and pipeline review |
| Q4 2027 – 2028 | Multi-site recruitment; rolling dataset releases |

## 9. Budget items to cost
- BIS sensors (not routine at all UK sites) and PMD-200 single-use sensors.
- PMD-200 loan or purchase.
- Recording laptops and data cables.
- Research nurse or fellow time for annotation and PACU follow-up.
- Data curation and repository hosting.
- Clinical engineering time.
- Possible funders: NIHR i4i (device development), NIHR RfPB, and the National Institute of Academic Anaesthesia (NIAA) and its partner charities.

## 10. Risks
| Risk | Mitigation |
|---|---|
| PMD-200 won't export raw signals, or equipment terms restrict independent use of the recorded data | Add an independent marked EDA sensor; have the sponsor's contracts team review terms; frame the work as independent validation |
| The MHRA judges this a clinical investigation | Remove anything unmarked; if it's still caught, fold it into the phase 3 clinical investigation |
| Annotation burden and missing events | Tablet app with one-tap events; cross-check against changes in infusion pump rates |
| Consent rates for open sharing | Offer a tiered consent; if needed, release those cases only to controlled-access users |
| Bias in the dataset (skin tone, age) | Stratified recruitment targets and a diverse mix of sites |
