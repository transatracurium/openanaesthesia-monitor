# OAM: prior work

**Version 0.4, draft for review. Research use only. Not a medical device.**
Licence: CC BY-SA 4.0. Author: drafted with Claude for Alice Humphreys, 1–11 December 2026.

*v0.1 (1 Dec) was a web scoping search. v0.2 added a structured PubMed search (method and log in section 9). v0.3 expands the Wehrman et al. entry (section 1) after reading its full text. Section 8a (background reading) was added later on 7 Dec 2026. v0.4 (11 Dec) corrects and expands the three Connor entries in section 1 after reading their full texts. This is still a single-reviewer search of one database, not a PRISMA systematic review. Before claiming novelty in a grant or paper, repeat it in Embase and IEEE Xplore, search GitHub and Zenodo, and have a second reviewer screen.*

*Naming: "the open nociception index" is the module's neutral working name (NOL is a registered trademark of Medasense); a final name is still to be chosen.*

## Summary
- **No open nociception index was found.** PubMed has no open reimplementation or open-code version of NOL, SPI, ANI, qNOX or any other intraoperative nociception index. Several academic ML nociception models exist, but none of their abstracts mention released code or data.
- **No combined open monitor was found.** Nothing in PubMed combines an open hypnosis index, an open nociception index and open hardware.
- **openibis is already used by other groups.** Wehrman et al. (BJA 2025) used it to reconstruct BIS in 70 volunteers across two centres. That supports using it as a research tool. The same paper reports only moderate agreement with a BIS Vista analogue replay (r = 0.675), so agreement with the commercial index remains to be shown, and is part of our validation plan.
- **Evidence that commercial nociception monitors improve outcomes is weak and inconsistent.** The largest network meta-analysis (38 RCTs, 3,412 patients) found that only pupillometry reduced intraoperative opioid use. NOL-specific meta-analyses disagree, and several included trials had manufacturer conflicts of interest. This is an argument *for* an open, independently validated index. It also means the open index shouldn't promise clinical benefit that the commercial devices haven't shown.
- **Open data and recording infrastructure exists** (VitalDB, Vital Recorder, VSCapture, OpenICE), but no open dataset pairs raw nociception signals with reference NOL values.

The likely novel contribution is the combination: open algorithms for both hypnosis and nociception, open hardware, an open UK multi-site dataset with reference NOL, and a regulated UK clinical pathway.

## 1. Open BIS work (Connor)
*Entries below corrected and expanded from the full texts, 11 Dec 2026.*
- **Forensic disassembly.** Connor CW. *A forensic disassembly of the BIS monitor.* Anesth Analg 2020;131:1923–33. doi:10.1213/ANE.0000000000005220. PMID 33093360. An A-2000 monitor bought second-hand; the BIS Engine (`biseng.io`, code dated 1995) runs on a TMS320C32 DSP and was extracted via a JTAG interface left on the board. Found a bug in the SEF routine (returns 30 Hz for an isoelectric EEG). Argues key patents should have expired (Engine written 1995) and that reverse engineering an owned device is legally recognised discovery. Notes BIS reaches the mid-20s in natural sleep without burst suppression.
- **Emulator.** Connor CW. *Emulation of the BIS engine.* J Clin Monit Comput 2022;36:483–92. doi:10.1007/s10877-021-00676-2. PMID 33742345. Runs the A-2000 Engine in MAME (BSD-licensed TMS320C3x emulation). The input is a delta-sigma bitstream decoded to 128 Hz; BIS Vista USB exports (.r2a, int16, 0.0511 µV/step) can be fed in. **Emulated A-2000 vs a BIS Vista on the same EEG: r = 0.943, bias −6.4 ± 9.7 (one sleeping child, 3 h 45 min)**, comparable to the manufacturer's r = 0.963 between BIS Platform 3.4 and 4.0. Added white noise lifts BIS (+10 at about 4.5 µV); 50/60 Hz mains barely affects it.
- **openibis.** Connor CW. *Open reimplementation of the BIS algorithms for depth of anesthesia.* Anesth Analg 2022;135:855–64. doi:10.1213/ANE.0000000000006119. PMID 35767469.
  - **Reference:** native scores from the **emulated A-2000 engine**, run on raw EEG exported from a BIS Vista. 12 adult patients, 36 h 16 min, Mass General Brigham, mixed techniques ("with and without volatile agents", propofol, midazolam, opioids, regional). Agent mix not broken down.
  - **Three algorithms:** *ibis* mimics the engine (r = 0.997, bias −0.25 ± 2.6; 180 lines); *ezibis* drops rarely used and gray-box code (r = 0.985, 0.30 ± 5.9); *openibis* keeps only physiologically interpretable parts (r = 0.94, **bias +2.62 ± 12.0**; 64 lines; 96.9% within the clinical bands). openibis errs **high** where it diverges. Only the openibis MATLAB listing is published.
  - **Findings:** the score is driven mainly by low-gamma (30–47 and 40–47 Hz) components; the A-2000 engine **computes no bispectrum** (every FFT path discards phase). Burst suppression uses a baseline-compensated ±5 µV rule close to the proprietary QUAZI (r = 0.996). Assumes artefact-free 128 Hz EEG in µV.
  - **OAM check (11 Dec 2026):** `oam/openibis.py` matches the printed listing line by line for the PSD, suppression, sawtooth, components and mixer.
