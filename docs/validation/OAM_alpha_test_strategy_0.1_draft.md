# OAM alpha prototype: test and validation strategy

**Version 0.1, draft for review. Research use only. Not a medical device.**
Licence: CC BY-SA 4.0. Author: drafted with Claude for Alice Humphreys, 20 November 2026. Revised 7 December 2026: added section 7.4a (event-anchored summary and prediction probability) and references. The delivered PDF predates this revision.

This document proposes how the alpha prototype (OpenBCI Cyton or Ganglion, Raspberry Pi CM5, OAM software with OpenIBIS-R) is to be tested, in what order, and what a comparison with a commercial BIS monitor can and cannot show. Numbers marked **proposed** are starting points to be agreed, not findings. Nothing here has been run on hardware yet.

## 1. What "validation" means at alpha

Three different questions are easy to blur:

| Question | Name | Answer comes from |
|---|---|---|
| Does the software do what its specification says? | Verification | Tests against the specification and the literal transcription of Connor's listing |
| Does the hardware deliver the signal it should? | Hardware verification | Bench tests with known inputs |
| Does OAM's index behave like a commercial BIS monitor's, and is it useful? | Validation (comparative) | Recordings in people, against a commercial monitor |

At alpha, the comparison can support a statement such as "OpenIBIS-R agrees with monitor X within limits Y under conditions Z". It cannot support a claim that OAM is equivalent to BIS, safe for clinical use, or a medical device. Every report from these tests must say so.

