# OAM: study split and approvals routing plan

**Version 0.1, draft for review. Research use only. Not a medical device.**
Licence: CC BY-SA 4.0. Author: drafted with Claude for Alice Humphreys, 30 November 2026. This is a starting map for discussion with the prospective sponsor's R&D office and the MHRA. It is not regulatory advice.

## Key facts so far
- The device (OpenAnaesthesia Monitor) has **no UKCA/CE mark**.
- **Sponsor:** not yet decided. This blocks every IRAS or MHRA submission.
- **Sites:** UK-wide, including Scotland, Wales and Northern Ireland.
- **Planned work:** existing-data analysis, an observational study, interventional testing on patients, and a staff usability study.
- **Algorithms:**
  - OpenIBIS, an open reimplementation of the BIS depth-of-anaesthesia index (Connor, *Anesth Analg* 2022);
  - the open nociception index (working name; called OpenNOL elsewhere in this repository), a planned transparent nociception index. See `docs/spec/OAM_nociception_index_specification_0.7_draft.md`.

## Proposed phases

| Phase | Work | Likely route | Main approvals |
|---|---|---|---|
| 1 | **Existing data only**: validate OpenIBIS and develop the nociception index on open datasets | Probably no IRAS application, *if* the data is fully anonymised and publicly licensed | Sponsor or university ethics sign-off; data licence and DUA compliance. Use the HRA decision tool to confirm that no REC review is needed |
| 1b | (Optional) Retrospective NHS data | Non-CTIMP IRAS application | REC + HRA/HCRW approval; NHS R&D in Scotland and NI; CAG (England/Wales) or PBPP (Scotland) if identifiable data is used without consent |
| 2 | **Staff usability study**: human factors work without patients | IRAS, possibly HRA approval only (no REC) if staff-only at NHS sites | HRA/HCRW approval; R&D at each site. Feeds the IEC 62366 usability file |
| 3 | **Observational study**: the monitor runs alongside usual care and its readings don't affect treatment | Probably an **MHRA clinical investigation** even though it's observational, because the device is unmarked and its performance is being assessed. Confirm with the MHRA flowchart | MHRA notification (≥60 days before start) + REC; consider the MHRA/HRA coordinated pathway |
| 4 | **Testing on patients**: accuracy and safety | MHRA clinical investigation | As for phase 3. The NI site must meet the EU MDR, which also satisfies UK MDR 2002 |

Phases 3 and 4 could be one clinical investigation plan with staged objectives. That would mean one MHRA notification and one REC review.

The prospective data collection study (OAM-DATA, `OAM_DATA_prospective_data_collection_plan_0.1_draft.md`) is designed to use only marked devices, so that it can go through a standard non-CTIMP IRAS application before phase 3.

## Blockers to resolve first
1. **Agree the sponsor.** For an unmarked device, the sponsor carries legal responsibility. Talk to the R&D offices of the likely lead trust and university.
2. **Decide who the manufacturer is.** Being open source doesn't remove the need for a legal manufacturer, a technical file, a risk management file (ISO 14971), a software lifecycle (IEC 62304), and electrical safety and EMC evidence (IEC 60601-1 / -1-2) before patient use.
3. **Northern Ireland.** Design the device to EU MDR requirements from the start.
4. **Book an MHRA regulatory advice meeting** early.

## Phase 1 candidate open datasets
| Dataset | Contents | Use |
|---|---|---|
| **VitalDB** (Seoul National University Hospital; vitaldb.net and PhysioNet) | 6,388 non-cardiac surgical cases; 2-channel BIS EEG waves at 128 Hz, plus BIS, SQI, SR, EMG and SEF numerics; 500 Hz PPG and ECG; drug infusion data. Licence: CC BY 4.0 | **Main OpenIBIS validation set**: run OpenIBIS on the EEG waves and compare with the recorded BIS. PPG and ECG cover part of the nociception index inputs |
| PhysioNet: *Behavioral and autonomic dynamics during propofol-induced unconsciousness* (Subramanian, Purdon, Barbieri et al.) | EDA and heart rate variability during propofol; open access | Skin conductance features |
| PhysioNet: *Pulse amplitudes from EDA under controlled propofol sedation* | 22 volunteers; open access | EDA features |
| University of Cambridge repository: Chennu et al. propofol sedation EEG | 20 volunteers, high-density EEG, sedation transitions | Light-sedation range for OpenIBIS |
| PhysioNet: perioperative frontal EEG and delirium cohort (646 patients) | Restricted; summary parameters; raw EDF on request | Possible external validation, subject to access |

**Gap:** no open dataset found has the full NOL input set (PPG, skin conductance, temperature, accelerometry) alongside reference NOL values. The nociception index can be developed on open data against surrogate labels such as noxious stimulus events (intubation, incision) and drug concentrations. Calibrating it against reference NOL values would need prospective data or a partnership with an existing NOL study group. Martini et al. (Anesthesiology 2015) state that their raw data are available from the corresponding author.

## Potential NOL collaborators (as of 1 Dec 2026)
| Group | Key people | Focus | Why relevant |
|---|---|---|---|
| Université de Montréal / Maisonneuve-Rosemont Hospital | Philippe Richebé, Louis Morisson | Many NOL RCTs (NOLGYN, NOLint, EsmoNOL, BIS+NOL); machine-learning work with Polytechnique Montréal | Largest intraoperative NOL datasets, and experience combining NOL with BIS |
| Leiden University Medical Center (Netherlands) | Albert Dahan, Martijn Boon, Marieke Niesters, Fleur Meijer, Imeen van der Wal | NOL-guided fentanyl and remifentanil RCTs; NOL in the ICU; Martini 2015 validation study | Strong pharmacology and PK/PD modelling (Erik Olofsen); RCT datasets with drug dosing |
| McGill University (Montreal) | Céline Gélinas (CPOT developer) | Validating NOL for ICU pain | Labels for awake and ICU patients (self-report, CPOT) |
| Israel | Ruth Edry (co-author on NOL development), Yaacov Gozal | NOL development and early trials | Close to the algorithm's origins; probably tied to Medasense |
| Others | Université Libre de Bruxelles; Lithuanian University of Health Sciences (Kaunas) | Smaller NOL studies | Possible extra data |

**Caveats:**
- No UK NOL research groups were found.
- NOL research data is generally "not publicly available". Groups may be bound by agreements with the manufacturer that limit sharing raw signals for building an independent open index. Ask about this early.
- Frame the collaboration as an independent, transparent validation, as Connor did for openibis, rather than as copying NOL.