- **Independent use of openibis.** Wehrman JJ, Schuller PJ, Casey CP, Scheinin A, Kallionpää RE, Valli K, Revonsuo A, Kantonen O, Tanabe S, Filbey W, Pearce RA, Sleigh JW, Scheinin H, Sanders RD. *The relationship of bispectral index values to conscious state: an analysis of two volunteer cohort studies.* Br J Anaesth 2025;134:727–35. doi:10.1016/j.bja.2024.09.032. PMID 39665912. **This is the first published use of openibis by another group that we found.** Worth citing, and the authors are possible collaborators. Details from the full text (read 7 Dec 2026):
  - **Data:** 70 healthy adult volunteers (23 Wisconsin, 47 Finland), young (18–36 years) and mostly male, given propofol or dexmedetomidine as single agents. 1,381 EEG epochs, each taken before a serial awakening at which the participant was questioned about their experience. States: wake, connected consciousness, disconnected consciousness, unconscious (plus "no awakening" in the Finnish data).
  - **How openibis was used:** Connor's MATLAB code, not a port. Fp1 re-referenced to F7 to mimic the BIS montage; data downsampled to 128 Hz; one value per epoch, the mean of the final 20 s (window taken from Casey et al., BJA 2024;132:300–11).
  - **Findings:** openibis fell with estimated and measured drug concentration (for propofol about 13–18 points per µg/ml). Mean values were about 95 (wake), 84 (connected), 70 (disconnected) and 68 (unconscious), with wide interquartile ranges. Connected consciousness was separated from the other two states with about 14% error (Pk about 0.86); disconnected and unconscious were barely separable (AUC 0.544; Pk 0.74).
  - **Agreement with BIS:** openibis versus a BIS Vista replayed from the recorded EEG through an analogue link, r = 0.675 (Wisconsin 250 Hz data; supplementary material, which we have not seen). The authors suggest the replay method may explain part of the gap. *(Note 11 Dec 2026: their volunteers had propofol or dexmedetomidine, no volatile agents; our VitalDB finding that openibis reads high under propofol TIVA may be relevant.)*
  - **Authors' framing:** they describe the result as "some validation" of programmatic BIS reconstruction, and the paper's main conclusion is that BIS-type indices overlap heavily across states, not that openibis matches BIS.
  - **Limits:** volunteers, single agents, no opioid or neuromuscular block. Not a surgical-patient validation.
  - **Statistical methods worth borrowing:** the 20 s epoch summary and prediction probability (Pk; Smith, Dutton and Smith, Anesthesiology 1996;84:38–51) computed per participant, plus mixed models and Holm correction. Proposed in `docs/validation/OAM_alpha_test_strategy_0.1_draft.md` section 7.4a.
  - **Not checked:** whether their data or supplementary results are available for reuse. OAM now has its own Pk (`oam/agreement.py`), so pk4adi isn't needed.
- **Relevance:** openibis validation so far has used US patient data against the emulated A-2000 (Connor) and US and Finnish volunteer data against a BIS Vista replay (Wehrman). Our first VitalDB results (`results/vitaldb-exploratory-run-1.md` in the project) add a surgical-patient comparison against a later BIS, and found an agent-dependent offset. Validating on UK surgical patients (OAM-DATA) is new work.

