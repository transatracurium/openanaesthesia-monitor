# OAM Specification §2 — Project Philosophy (v0.2 draft)

19 November 2026 · Alice Humphreys

## 2.1 Purpose and status

This section explains why the OpenAnaesthesia Monitor (OAM) exists and constrains every later requirement: an algorithm, display or data-handling decision that cannot be justified against it does not belong in OAM.

OAM is an open, research-use-only platform for perioperative neurophysiological monitoring: raw EEG, density spectral array (DSA), OpenIBIS, Kugler staging and ECG/HRV now, with the open nociception index and cerebral oximetry to follow. It is not a regulated medical device. Regulated use (UKCA/CE MDR, IEC 60601, IEC 62304) is an aspiration, not a current claim (§2.6).

This v0.2 draft replaces the "Project Philosophy" text of specification v0.1. It keeps the original principles, grounds them in the literature, adds a requirement that transparency be paired with evidence of reliability, and states plainly what OAM does not claim. The operational lifecycle and governance framework remains §2.10.

## 2.2 The black-box problem in perioperative monitoring

Processed-EEG depth indices steer anaesthetic care and anaesthetic research, yet the algorithm behind the most widely used one went undescribed for over twenty years, and when it was recovered it did not work the way the literature said it did [1–3].

### What opacity has already cost

At one US academic centre in 2020, BIS electrodes were used in roughly 22% of main-theatre cases. BIS values are used as management targets, trial endpoints and inputs to closed-loop research [3]. Reverse engineering of an A-2000 monitor then showed that:

- The engine contains no bispectrum calculation on any discernible execution path, contradicting the standard description of the index [3].
- The score is driven mainly by low-gamma power (30–47 Hz and 40–47 Hz), while the spectral displays on newer monitors delineate only bands below 30 Hz, so the clinician cannot see what moves the number [3].
- Gamma overlaps the EMG spectrum, which most likely explains why neuromuscular blockade lowers the score, even in awake volunteers [3].
- The spectral-edge routine contained a bug that returned nonsensical values when the EEG had no power [1].

Clinicians had no means of discovering the first, second or fourth of these. Only the effect of neuromuscular blockade was already a clinical observation; its cause was not.

### Three kinds of opacity

Durán and Jongsma, following Burrell, distinguish opacity from deliberate secrecy, from technical illiteracy, and from the scale and complexity of machine-learning methods [4]. Commercial EEG indices belong to the first kind. The openibis reimplementation approximates the BIS score (r = 0.94 against the native monitor) in 64 lines of readable code [3], which shows that the obstacle was secrecy, not inherent complexity. Secrecy can be removed by publication. Opacity from model complexity cannot, which is why OAM prefers interpretable model classes for any future learned component (§2.4).

### Epistemic, ethical and legal concerns

| Question | What the literature says | OAM response |
|---|---|---|
| Can a clinician justifiably trust an output they cannot survey? | In principle yes, if reliability is shown by verification and validation, robustness analysis, a track record and expert knowledge. Such epistemic trust is necessary but not sufficient to justify acting [4]. | Require reliability evidence as well as openness (PHIL-008). |
| Does transparency solve opacity? | An explanatory layer added to a black box (heatmaps, surrogate models) can itself be opaque [4]. Explanation methods are fallible and must be clinically meaningful [8]. | Prefer algorithms that are transparent by construction over post-hoc explanation (PHIL-011). |
| How can anyone evaluate a secret algorithm? | Mechanism cannot be used to judge it, and development, validation and training-data information is often withheld. Price argues for disclosure of that information, post-market surveillance and evaluation by providers [6]. | Publish specification, validation record and datasets (PHIL-007, PHIL-008). |
| Is explainability required at all? | Validated effectiveness can ground trust, as with medicines whose mechanism is incompletely understood, but only with robust post-market surveillance [7]. | Adopt the pharmacological analogy for OAM's own algorithms: algorithmovigilance (§2.3). |
| What must be disclosed about purpose and behaviour over time? | Design publicity: the values and goals, their translation into code, performance limits, and consistency across retraining and time [5]. | Four-part documentation for every algorithm (§2.4). |
| Who is accountable, and who decides? | Accountability, bias, patient autonomy and trust remain open even when outputs are reliable; the clinician still deliberates [4]. Auditable decision trails support accountability [8]. | Clinician-in-charge design and a stored audit trail (PHIL-003, PHIL-015). |