**An important limit on any comparison.** Two commercial BIS monitors on the same patient do not agree closely. In one published study of two BISxp monitors recording simultaneously, there was no bias but the 95% limits of agreement were about -18 to +17 index points, and the two monitors suggested conflicting management 10.7% of the time (Anesthesiology 2006, https://boris.unibe.ch/20436). Acceptance criteria must therefore be set against this benchmark and not against perfect agreement.

## 2. Test levels

| Level | Name | Needs | Status |
|---|---|---|---|
| L0 | Software verification | A computer | Mostly done: 39 automated tests; literal-reference equivalence; chunk-size invariance |
| L1 | Hardware bring-up and bench tests | Cyton or Ganglion, CM5, signal source | Not started |
| L2 | End-to-end hardware-in-the-loop (phantom) | L1 plus a way to play EEG into the amplifier | Not started |
| L3 | Self-recording, physiological sanity | You, electrodes | Not started |
| L4 | Comparative validation against a commercial BIS monitor | Commercial monitor, ethics approval | Not started |

Do not start a level until the one before it passes, since a failure higher up is then hard to interpret.

## 3. L0: software verification (extend what exists)

Already in place: equivalence between the streaming engine and the literal reference; chunk-size invariance; state ordering; flat-signal behaviour; packet-loss handling; display and replay data layers.

To add:
- **Golden-file test**: one fixed synthetic recording and its expected output stored in the repository, so any future change that alters a value fails visibly.
- **Resolve the three unverified OpenIBIS points** noted in THIRD_PARTY.md (trimmed-mean rounding, segment offset, the constants) by checking the paper's listing.
- **Known gaps to list in the report**: Cyton-style gap filling is off for the Ganglion; the interactive windows have not run on a real display; the EDF reader is tested only on a hand-built file.

## 4. L1: hardware bring-up and bench tests

Each test records the software version (git commit), hardware serial or description, date, and the raw result, in the repository's validation record template.

| ID | Test | Method | Proposed pass criterion |
|---|---|---|---|
| H-01 | Input noise floor | Short the inputs (per OpenBCI's instructions for the board), record 10 minutes, compute RMS in 0.5 to 50 Hz | Report the value. Compare with the manufacturer's figure and with the BISx module's published noise of under 0.3 microvolts RMS (0.25 to 50 Hz). A higher value is acceptable only if its effect on the 5 microvolt suppression test and the 30 to 47 Hz band is assessed (section 7). |
| H-02 | Gain and frequency response | Feed a sine of known microvolt-level amplitude (a function generator through a precision attenuator, with a common ground) at about 1, 5, 10, 20, 40 Hz | Amplitude within a tolerance to be agreed (proposed 5%) across 1 to 40 Hz; report the roll-off below 1 Hz (the Ganglion has a built-in high-pass at 0.3 Hz) |
| H-03 | Mains rejection | Feed a common-mode 50 Hz signal, then record in the real room | Report 50 Hz power relative to the EEG band |
| H-04 | Sampling rate accuracy and drift | Record 4 hours; compare sample count with a trusted clock | Drift to be reported in ppm; must be small enough that DSA, epoch timing and comparison alignment are unaffected over a case (proposed: under 50 ppm, about 0.2 s per 4 hours) |
| H-05 | Packet loss | Record 1 hour at 1 m, 3 m, through a wall; count lost samples | Cyton: report loss rate and verify every loss is flagged invalid. Ganglion: loss is not detected by the software at present, so use BrainFlow timestamps to count it independently and report the result |
| H-06 | Event marker timing | Send a marker at the same time as a step in the input signal | Report offset and jitter; needed to align with the commercial monitor |
| H-07 | Soak test | 8 hours continuous | No crash; recording complete and readable; CM5 temperature within limits |
| H-08 | Power loss and restart | Pull power mid-recording; fill the disk; unplug the dongle | Recorded data readable up to the loss; failures logged; no silent corruption |
| H-09 | Clipping | Inject signals above 500 microvolts and into the EDF limit of plus or minus 3276.7 microvolts | Artefact handling as specified; EDF clipping documented |
| H-10 | Battery runtime | Run to flat | Report hours; alert before failure is not yet implemented |

**Electrical safety.** The design keeps the patient-connected part battery-powered with a radio link, so no mains-powered cable is attached to the electrodes. Before any use on a person, ask your clinical engineering or medical physics department to review the setup and the battery charging arrangements. This strategy does not replace that review.

## 5. L2: end-to-end hardware-in-the-loop (phantom) test

Purpose: show that a known EEG passed through the real amplifier and software produces the index the software would give for the original file.

Method:
1. Take a recording or synthetic signal with a known OpenIBIS-R output when processed offline.
2. Play it into the amplifier input through an arrangement that reduces the amplitude to the microvolt range (a DAC or audio output with a calibrated attenuator network), with a stable common ground.
3. Record with OAM and compare the live output with the offline output for the same file.

Pass criterion (proposed): difference small enough to be explained by the measured gain and frequency response from H-02 (re-process the original file through that transfer function and the outputs should then match closely). Any residual is investigated before L4.

Also include signals that exercise the unusual paths: burst suppression, K-complex-like waves, high-amplitude artefact, and packet loss.

## 6. L3: self-recording, physiological sanity

You only, healthy, battery-powered, with ethics and governance sign-off as required locally. Checks: eyes open and closed (alpha), blinks, jaw clench (30 to 47 Hz band and the index respond), hyperventilation, relaxation. Pass criteria are qualitative: the response goes in the expected direction and OAM flags artefact rather than reporting it silently. This level also tests the dashboard and replay viewer on a real display.

## 7. L4: comparison with a commercial BIS monitor

### 7.1 Find out what the monitor can export

This decides the design. The monitor model and software version must be recorded for every comparison, since different generations of the BIS engine exist and the commercial algorithm may include steps that OpenIBIS-R does not.

- **A-2000-type monitors**: Connor's published example code says their only output is a low-bandwidth RS-232 port, so raw EEG is not available from them (https://pmc.ncbi.nlm.nih.gov/articles/PMC8449791/table/T3).
- **BIS VISTA**: the same source describes a USB export of the study data, including a table of processed variables (BIS, EMG, SEF and others) and two-channel raw EEG as 16-bit values with a scale factor given there.
- **BISx and BIS Complete modules**: the manufacturer lists processed variables once per second and EEG waveforms to the host. The BISx also includes processing that suppresses electrocautery and muscle interference, which OpenIBIS-R does not have. Expect differences when muscle activity is present.
- **Check yourself**: the file layout above comes from one published example. Confirm it against a real export from your monitor before building an importer.

### 7.2 Three designs, from cheapest to hardest

**Design A: same signal, offline replay (do this first).**
Record a session on the commercial monitor, export its raw EEG and its BIS values, run OpenIBIS-R offline on that exact EEG, and compare the two index series. Because both algorithms see identical samples, any difference comes from the algorithm and its settings, not from electrodes, montage or hardware. This is also the most informative test of whether OpenIBIS-R reproduces the commercial engine. No OAM hardware touches a patient. It still needs ethics and information-governance approval if the recordings come from patients, and the data must be pseudonymised.

**Design B: simultaneous recording with separate electrodes.**
The commercial sensor and OAM electrodes are applied at the same time, at different positions because they cannot occupy the same place. Position and hemisphere effects will then be mixed with algorithm and hardware differences. To manage that:
- put the OAM electrodes as close as practicable to the commercial sensor's montage, on the opposite side of the forehead;
- counterbalance the side across participants;
- where possible include a second commercial sensor on the OAM side, so that position effects can be separated from algorithm differences, and so that the benchmark in section 1 can be estimated in your own data.

**Design C: one electrode set feeding both amplifiers.**
Not recommended. Connecting two amplifiers to one set of electrodes changes the patient's leakage-current path and needs formal electrical safety assessment. Do not attempt it without clinical engineering approval.

Recommended order: A, then L3, then B in healthy volunteers or sedation, then B in anaesthetised patients only if the regulatory route in section 9 is open.

### 7.3 Time alignment

The monitors have separate clocks and different smoothing. Align by:
- a marker both systems can see (a deliberate large artefact such as a jaw clench or a stimulus at the start and end of each run);
- cross-correlation of the two index series to estimate lag, reported separately from agreement;
- recording the commercial monitor's smoothing-rate setting (the BIS monitors have a configurable smoothing rate), and either matching it or smoothing OpenIBIS-R equivalently.

### 7.4 Outcome measures (to be pre-specified before any data are collected)

1. **Agreement**: Bland-Altman bias and 95% limits of agreement with confidence intervals. Samples within a person are strongly autocorrelated, so use methods for repeated measures, with the participant as the unit, and not a single pooled analysis (reporting standards: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7278016/).
2. **Category agreement**: how often both fall in the same clinical band (proposed: below 40, 40 to 60, 60 to 80, above 80), as a confusion matrix and weighted kappa.
3. **Transitions**: agreement in the direction and timing of changes at induction, key events and emergence, such as the time each series crosses 60.
4. **Burst suppression**: suppression ratio against the commercial monitor's SR.
5. **Artefact behaviour**: index and validity flags during muscle activity, electrocautery (if applicable), poor contact and packet loss.
6. **Benchmark**: the same statistics for two commercial sensors or monitors, where Design B includes them, as the realistic best case.

Statistician input is needed for the sample size, which is deliberately not fixed here.

#### 7.4a Event-anchored summary and prediction probability (added 7 Dec 2026)

These two methods come from Wehrman et al. (Br J Anaesth 2025;134:727-35), who applied them to openibis on volunteer sedation data. They suit any study where a participant's state is known at defined moments (loss of responsiveness, a response to command, a stimulus, an awakening). They do not replace the continuous agreement analysis in item 1.

**Epoch summary: the last 20 seconds.** Wehrman et al. took one index value per epoch, the mean of the final 20 s before the state was assessed, citing earlier work (Casey et al., Br J Anaesth 2024;132:300-11) that this window related most strongly to the participant's state on waking.
- For OAM, the index is produced every 0.5 s, so this is the mean of the last 40 values before the event time.
- Pre-specify the window (20 s, with 10 s and 30 s as sensitivity analyses), what counts as the event time, and what happens when the window holds invalid or artefact-flagged epochs. Proposed: exclude the epoch from that summary, report how many were excluded, and never fill.
- The index already smooths its spectral components over about 30 s, so a short epoch starts from a warm-up that is not comparable with the later part. Check how the OpenIBIS-R engine handles the start of a segment before choosing the minimum epoch length. Wehrman et al. used 110 s and 5 to 7 min epochs.
- Apply the same window to the commercial BIS series so both are summarised identically.

**Prediction probability (Pk).** Pk (Smith, Dutton and Smith, Anesthesiology 1996;84:38-51) measures how well an indicator ranks ordered states. Take two observations from different states; Pk is the probability that the indicator orders them correctly, with ties given partial credit. It runs from 0.5 (chance) to 1.0 (perfect). Wehrman et al. computed it per participant, only for the pairs of states each participant had, then compared the participants' values with 0.5 using Holm-corrected tests.
- Use for: (a) how well OpenIBIS-R and the commercial index each separate known states in volunteer or sedation sessions; (b) how well OpenIBIS-R predicts the commercial monitor's clinical band (item 2) when the band is treated as the ordered state.
- Pre-specify the direction convention (lower index means deeper), the states and their order, and the handling of ties. Check the tie rule against Smith 1996 and against a hand calculation on a small example before relying on any package. The package they used, pk4adi, has not been checked here (see `THIRD_PARTY.md`).
- Report Pk for the commercial index alongside OpenIBIS-R. Pk for either alone says little.
- Pk and the Bland-Altman analysis answer different questions: Pk is about ranking states, Bland-Altman about agreement in index units.

**Context for expectations.** Wehrman et al. found openibis and a BIS Vista analogue replay moderately correlated (r = 0.675). They suggest the replay method may account for some of the difference. Treat that as one data point from a different study design, not as our acceptance criterion, and do not describe it as agreement or disagreement of the algorithms. They also report a large overlap between index values in different conscious states for BIS-type indices, which limits what any agreement study can show about states.

An analogue replay (playing recorded EEG into the commercial monitor through a digital-to-analogue converter) is a possible variant of Design A when raw EEG cannot be exported, and could reuse the phantom set-up in section 5. Whether it is practical with the available monitor is untested.

### 7.5 Acceptance criteria

Proposed principle: agreement of OpenIBIS-R with the commercial monitor, under Design A, should be at least as good as the commercial-to-commercial benchmark in section 1, with no systematic bias that varies with index level. Under Design B the limit should be relaxed by the benchmark spread of positional differences measured in the same study. Write the numeric criteria into the protocol before data collection, along with what happens if they are not met (investigate, change the algorithm under the lifecycle's change control, repeat on new data, never tune on the test data).

### 7.6 Noise and OpenIBIS-R thresholds (links H-01 to L4)

OpenIBIS-R treats a segment that stays within about plus or minus 5 microvolts as suppressed, and relies on the 30 to 47 Hz band. If the measured amplifier noise from H-01 is not small compared with those values, agreement at deep levels of anaesthesia may differ because of noise, not the algorithm. Before L4, add a test that adds noise of the measured level to a clean recording and shows how much the index changes.

## 8. Data, traceability and change control

- **One software version per study.** Tag the repository (for example `val-2026-01`) and record the commit in every result file. If the software changes, re-run the affected tests.
- **Keep the raw data** (EDF or NPY plus the database) and a checksum of each file. The EDF file clips beyond plus or minus 3276.7 microvolts; note this in the report.
- **Never tune on test data.** If thresholds or constants are adjusted after a comparison, record it as a change under the algorithmovigilance lifecycle (ALG-LC) and test on fresh data.
- **Use the repository's templates** for the algorithm incident and validation record, and record unexpected behaviour as incidents, not as footnotes.
- **Pseudonymise** all participant data; keep the key separate; follow your trust's information-governance rules.

## 9. Ethics and regulatory route (to confirm locally)

This section lists questions to put to the right people. It is not advice.

- **Research ethics approval** is needed before recording anyone, and for the commercial-monitor data if it is from patients.
- **MHRA.** The MHRA states that notification of a clinical investigation is not needed for devices already UKCA, CE or CE UKNI marked for the purpose being investigated. OAM carries no such marking, so a study that applies OAM to patients is likely to need notification and a decision (their guidance describes an assessment of up to 60 days, started through IRAS). Confirm with your research and development office or sponsor, or request a regulatory advice meeting from the MHRA. Sources: https://gov.uk/notify-mhra-about-a-clinical-investigation-for-a-medical-device and https://www.gov.uk/government/publications/clinical-investigations-investigators-responsibilities/guidance-for-clincal-investigators.
- **Design A with retrospective or routine monitor data** may sit on a different route; ask the research office.
- **Defence setting.** If military personnel, premises or funding are involved, ask the relevant defence research ethics office whether a separate approval applies.
- **During patient studies:** OAM must not influence care. Its display should be hidden from the clinical team or clearly marked as not for clinical use; the commercial monitor remains the clinical standard.
- **Sponsor and insurance** for any study with people other than yourself.

## 10. Proposed sequence

1. Confirm the commercial monitor, its software version and its export capability (section 7.1).
2. L1 bench tests H-01 to H-10 when the hardware arrives.
3. L2 phantom test.
4. L3 self-recording, with the dashboard and replay viewer checked on a real screen.
5. Write and submit the ethics and regulatory documents while L1 to L3 are under way, since approvals take time.
6. L4 Design A as soon as data are available, then Design B.

## 11. Tools that would help (not yet written)

- A self-test command that runs the noise, drift, packet-loss and marker-timing checks and writes a standard report.
- A comparison tool that imports a commercial export, aligns it, and produces the Bland-Altman, category and transition outputs above. *(10 Dec 2026: partly written for VitalDB as `oam/vitaldb_compare.py`, with the statistics in `oam/agreement.py`; transition outputs and a BIS Vista importer are not written. See `vitaldb_exploratory_run.md`.)*
- A noise-injection test (section 7.6).
- Event-anchored summary and Pk functions for the comparison tool (section 7.4a), tested against hand-worked examples. *(10 Dec 2026: Pk written and tested in `oam/agreement.py`; the event-anchored 20 s summary is not written.)*

## 12. Open questions

1. Which commercial monitor and software version will you use, and does it export raw EEG?
2. Which participants or patients are in scope, and who sponsors the study?
3. Will the Cyton be the board used for L4? (The Ganglion's noise floor and lack of packet-loss detection make it a poor choice for comparison.)
4. Who in your organisation can review the electrical setup and advise on the regulatory route?

## References

- Intrapatient reproducibility of the BISxp monitor (Anesthesiology 2006): https://boris.unibe.ch/20436
- Bland-Altman reporting standards: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7278016/
- Connor's example code for reading BIS VISTA USB data: https://pmc.ncbi.nlm.nih.gov/articles/PMC8449791/table/T3
- Wehrman JJ et al. The relationship of bispectral index values to conscious state: an analysis of two volunteer cohort studies. Br J Anaesth 2025;134:727-35. doi:10.1016/j.bja.2024.09.032
- Smith WD, Dutton RC, Smith NT. Measuring the performance of anesthetic depth indicators. Anesthesiology 1996;84:38-51
- Casey CP et al. Evaluation of putative signatures of consciousness using specific definitions of responsiveness, connectedness, and consciousness. Br J Anaesth 2024;132:300-11 (cited by Wehrman et al. for the 20 s window; not read here)
- Medtronic BISx specifications (noise figure, update rate): https://www.medtronic.com/covidien/en-gb/products/oem-monitoring-solutions/bis-brain-monitoring/bis-loc-2-channel-oem-module.html
- MHRA clinical investigation notification: https://gov.uk/notify-mhra-about-a-clinical-investigation-for-a-medical-device