## 2. VitalDB group (Seoul National University Hospital: Hyung-Chul Lee, Chul-Woo Jung)
- **Vital Recorder.** Lee HC, Jung CW. Sci Rep 2018;8:1527. doi:10.1038/s41598-018-20062-4. PMID 29367620. Free Windows software that records time-synchronised data from multiple anaesthesia devices. Automatic recording worked in 98.5% of 4,335 cases over 8 months in 10 theatres. Most failures were from Windows updates (44) or cable disconnection (19). **Lesson for OAM-DATA:** turn off automatic OS updates and secure cables.
- **VitalDB dataset.** Lee HC, Park Y, Yoon SB, Yang SM, Park D, Jung CW. Sci Data 2022;9:279. doi:10.1038/s41597-022-01411-5. PMID 35676300. 6,388 surgical cases, 196 intraoperative parameters, 500 Hz waveforms. Includes BIS raw EEG, PPG, ECG and TCI drug data. Open via API, Python library and PhysioNet. **The authors note it is single-centre and single-population (Asian), risking overfitting.** This supports the case for a UK multi-site dataset.
- **BIS prediction from drug infusions.** Lee HC, Ryu HG, Chung EJ, Jung CW. Anesthesiology 2018;128:492–501. doi:10.1097/ALN.0000000000001892. PMID 28953500. LSTM predicting BIS from propofol and remifentanil infusion histories.
- **Relevance:** VitalDB is our main phase 1 openibis validation set; Vital Recorder is our planned OAM-DATA recorder. **Gap:** no NOL, skin conductance or finger-probe temperature data, so it can't calibrate the open nociception index.

## 3. Other open recording and interoperability tools
- **VSCapture.** Karippacheril JG, Ho TY. *Data acquisition from S/5 GE Datex anesthesia monitor using VSCapture: an open source .NET/Mono tool.* J Anaesthesiol Clin Pharmacol 2013;29:423–4. doi:10.4103/0970-9185.117096. PMID 24106390. Open-source alternative to Vital Recorder for some monitors.
- **OpenICE.** Arney D et al. *An open-source, interoperable architecture for generating real-time surgical team cognitive alerts from heart-rate variability monitoring.* Sensors 2023;23:3890. doi:10.3390/s23083890. PMID 37112231. MGH's open medical device interoperability platform, here used for real-time ECG/HRV processing. A possible software architecture reference for the monitor.
- **Raspberry Pi SedLine archiver.** Archives raw four-channel EEG from a Masimo Root monitor to the cloud. https://pmc.ncbi.nlm.nih.gov/articles/PMC8760150

## 4. Commercial nociception indices: where they came from
Several indices were described in enough detail to reimplement, which matters for the open index's design.

| Index | Inputs | Key development paper | Notes |
|---|---|---|---|
| **SSI / SPI** (GE) | Finger PPG amplitude + heartbeat interval | Huiku M et al. *Assessment of surgical stress during general anaesthesia.* Br J Anaesth 2007;98:447–55. doi:10.1093/bja/aem004. PMID 17329347 | Developed on 60 patients, validated on 12. Paper gives a simple weighted formula. Follow-ups: Ahonen 2007 (BJA 98:456, PMID 17350969); Wennervirta 2008 (Acta Anaesthesiol Scand 52:1038, PMID 18840101). |
| **ANI** (MDoloris) | ECG HRV (respiratory sinus arrhythmia) | Logier R et al. *PhysioDoloris: a monitoring device for analgesia/nociception balance evaluation using heart rate variability analysis.* IEEE EMBC 2010:1194–7. doi:10.1109/IEMBS.2010.5625971. PMID 21095676 | HRV method described publicly. |
| **NoL / NOL** (Medasense) | PPG, skin conductance, temperature, accelerometry | Ben-Israel N et al. *Monitoring the nociception level: a multi-parameter approach.* J Clin Monit Comput 2013;27:659–68. doi:10.1007/s10877-013-9487-9. PMID 23835792. Martini CH et al. Anesthesiology 2015;123:524–34. doi:10.1097/ALN.0000000000000757. PMID 26154185 | Features: HR, HRV (0.15–0.4 Hz power), PPG amplitude, skin conductance level, skin conductance fluctuations and their time derivatives; random forest regression. Reference label in Ben-Israel: a composite of surgical stimulus level and scaled opioid effect-site concentration. |
| **Skin conductance (NFSC)** | Skin conductance fluctuations | Storm H. *Changes in skin conductance as a tool to monitor nociceptive stimulation and pain.* Curr Opin Anaesthesiol 2008;21:796–804. doi:10.1097/ACO.0b013e3283183fe4. PMID 18997532 | Not affected by haemodynamics or neuromuscular block. |
| **qNOX** (Conox) | EEG | Kong et al. Br J Anaesth 2025;134:736–45. doi:10.1016/j.bja.2024.10.051. PMID 39855933 | Independent validation: responded to intubation and incision but was **not better than heart rate or MAP**. |