### OAM's position

Transparency is necessary but not sufficient. It makes an algorithm inspectable, which is what gives validation, criticism and surveillance meaning, so it must be paired with reliability evidence and continuing surveillance. OAM does not claim that every opaque tool is unsafe. Its commitment is narrower and testable: OAM's own outputs never ask the clinician for trust without also providing the means to interrogate them.

## 2.3 Algorithmovigilance

OAM treats the safety of an algorithm as something to be watched for as long as it is in use, in the way pharmacovigilance watches a licensed drug.

Embí, who coined the term, defines algorithmovigilance as the science and practice of evaluating, monitoring, understanding and preventing the adverse effects of algorithms in health care, by analogy with pharmacovigilance [9]. OAM adopts that definition and extends the v0.1 analogy to materiovigilance (devices) and haemovigilance (blood products).

### Why a deterministic algorithm still needs it

Algorithmovigilance is not only for machine learning. OpenIBIS is a fixed, 64-line formula, and it still needs it for four reasons:

- **Validation does not travel.** Good performance in development data does not guarantee the same performance after deployment, in different populations, regimens and workflows [9]. OpenIBIS was reimplemented from EEG of 12 adults (about 36 hours) under customary anaesthesia [3]. Children, the very old and agents with atypical EEG signatures, such as ketamine or dexmedetomidine, are obvious places where an index might not generalise. OAM should test that, not assume it.
- **Defects persist unseen.** A bug sat in a commercial spectral-edge routine in a closed system until it was found by disassembly [1].
- **Software changes move every output.** A new filter, threshold or library version can shift the score without anyone being told.
- **The signal path is part of the algorithm.** OpenIBIS assumes artefact-free EEG at exactly 128 Hz [3]. Montage, amplifier, resampling and artefact handling therefore fall inside algorithmovigilance, not just the formula.

### What it requires of OAM

1. Every output carries the algorithm version, software version and configuration that produced it.
2. Raw signals and intermediate variables are retained, so any output can be recomputed and any incident reconstructed.
3. Performance is reported against stated metrics with limits of agreement, by age band and anaesthetic regimen where data allow. EEG varies with both, so this is OAM's practical form of the bias concern raised in [9].
4. Incidents and anomalies are logged, investigated, and closed with a verified corrective action.
5. Changes trigger reassessment in proportion to their clinical significance.
6. Retired algorithms stay archived and reproducible.

The lifecycle, governance board, risk classes, dataset register and incident process that implement these are specified in §2.10.

## 2.4 Core principles

Six principles follow from §2.2 and §2.3. Each is made testable by a requirement in §2.7.

### 1. Transparency by construction

Every displayed index shall be traceable to an identifiable physiological signal, a documented processing step, a published mathematical transformation and a version-controlled implementation. OAM prefers algorithms that are transparent by construction (what Connor calls a clear box [3], after Feldman and colleagues) to explanations attached to an opaque model afterwards [4].

### 2. Transparency is necessary, not sufficient

Openness makes validation possible. It does not replace it. Every algorithm needs reliability evidence of the kind described in [4]: verification and validation, robustness analysis, a track record, and expert review. In OAM these are the verification and validation stages of §2.10.

### 3. Explainability at the bedside

Each index is shown with what it measures, the quality of the signal behind it, and whether it is currently valid. Contributors are shown too: OpenIBIS exposes the burst-suppression ratio, the sedation and general-anaesthesia components, and the weights that mix them. There are no hidden drivers. A spectral display shall cover the whole range its index uses, which for OpenIBIS means at least 0.5–47 Hz, with the 30–47 Hz band visible [3].

