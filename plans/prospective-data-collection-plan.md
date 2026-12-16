# Open Anaesthesia Monitor: plan for collecting prospective data

*Draft v0.5, 16 Dec 2026 (Narcotrend comparator added, §3b); v0.4 14 Dec 2026 (v0.3 1 Dec 2026; status updated 7 Dec 2026; governance section added 10 Dec 2026; EEG montage section added 13 Dec, revised 14 Dec, and revised again 14 Dec 2026 after the depth-stage checks). Working title: **OAM-DATA**. This is not regulatory advice. Confirm the design with the sponsor, a statistician and the MHRA. "Open nociception index" replaced the working name "openNOL" on 7 Dec 2026 (NOL is Medasense's trademark).*

## Status log
| Date | Action | Outcome |
|---|---|---|
| 7 Dec 2026 | Emailed MHRA (info@mhra.gov.uk, subject "Clinical investigation enquiry – recording-only observational study using CE/UKCA-marked monitors") asking whether OAM-DATA is a device clinical investigation, including the Northern Ireland position | Awaiting reply. Chase if nothing received in about 4 weeks (early Jan 2027) |
| 13 Dec 2026 | Montage proposal: frontal EEG + EOG core, occipital optional; vertical EOG to use a dedicated supraorbital electrode | Superseded 14 Dec |
| 14 Dec 2026 | **Montage decision (Alice): no extra electrodes may be necessary.** Core = frontal EEG pair only; EOG and occipital electrodes are optional extras (§3a) | OAM must work, and pass its safety tests, on the frontal pair alone |
| 14 Dec 2026 | **Depth-stage decision (Alice, option C):** the absolute-amplitude Kugler-type stage is paused after three failed checks (`plans/depth-stage-decision-pause-and-redesign.md`). §3a revised: the optional subset now records what any frontal scheme needs and no open dataset has | Optional subset becomes essential for development, not just "what electrodes add". Still optional for the device |
| 16 Dec 2026 | **Narcotrend comparator approved (Alice).** Part of the "Narcotrend-equivalent" interim milestone (`plans/depth-stage-decision-narcotrend-equivalent.md`) | §3b added. Preferred route: replay recorded EEG into a loaned Narcotrend after surgery, so no extra electrodes on the patient |

## 1. Purpose
Build an openly licensed, UK, multi-site dataset of synchronised raw intraoperative signals alongside **reference BIS and NOL values** and clinical event labels. It would let us:
- validate **openibis** against BIS on UK patients;
- train and calibrate the **open nociception index** against the reference NOL index. No open dataset found so far supports this;
- develop and validate an **OAM depth stage** on frontal EEG alone. The first, absolute-amplitude design was paused on 14 Dec 2026: on the BIS sensor, anaesthetic slow waves are far smaller than Kugler's criteria, and awake eye movements are larger. **No open dataset records the target montage under anaesthesia together with labelled eye movements and a responsiveness reference.** The optional subset (§3a) is designed to supply them;
- measure, for the first time, how the OAM depth stage agrees with the **Narcotrend**, the commercial implementation of Kugler staging, on the same EEG (§3b);
- share the dataset (VitalDB format) so others can check our work. The release model and licence are still to be decided; see §11.

## 2. Central design decision: record only, using marked devices
Collect data **only with UKCA/CE-marked devices used within their intended purpose**, recorded passively. Run openibis and the open nociception index **offline, after surgery**. Nothing unmarked touches the patient or affects care.

The aim is that this is then **not** a clinical investigation of our device. That would mean no MHRA notification and no 60-day clock: just a standard non-CTIMP IRAS application (REC + HRA/HCRW approval). **Confirm this with the MHRA and the sponsor before relying on it** (MHRA enquiry sent 7 Dec 2026).

Our own hardware isn't used until phases 3 and 4 of the routing plan. OAM-DATA then becomes their reference dataset and comparison arm. This applies to the montage subset too: the target montage is recorded with a marked EEG amplifier, not the OpenBCI Cyton.

## 3. Signals and equipment
| Signal | Source (marked device) | Notes |
|---|---|---|
| Frontal EEG (2 channels, raw) + BIS, SQI, SR, EMG | Medtronic BIS (standalone Vista or a Philips/GE module) | Raw EEG is needed for openibis and the depth stage. This is the core EEG. On VitalDB the two channels behave as an ipsilateral pair sharing an electrode; confirm the electrode mapping for the sensor used |
| *Optional, subset only:* frontopolar EEG referenced to the mastoid, EOG, and optionally occipital EEG (§3a) | A UKCA/CE-marked EEG amplifier (to be chosen; raw data at ≥ 250 Hz, separate electrodes, DC or ≤ 0.1 Hz high-pass) | **Essential for depth-stage development** (§1). Positions must coexist with the BIS sensor; synchronise clocks with VitalRecorder |
| NOL index + its inputs (PPG, skin conductance, temperature, movement) | Medasense PMD-200 (CE marked; distributed by Medtronic in Western Europe; connects to Philips and Mindray monitors) | **Key question for Medasense/Medtronic:** can raw sensor signals be exported, or only the NOL value? If only NOL, add a separate marked skin conductance sensor on the other hand |
| ECG, PPG/SpO₂, blood pressure, temperature | Theatre patient monitor (e.g. Philips IntelliVue, GE) | 500 Hz waveforms where available |
| End-tidal agent, MAC, ventilation | Anaesthetic machine | |
| Drug infusions (propofol, remifentanil, TCI targets) | Infusion pumps | |
| Neuromuscular monitoring (train-of-four) | Quantitative neuromuscular monitor where available | Gives the timing and depth of block; needed to separate the awake-unparalysed and awake-paralysed cases |
| **Recording** | **VitalRecorder** (free; from the VitalDB team; supports Philips, GE, Dräger, BIS, Fresenius, B. Braun and others) | Output files are compatible with VitalDB. Check PMD-200 and amplifier support. Needs clinical engineering and IT approval, and isolation for the laptop if it's in the patient environment |

## 3a. EEG montage (decision 14 Dec 2026; revised 14 Dec 2026)
**Principle (Alice): no extra electrodes may be necessary.** More electrodes are cumbersome for the anaesthetist and surgeon and use too many Cyton channels. OAM must work, and pass its safety tests, on the **frontal EEG pair alone** (with reference and ground). That principle is unchanged: the subset below is for **development**, not part of the device.

**Why the subset matters now.** Three checks (14 Dec 2026; `results/depth-stage-*`) showed that:
- below 20 Hz on one frontal derivation, an awake patient's eye movements produce slow activity larger than anaesthetic slow waves;
- features that separate them on one montage (wave shape, polarity) do not transfer to another;
- on the BIS sensor, anaesthetic slow waves are typically 25 µV peak-to-peak, so absolute criteria taken from longer derivations do not apply.

Any frontal scheme therefore has to be developed on **the montage it will run on**, with **eye movements labelled independently**. No open dataset provides that under anaesthesia.

**Core (all patients)**

| Role | Positions | Status |
|---|---|---|
| Frontal EEG | BIS sensor | **Core** |

**Optional subset (development)**

| Role | Positions | Purpose |
|---|---|---|
| Frontopolar EEG | Fp1 and Fp2, referenced to a mastoid (the intended OAM montage). The BIS strip occupies one side of the forehead, so either use the side the strip leaves free, or a bilateral sensor; **a clinical neurophysiologist to decide** | Develop and test on the target montage; test left–right rules, which the BIS strip cannot |
| Reference and ground | Mastoid reference; ground as the amplifier requires | As above |
| Vertical EOG | Above and below the eye on the side without the BIS strip; never use Fp1/Fp2 as the above-eye electrode | Independent labels for blinks and vertical eye movements |
| Horizontal EOG | Outer canthi (LOC, ROC) | Independent labels for horizontal eye movements |
| Occipital EEG | O1, O2 (or PO7/PO8) | Optional within the subset: posterior alpha and the 16-substage scale |

**Scripted eye-movement calibration (subset, before induction, about 2 min, with all electrodes on).** Eyes open and still (30 s); ten blinks; five looks left and right; five looks up and down; eyes closed (30 s); a short spoken sentence and one swallow. Each step is time-stamped. This gives labelled blinks, eye movements and tongue and swallowing artefact on the target montage, which none of the sleep databases could. It is non-invasive and should take little theatre time, but check that with the sites.

**Emergence.** Keep recording until eye opening to command, with the time stamped.

**Awake controls.** Patients under regional anaesthesia **without sedation**, BIS sensor on, recorded for 20–30 min in theatre (subset electrodes where possible). They are the only practical source of long awake recordings in the real theatre artefact environment.

**Isolated forearm technique** in a subset gives a responsiveness reference independent of any index. Record neuromuscular block timing in all patients.

**Rules kept from earlier work:**
- **EMG and eye movements are never evidence of conscious state** (an awake, paralysed patient has neither). They may only remove, withhold or invalidate data.
- **EOG subtraction** (`oam/eog.py`) may be used when EOG electrodes are fitted, but **no step may depend on it**. Use bipolar eye signals (above minus below the eye, left minus right), never Fp1 as the above-eye electrode, and learn only from eye-movement events.
- Have a **clinical neurophysiologist** review the positions, and the coexistence with the BIS sensor, before they go into the protocol.

## 3b. Narcotrend comparator (added 16 Dec 2026)
**Purpose.** Compare the OAM Kugler-type stage with the Narcotrend's stage on the same patients, alongside BIS and, in the isolated forearm subset, a responsiveness reference. No study has compared an open Kugler-type stager with the Narcotrend; the isolated forearm results would show where both fail.

**Preferred route: offline replay (no patient contact).** Record the BIS-sensor EEG as usual and, after surgery, replay it as an analogue signal into a loaned Narcotrend (MT MonitorTechnik, e.g. Narcotrend-Compact M), logging its stage, index and artefact messages. Reasons:
- The Narcotrend needs its own forehead electrodes, at least 8 cm apart plus a reference (Schultz 2004). With the BIS strip, and the montage subset where fitted, there may not be room, and Alice's rule is that no extra electrode should be necessary.
- Nothing extra touches the patient, so the comparator does not change the study's risk or regulatory position.
- Replay has been done before: Schneider et al. (Anesthesiology 2004) replayed BIS-monitor EEG into a Narcotrend through a digital-to-analogue converter; in one volunteer, replayed values were within 5 points of live values 75% of the time and differed by more than 10 points 8% of the time. Our replay set-up needs the same check (§3b validation).
- The same set-up can replay Schuller's awake-paralysed recordings (January list), if he agrees.

**Caveats.** Replay uses the BIS sensor's derivation and 128 Hz sampling, not the Narcotrend's own electrodes; the Narcotrend's per-patient plausibility limits may behave differently on replayed EEG; replaying for research may fall outside the Narcotrend's intended purpose, which matters for bench work only (no patient), but confirm with MT MonitorTechnik and the sponsor. Using a loaned device may come with terms on publication or reverse engineering: legal review before signing (UK CDPA s.50BA permits a lawful user to observe, study and test a program's behaviour, and s.296A makes contract terms that prevent this void; not legal advice).

**Validation of the replay set-up.** In a few pilot patients where the neurophysiologist confirms there is room, record a live Narcotrend alongside and compare live with replayed output, as Schneider did. If live recording is never feasible, report the replay as unvalidated against live use.

**Alternative: live Narcotrend in a subset.** A marked device used within its intended purpose, so in principle within §2. Only if electrode space allows (neurophysiologist to decide), and never in all patients.

**Analysis (to be pre-registered with the statistician).** Agreement between the OAM stage and the Narcotrend stage (exact and within one substage, weighted kappa), by period and agent; and, in the isolated forearm subset, each monitor's reading at verified responses.

## 4. Labels and annotations
- **Timestamped events** on a tablet, for example induction, loss of response, laryngoscopy and intubation, skin incision, major surgical stimuli, extubation and eye opening. In the subset, each step of the scripted eye-movement calibration (§3a).
- **Drug boluses:** opioids, ketamine, vasoactive drugs, local or regional anaesthetic blocks, **neuromuscular blocking drugs and reversal** (needed to test any index against paralysis). Hand-given hypnotic boluses must be time-stamped: their absence made the "drug-free awake" interval uncertain in VitalDB.
- **Recovery (PACU):** pain scores (NRS) at fixed times, rescue opioid doses, and optionally delirium screening.
- **Covariates:** age, sex, BMI, ASA grade, type of surgery, maintenance technique (TIVA or volatile), regional anaesthesia, beta-blockers and other relevant drugs, and **skin tone** (Monk or Fitzpatrick scale). PPG-based indices may be biased by skin pigmentation, so this matters for the open nociception index.

## 5. Population and sample size (placeholders for the statistician)
- **Adults** having elective surgery under general anaesthesia, expected to last at least 60 minutes, with capacity to consent. **Plus** a group of adults having surgery under regional anaesthesia without sedation, as awake controls (§3a).
- **Exclusions:** emergency surgery, lack of capacity, and conditions that make skin conductance or PPG unreliable (e.g. severe peripheral vascular disease, an arrhythmia like AF). Treat paediatrics as a separate later study.
- **Pilot:** about 30 cases at the lead site to prove the pipeline end to end, including the montage subset and the eye-movement calibration.
- **Main study:** about 300–500 cases across 3–5 sites in at least 2 UK nations. Use stratified recruitment for age, TIVA versus volatile, regional anaesthesia, and skin tone.
- **openibis:** size for Bland–Altman limits of agreement against BIS, with repeated measures within patients.
- **Open nociception index:** size by the number of standardised noxious events (intubation, incision) and for discrimination against NOL.
- **Depth stage:** size the montage subset for development *and* a separate held-out test. As a planning placeholder for the statistician: of the order of 60–100 general anaesthesia patients and 30–50 regional awake controls in the subset, split before any analysis. The response's G4 criteria (at most 2 of 150 awake controls ever shown D1 or deeper) imply about 150 awake controls in total for the final test; that may need more than one study.

## 6. Consent and open data
- **Written consent** at pre-assessment or on the day of surgery (allow reflection time), **including explicit consent to share the anonymised data**, naming the release route chosen in §11. Using routine data without consent (via CAG) would not support release outside the NHS.
- **Anonymisation for release:** remove dates, shift timings, band ages, and run a k-anonymity check on demographics. The Barcelona SICU dataset on PhysioNet is a good model.
- **Data governance:** a DPIA, a data management plan, pseudonymised storage within the NHS, and transfer to a university or repository only after anonymisation.
- **No data from the electronic patient record without a data-sharing agreement.** If drug or demographic data are pulled from the trust's EPR (e.g. Epic) rather than recorded by the research team, the trust is the data controller for that flow and it needs its own DPIA and agreement.

## 7. Approvals route
1. Confirm the sponsor. This is still a blocker.
2. Get a written view from the MHRA, or from the sponsor's regulatory lead, that OAM-DATA is **not** a device clinical investigation. *(MHRA enquiry sent 7 Dec 2026; awaiting reply.)* A marked EEG amplifier and EOG electrodes in a subset, and the scripted eye-movement calibration, should not change this, provided the amplifier is used within its intended purpose. Nor should offline replay into a Narcotrend (§3b), which involves no patient. Mention them in any follow-up to the MHRA.
3. Submit an **IRAS non-CTIMP application** for REC review + HRA/HCRW approval, with NHS R&D in Scotland and Northern Ireland.
4. Arrange local capacity and capability sign-off, and clinical engineering approval for the recording set-up, at each site.

This would be the project's **first IRAS application**. It's lower risk and builds the sponsor relationship and site network before the clinical investigation.

## 8. Indicative timeline
| When | Milestone |
|---|---|
| Dec 2026 – Feb 2027 | Agree sponsor; MHRA/regulatory opinion; approach Medasense/Medtronic about raw data export and equipment loan; **choose the marked EEG amplifier and agree the montage subset with a clinical neurophysiologist**; consult a statistician; **ask MT MonitorTechnik about a Narcotrend loan for replay (§3b)**; **recruit patient and public involvement (PPI) members** |
| Feb – Apr 2027 | Protocol, PIS/consent form, DPIA, data management plan, data release policy (with PPI input); IRAS submission |
| Apr – Jul 2027 | REC, HRA and devolved approvals; site set-up; VitalRecorder bench testing, including amplifier synchronisation; **publish the governance pack (§11) before the first patient** |
| Q3 2027 | Pilot (about 30 cases) and pipeline review |
| Q4 2027 – 2028 | Multi-site recruitment; rolling dataset releases |

## 9. Budget items to cost
- BIS sensors (not routine at all UK sites) and PMD-200 single-use sensors.
- PMD-200 loan or purchase.
- **A marked EEG amplifier, electrodes and set-up time for the montage subset** (no longer only optional in budget terms: depth-stage development depends on it).
- Quantitative neuromuscular monitors where sites lack them.
- Narcotrend loan, and a calibrated digital-to-analogue replay set-up (§3b).
- Recording laptops and data cables.
- Research nurse or fellow time for annotation, the eye-movement calibration, and PACU follow-up.
- Data curation and repository hosting.
- Clinical engineering time.
- PPI payments (NIHR rates) and a lay member's time on the oversight board.
- Possible funders: NIHR i4i (device development), NIHR RfPB, and the National Institute of Academic Anaesthesia (NIAA) and its partner charities.

## 10. Risks
| Risk | Mitigation |
|---|---|
| PMD-200 won't export raw signals, or Medasense terms restrict building the open nociception index | Add an independent marked EDA sensor; do legal review of terms; frame the work as independent validation |
| The MHRA judges this a clinical investigation | Remove anything unmarked; if it's still caught, fold it into the phase 3 clinical investigation |
| The depth stage cannot be made safe on frontal EEG alone | Already realised for the absolute-amplitude design (14 Dec 2026). The subset (§3a) is the mitigation. If a relative scheme also fails on it, report the failure, keep the stage off the main display, and revisit optional electrodes only as an explicit design decision |
| The montage subset cannot coexist with the BIS sensor, or sites will not fit it | Neurophysiologist review before protocol; pilot it in the first 30 cases; fall back to EOG plus a single contralateral frontopolar channel |
| Annotation burden and missing events | Tablet app with one-tap events; cross-check against changes in infusion pump rates |
| Consent rates for open sharing | Offer a tiered consent; if needed, release those cases only to controlled-access users |
| Bias in the dataset (skin tone, age) | Stratified recruitment targets and a diverse mix of sites |
| Released data re-identified, or used to train a closed commercial index | Controlled-access release (§11); re-identification risk assessment before each release; a data use agreement that can't be enforced on an openly downloadable dataset |

## 11. Governance and transparency (lessons from Royal Free / DeepMind Streams)
**Background.** In 2015 the Royal Free shared identifiable records of about 1.6 million patients with DeepMind to test the Streams AKI alert app, relying on implied consent for "direct care"; only about one in six related to AKI patients (Powles & Hodson, *Health and Technology*, March 2017). In July 2017 the **ICO** found no adequate legal basis for using the data in that testing and concerns about what patients were told; the trust signed an undertaking. DeepMind conceded it had focused on clinicians rather than accountability to patients and the public, and should have publicised the work from the start.

**What OAM-DATA already does differently:** explicit research consent, ethics review, no data used beyond what's consented, anonymisation before release.

**What to add:**
1. **Purpose limitation.** List every intended use in the protocol and consent form: validating openibis, developing the open nociception index, developing the OAM depth stage, publishing the dataset, and any later regulatory submission for our own device. A new use means a protocol amendment, not reuse.
2. **Publish the governance pack before the first patient:** protocol, ethics and HRA approval letters, DPIA summary, data management plan, data release policy and data licence, plus a public dataset register listing what has been released and to whom. This is the project's openness principle applied to governance.
3. **Patient and public involvement from the start.** A PPI group to review the consent form and, in particular, the release model. Their view should decide between open and controlled access.
4. **Independent oversight before it's needed.** A small data and algorithm oversight board, including a lay member, set up before recruitment, not after problems arise.
5. **Release model, decided before ethics submission.** Options:
   - *Open download* (as VitalDB, CC BY 4.0): maximum reuse and reproducibility; no way to withdraw data or stop commercial or closed use.
   - *Controlled access* (as PhysioNet credentialed datasets: approved users, training, signed data use agreement): lower re-identification risk, and the agreement can require that derived models be shared openly or forbid attempts to re-identify. More friction for researchers.
   - Leaning: **controlled access for full-resolution intraoperative records**, with a smaller, more heavily de-identified open subset for teaching and benchmarking. Confirm with PPI and the sponsor's information governance lead.
6. **Licence realism.** Share-alike data licences (CC BY-SA, ODbL) probably don't bind models trained on the data, so they won't on their own stop a closed commercial index being built from OAM data. Only a data use agreement under controlled access can impose that condition. Get the sponsor's legal view.