The full texts of the Huiku, Ben-Israel, Martini and Storm papers (and others) are summarised in detail in `docs/spec/OAM_nociception_index_specification_0.7_draft.md`.

**NOL limitations reported in PubMed** (useful for the open index's design and test plan):
- **Pacing:** NOL rose with pacemaker-induced heart rate changes without any noxious input, until the device was recalibrated. Balan C et al. J Clin Monit Comput 2025;39:1309–16. doi:10.1007/s10877-025-01377-w. PMID 41182599.
- **Skin tone:** only an 8-patient pilot, written by Medasense staff. Weissbrod R, Blake C. Med Devices (Auckl) 2024;17:465–9. doi:10.2147/MDER.S492561. PMID 39558911. **This is a gap a UK multi-ethnic dataset could fill.**
- **ICU:** a retrospective pilot suggests NOL works in sedated, paralysed ICU patients. Bonvecchio E et al. J Anesth Analg Crit Care 2024;4:57. doi:10.1186/s44158-024-00193-z. PMID 39164731.

## 5. Does nociception monitoring improve outcomes?
| Review | Scope | Main finding |
|---|---|---|
| Snoek MAJ et al. Br J Anaesth 2025;134:180–91. doi:10.1016/j.bja.2024.09.020. PMID 39609176 | Network meta-analysis: 38 RCTs, 3,412 patients; NOL, ANI, SPI, pupillometry, CARDEAN | Only pupillometry reduced intraoperative opioid use. NOL was associated with shorter extubation times. Limited clinical benefit overall. |
| Sogut MS et al. Anesth Analg 2024;139:978–85. doi:10.1213/ANE.0000000000007180. PMID 39093819 | NOL only: 9 RCTs, 519 patients | No evidence that NOL reduces intraoperative opioid use (SMD −0.26, 95% CI −0.82 to 0.30; low certainty). |
| Bornemann-Cimenti H et al. Anaesthesia 2023;78:1493–501. doi:10.1111/anae.16148. PMID 37864430 | NOL only: 10 studies, 662 patients | Statistically significant but not clinically relevant reductions in early postoperative pain and opioids. **Six of the 10 studies reported a relevant conflict of interest.** |
| Meijer FS et al. J Clin Monit Comput 2020;34:629–41. doi:10.1007/s10877-019-00362-4. PMID 31327102 | 12 RCTs, five monitor types | Only SPI showed an opioid-sparing effect; no consistent effect on other outcomes. |
| Ma D et al. Front Med 2022;9:963185. doi:10.3389/fmed.2022.963185. PMID 36091708 | 21 RCTs, 1,957 patients | Less intraoperative opioid with monitor guidance, but 92% heterogeneity. |
| Hung KC et al. Minerva Anestesiol 2023;89:74–84. doi:10.23736/S0375-9393.22.16697-6. PMID 36282226 | ANI only: 6 RCTs, 399 patients | No reduction in intraoperative opioid use. |
| Pietrancosta et al. Eur J Pain 2026;30:e70227. doi:10.1002/ejp.70227. PMID 41631842 | Autonomic monitors, postoperative outcomes | Influences intraoperative opioid dosing; limited postoperative benefit. |

**Key single trial:** Ruetzler K et al. *NOL index-guided intraoperative analgesia for improved postoperative recovery.* Anesth Analg 2023;136:761–71. doi:10.1213/ANE.0000000000006351. PMID 36727855. Cleveland Clinic RCT, stopped for futility at 72 of 144 patients. NOL guidance gave nearly twice as much fentanyl and did not reduce early postoperative pain.

**Validation frameworks:**
- Shahiri TS et al. J Clin Monit Comput 2022;36:623–35. doi:10.1007/s10877-021-00772-3. PMID 34783941. 15 ANI/NOL validation studies; AUCs 0.83–0.99 for detecting noxious stimuli, but there is no gold standard.
- Van Santvliet et al. Curr Opin Anaesthesiol 2024;37:352–61. doi:10.1097/ACO.0000000000001390. PMID 38841919. Proposes a stepwise validation structure for nociception monitors. **Worth adopting for the open index's validation plan.**
- Ledowski T. Br J Anaesth 2019;123:e312–21. doi:10.1016/j.bja.2019.03.024. PMID 31047645. Review of commercial solutions.
- Laferrière-Langlois P et al. Anesth Analg 2024;138:295–307. doi:10.1213/ANE.0000000000006860. PMID 38215709. Notes nociception monitors are underdeveloped compared with pEEG.

**Implications for this project:**
1. A transparent, independently validated index addresses a real gap: much of the NOL evidence comes from manufacturer-linked studies.
2. Frame the open index as a **measurement** tool first. Don't claim it improves outcomes; the commercial devices haven't clearly shown that.
3. Primary endpoints should be discrimination of noxious events and agreement with reference indices, not opioid sparing.

## 6. Academic ML nociception models (none open)
| Study | Signals | Labels | Notes |
|---|---|---|---|
| Abdel Deen OMT et al. Sensors 2025;25:1150. doi:10.3390/s25041150. PMID 40006379 | EEG + PPG + ECG; MLP and LSTM | Expert anaesthetist assessments | Two Taiwanese hospitals. **Closest to our combined approach**, but no open code or data mentioned in the abstract. |
| Choi BM et al. J Med Internet Res 2021;23:e23920. doi:10.2196/23920. PMID 33533723 | PPG spectrogram; CNN | Pre- vs postoperative pain | 100 patients, conscious; AUC 0.76. |
| Gonzalez-Cava JM et al. Comput Biol Med 2020;118:103645. doi:10.1016/j.compbiomed.2020.103645. PMID 32174322 | ANI + haemodynamics; SVM | Anaesthetist decisions to change opioid dose | 17 patients. Same group made the open-hardware HEGduino NIRS study (section 8). |
| Park I et al. Korean J Anesthesiol 2024;77:195–204. doi:10.4097/kja.23583. PMID 38176698 | Facial expression vs ANI vs vital signs | Postoperative NRS | Postoperative only; ANI performed worst. |

Check the full texts for code or data availability statements before claiming none exists.

## 7. Open datasets for nociception
- **Subramanian S et al.** *Quantitative assessment of the relationship between behavioral and autonomic dynamics during propofol-induced unconsciousness.* PLoS One 2021;16:e0254053. doi:10.1371/journal.pone.0254053. PMID 34379623. EDA and heart rate under propofol in volunteers; the source of the PhysioNet dataset in the routing plan.
- **No open intraoperative dataset with reference NOL (or SPI/ANI) values was found in PubMed.** This confirms the gap OAM-DATA is designed to fill. Martini et al. 2015 state that their raw data are available from the corresponding author; see the nociception index specification.

## 8. Other open or low-cost monitoring work
- **Open-source medical device development.** Baldwin et al. *Building and sustaining open-source medical device projects.* IEEE Trans Biomed Eng 2025;72:3159–73. doi:10.1109/TBME.2025.3563102. PMID 40257876. Review of the regulatory and liability issues; directly relevant to the manufacturer question.
- **Regulatory precedent.** Braune K et al. *Open-source automated insulin delivery: international consensus statement.* Lancet Diabetes Endocrinol 2022;10:58–74. doi:10.1016/S2213-8587(21)00267-9. PMID 34785000. The best-known example of open-source closed-loop medical software in clinical use; useful for the medico-legal discussion with the sponsor and MHRA.
- **HEGduino** low-cost open NIRS. Marrero-García R et al. J Clin Monit Comput 2025;39:459–68. doi:10.1007/s10877-024-01226-2. PMID 39356374. An example of open hardware being evaluated in an anaesthesia journal.
- **Open-source PPG.** Stevens G et al. Sensors 2024;24:3766. doi:10.3390/s24123766. PMID 38931550. Off-the-shelf PPG hardware with open Python processing (NeuroKit) gave HR and RR comparable to approved devices.
- **Low-cost commercial EEG.** Hoymork SC et al. Acta Anaesthesiol Scand 2007;51:210–6. doi:10.1111/j.1399-6576.2006.01213.x. PMID 17330331. The Cerebral State Monitor was marketed as a low-cost BIS alternative, but it was proprietary.
- From v0.1 (web sources, not PubMed-indexed): Caillet et al. veterinary LSTM depth-of-anaesthesia toolbox (Front Med Eng 2024); UPV Valencia student EEG project; Ochoa Gómez et al. OpenBCI EEG during propofol anaesthesia (Universidad de Antioquia); HealthyPi, FreePulse and HeartView 2.0 open patient monitors. None include processed EEG or nociception.

## 8a. Background reading (filed 7 Dec 2026; not yet used in OAM design)
- **Cerebral oximetry.** Tosh W, Patteril M. *Cerebral oximetry.* BJA Educ 2016;16:417-21. doi:10.1093/bjaed/mkw024. A teaching review of near-infrared spectroscopy (Beer-Lambert law, near and far emitter-detector separation, baseline 60-80%, a fall of more than 12% from baseline as a carotid surgery ischaemia threshold). Secondary source with mostly cardiac surgery evidence. Cerebral oximetry is not in any current OAM plan.
- **Case for routine processed EEG.** Berger-Estilita J, Absalom AR, Gelb AW. *Making brain monitoring routine: why processed EEG monitoring should be standard practice.* J Clin Monit Comput 2026;40:965-73. doi:10.1007/s10877-026-01453-9. Open-access opinion commentary. Argues for pattern-based reading of the raw EEG, spectrogram and density spectral array rather than a single proprietary index, and that benefit is likeliest in older, high-risk patients. Declared interests include speaker fees and consulting for Medtronic. Points that may matter later, taken from its text and not checked in the cited papers: BIS can fall after neuromuscular block alone (Schuller et al., Br J Anaesth 2015;115 Suppl 1:i95-103), and commercial burst-suppression ratios underestimate suppression compared with visual analysis (Muhlhofer et al., Br J Anaesth 2017;118:755-61).

## 9. Search method and log (PubMed, 7 Dec 2026)
| Query | Hits | Kept |
|---|---|---|
| nociception monitoring general anesthesia AND (systematic review OR meta-analysis), 2018– | 7 | 6 |
| nociception level index[Title] OR NOL index[Title] OR NOL-guided | 59 (25 screened) | 9 |
| (nociception monitoring[Title] OR nociception monitors[Title]) AND review, 2022– | 11 | 6 |
| nociception (machine learning OR deep learning) general anesthesia, 2017– | 5 | 4 |
| nociception index machine learning photoplethysmography skin conductance | 0 | – |
| nociception (open-source OR publicly available code OR open software) anesthesia | 1 | 0 |
| (open dataset OR public database) nociception (PPG OR electrodermal) anesthesia | 1 | 0 |
| "open source" anesthesia monitor | 25 (20 screened) | 4 |
| openibis OR BIS reimplementation OR BIS reverse engineering | 6 | 3 |
| Related articles to openibis (PMID 35767469) | 100 (first 30 screened) | 1 new |
| VitalDB AND (nociception OR SPI OR analgesia) | 0 | – |
| low-cost electroencephalography depth of anesthesia | 4 | 1 |
| open-source medical devices regulation review, 2018– | 13 (10 screened) | 2 |
| Author/citation lookups: Huiku, Storm, Logier, Ben-Israel, Martini, Connor, Lee, qNOX | – | 10 |

**Limitations:** PubMed only. Engineering venues (IEEE Xplore, arXiv), Embase, conference abstracts, theses and GitHub weren't searched, and that's where open-code projects are most likely to be. Single reviewer; abstracts only for most papers (the Wehrman et al. entry and the three Connor entries in section 1 are from the full texts).

## Suggested next steps
1. Repeat the search in IEEE Xplore, Embase and GitHub/Zenodo (search terms: "nociception index" code, "NOL" reimplementation, "surgical pleth index" python).
2. Check full texts of Abdel Deen 2025 and Choi 2021 for code or data availability.
3. Contact Wehrman et al. (openibis users) and the VitalDB team about collaboration. Ask the Wehrman group whether their EEG epochs, openibis outputs and BIS Vista replay results can be shared, and how they ran the analogue replay.
4. Contact Connor: ask whether ibis/ezibis code, or the agent used in each of his 12 reference patients, can be shared, to explain the TIVA offset found on VitalDB.
5. Adopt the Van Santvliet stepwise validation structure for the open index, and add pacing and skin-tone subgroups to the OAM-DATA analysis plan.