### 4. Design publicity

Every algorithm is documented in four parts, following Ferrario [5]:

| Facet | Question it answers | OAM artefact |
|---|---|---|
| Value | What is the index meant to represent, and for whom? | Concept record (ALG-LC-001) |
| Translation | How is that goal turned into code? | Specification and source (ALG-LC-002, -003) |
| Performance | How well, on what data, with what kinds of error? | Verification and validation records (ALG-LC-004, -005) |
| Consistency | Does it behave the same across versions and over time? | Release notes, regression tests, monitoring (ALG-LC-006 to -008) |

### 5. Reproducibility

A claim arising from OAM that cannot be independently reproduced cannot be verified. Source code, version-pinned dependencies, documented datasets (within consent limits), stored raw signals and validation procedures shall be available to an independent investigator.

### 6. Right to inspect, and human responsibility

Clinicians, researchers and patients have a legitimate interest in how software-derived clinical information is generated. OAM outputs are decision support, never instructions. The clinician remains responsible for interpretation; the algorithm remains accountable to evidence.

## 2.5 Open source as scientific method

OAM is open because, in this field, secrecy has hidden errors and misdescriptions, and openness is how an algorithm becomes checkable by people other than its author.

Open source here is a method for producing trustworthy knowledge, not mainly a cost decision. Assumptions are visible, errors can be found by anyone, improvements can be shared, and knowledge accumulates instead of being re-derived. Burrell, cited in [4], lists open-source alternatives among the responses to opacity that comes from secrecy.

### Open source and free software

Following Lezcano [10], OAM distinguishes two things that are often run together. Open source is a development methodology that depends on a supporting community; the Open Source Initiative was created in 1998 to promote it to industry. Free software is a social movement concerned with users' freedoms, and its goals differ from the OSI's even though the two share a culture. OAM adopts open source as a methodology for producing trustworthy knowledge, and shares the free-software concern that the people who rely on software can inspect and change it.

The two diverge on licensing. A copyleft licence such as GPLv3 requires derivatives to stay open; a permissive licence such as Apache 2.0 lets them be closed. For safety-relevant algorithms a closed derivative is the outcome OAM exists to prevent, so copyleft is the better fit for algorithm code. The choice remains the author's.

### Why not rely on secrecy or on forensic recovery

Connor reached the BIS algorithm by buying a second-hand monitor, extracting its firmware and disassembling it [1]. He argues that reverse engineering a device one owns is legally acceptable, and calls on the manufacturer to publish its code [1, 3]. He also reminds readers that medicine has been here before: obstetric forceps were kept as a trade secret for over a century, whereas Bigelow's 1846 account of ether began as reverse engineering [3]. An open project removes the need for that effort.

OAM builds on published, peer-reviewed descriptions of proprietary algorithms and on independent models. It does not copy proprietary code.

### What OAM opens

- Source code and algorithm specifications.
- Hardware designs.
- Validation methods, results and test procedures.
- De-identified datasets, where consent and privacy allow.

Exceptions for legal, ethical, regulatory, security or patient-privacy reasons are permitted, and each is recorded with its reason in the dataset register (§2.10.7).

The v0.1 licensing goal is CERN-OHL-S for hardware and GPLv3 or Apache 2.0 for software. Code derived from a third-party implementation carries that implementation's terms. OAM's OpenIBIS port was written from the listing published in [3]. The public implementation at [11] states that it is MIT-licensed and credits [3] as its source. MIT is compatible with either software licence above, provided its notice is kept, but the licence file and the chain of rights back to the published listing have not been independently confirmed.

### Openness is a precondition, not a guarantee

Code nobody reads is not scrutiny. OAM therefore commits to make scrutiny easy and to act on it: a public issue tracker, written instructions for reproducing every published result, a route for reporting algorithm incidents (§2.10.8), and published responses. Documentation is written in clinical as well as engineering language, because clinicians need practice at judging algorithmic outputs and explanations, not only access to them [8].

*Source note: [10] was read from excerpts of the slides returned by search. The full deck could not be retrieved, so it is used here only for the distinction between open source and free software.*

## 2.6 What OAM does not claim

OAM claims transparency and a method. It does not claim clinical equivalence to any commercial monitor, or safety.

- **OpenIBIS is not BIS.** It approximates the A-2000 score. Against the native monitor the published agreement is r = 0.94 and a Bland-Altman difference of 2.62 ± 12.0, over about 260,000 paired values from 12 patients, with 96.9% of values inside the matching clinical band [3]. It assumes artefact-free EEG at 128 Hz and has no artefact rejection of its own. As of 19 November 2026, OAM's Python port has been compared with a line-by-line port of the published listing, not with the author's own output or with real BIS values.
- **A transparent index is not thereby a better index.** OAM makes OpenIBIS inspectable. Whether BIS-like indices improve patient outcomes is a separate question that this project does not answer.
- **Research use only.** OAM is not a regulated medical device. The OpenBCI Cyton used in Alpha-1 is a non-medical research board and must not be connected to patients outside an approved research and ethics framework.
- **The open nociception index is exploratory and is not a copy of any commercial nociception monitor.** It may be trained as a surrogate against output from the commercial NOL monitor, so it is only as valid as that reference and may inherit its errors (PHIL-016). No open nociception index value is shown to clinicians until it has a documented validation record.
- **Algorithmovigilance is a commitment, not yet an assurance.** The governance board, dataset register and incident process in §2.10 describe what OAM intends to operate. Until they are constituted and running, OAM shall not describe its algorithms as governed.
- **Not everything on the screen will be open.** Where OAM displays a value from a third-party module, for example a commercial cerebral oximeter, that value is opaque. It is labelled as third-party and sits outside these guarantees (PHIL-010).

*Decision recorded: the author is content for the open nociception index to be trained against commercial NOL output (19 November 2026). The device's licence and terms of use for recording that output, and ethics approval for the recordings, still need to be confirmed (PHIL-016).*

## 2.7 Normative requirements

Sixteen requirements make the principles checkable. "Algorithm" includes any derived index, classifier or model displayed or exported by OAM.

| ID | Requirement | Basis | Verification |
|---|---|---|---|
| PHIL-001 | Every displayed index shall be traceable to a signal, a documented processing step, a published transformation and a versioned implementation. | §2.4 (1) | Traceability review |
| PHIL-002 | Intermediate variables (for OpenIBIS: BSR, component values, scores, weights) shall be viewable beside the index and stored with it. | §2.4 (3) | Inspection, test |
| PHIL-003 | Raw signals behind any stored output shall be retained so the output can be recomputed offline. | §2.3, §2.4 (5) | Reproduction test |
| PHIL-004 | Each stored output shall identify the algorithm version, software version and configuration (including montage and thresholds). | §2.3 | Inspection |
| PHIL-005 | Each index shall be shown with its signal-quality and validity status. Invalid values shall be marked, not hidden or silently replaced. | §2.4 (3) | Demonstration |
| PHIL-006 | A spectral display shall cover the full range its index uses (OpenIBIS: at least 0.5–47 Hz), with the 30–47 Hz band visible. | §2.2, §2.4 (3) | Inspection |
| PHIL-007 | Each algorithm shall have public documentation in the four parts value, translation, performance and consistency. | §2.4 (4) | Document review |
| PHIL-008 | Before it is shown in any clinician-facing display, each algorithm shall have a validation record stating the data used, populations and drug states excluded, agreement metrics with limits of agreement, and known failure modes. | §2.2, §2.4 (2) | Governance review |
| PHIL-009 | A reimplementation of a proprietary algorithm shall be labelled an approximation, cite its reference and published agreement, and shall not use the proprietary product name. | §2.6 | Inspection |
| PHIL-010 | Values from third-party or opaque modules shall be labelled as such and visually distinct from OAM-derived values. | §2.6 | Inspection |
| PHIL-011 | Interpretable model classes shall be preferred. Any learned model shall disclose training data, version, subgroup performance and per-feature contributions (see §2.10.10). | §2.2 | Governance review |
| PHIL-012 | Algorithm-related incidents shall be logged and investigated, and a public route for reporting them shall exist (see §2.10.8). | §2.3 | Process audit |
| PHIL-013 | Released algorithm versions shall remain archived and reproducible. | §2.3, §2.4 (5) | Reproduction test |
| PHIL-014 | Research-use-only status shall be displayed and written into every exported recording. | §2.6 | Inspection |
| PHIL-015 | Outputs shall be presented as decision support. No OAM output shall trigger autonomous action unless the algorithm has been classified and governed as closed-loop (class D, §2.10.5). | §2.4 (6) | Design review |
| PHIL-016 | A model trained against a proprietary device's output shall state the reference device and the conditions and permission under which that output was recorded, and shall be validated against independent clinical events as well as against the reference. | §2.6 | Governance review |

## 2.8 Long-term vision

OAM aims to show that a monitoring algorithm can earn trust the way a medicine does: through published methods, independent replication and surveillance after release, with openness making each of those possible. If it succeeds, algorithmovigilance becomes a routine part of perioperative monitoring, clinicians can see and question what drives each number, and algorithm development is led by the people who use the outputs. If it fails, it should fail visibly, with its validation records and incident logs showing where.

## References

1. Connor CW. A forensic disassembly of the BIS monitor. Anesth Analg 2020;131:1923–33.
2. Connor CW. Emulation of the BIS engine. J Clin Monit Comput 2022;36:483–92. [doi:10.1007/s10877-021-00676-2](https://doi.org/10.1007/s10877-021-00676-2)
3. Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855–64. [doi:10.1213/ANE.0000000000006119](https://doi.org/10.1213/ANE.0000000000006119)
4. Durán JM, Jongsma KR. Who is afraid of black box algorithms? On the epistemological and ethical basis of trust in medical AI. J Med Ethics 2021;47:329–35. [doi:10.1136/medethics-2020-106820](https://doi.org/10.1136/medethics-2020-106820)
5. Ferrario A. Design publicity of black box algorithms: a support to the epistemic and ethical justifications of medical AI systems. J Med Ethics 2022;48:492–4. [doi:10.1136/medethics-2021-107482](https://doi.org/10.1136/medethics-2021-107482)
6. Price WN II. Regulating black-box medicine. Michigan Law Review 2017;116:421. [doi:10.36644/mlr.116.3.regulating](https://doi.org/10.36644/mlr.116.3.regulating)
7. Raposo VL. The fifty shades of black: about black box AI and explainability in healthcare. Medical Law Review 2025;33:1–22. [doi:10.1093/medlaw/fwaf005](https://doi.org/10.1093/medlaw/fwaf005)
8. Marchi G. Decoding the "black-box": explainable artificial intelligence towards trustworthy advancement in respiratory medicine. Breathe 2026;22:250318. [doi:10.1183/20734735.0318-2025](https://doi.org/10.1183/20734735.0318-2025)
9. Embí PJ. Algorithmovigilance: advancing methods to analyze and monitor artificial intelligence-driven health care for effectiveness and equity. JAMA Netw Open 2021;4(4):e214622. Definition and context: [Regenstrief Institute summary](https://www.regenstrief.org/article/embi-eliminating-ai-bias-algorithmovigilance/).
10. Lezcano D. Philosophy of open source (session SFO17-TR01). Linaro Connect San Francisco, 25–29 September 2017. [Slides](https://www.slideshare.net/slideshow/philosophy-of-open-source-sfo17-tr01/79886024)
11. openibis: Python and MATLAB implementation for the monitoring of depth of anesthesia (software repository, MIT licence per its README). [github.com/galadriana/openibis](https://github.com/galadriana/openibis)

Cited through the sources above, not read directly: Burrell J, on three kinds of opacity (via [4]); Feldman JM, Kuck K, Hemmerling T. Black box, gray box, clear box? How well must we understand monitoring devices? Anesth Analg 2021;132:1777–80 (via [3]).
