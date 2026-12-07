# 2.10 Algorithmovigilance Lifecycle and Governance

## 2.10.1 Purpose

The OpenAnaesthesia Monitor (OAM) project shall establish a formal algorithmovigilance framework governing the design, development, validation, deployment, monitoring, modification and retirement of all software algorithms incorporated within the OAM ecosystem. This framework extends the project's commitment to transparency, explainability, reproducibility and clinician governance.

Algorithmovigilance shall be considered a continuous lifecycle activity and not a one-time validation exercise.

## 2.10.2 Scope

This framework shall apply to all computational components of OAM, including but not limited to:

- OpenIBIS-R

- Open nociception index

- Kugler classification

- Cerebral oximetry algorithms

- Signal quality metrics

- Artefact detection systems

- Machine learning models

- Future artificial intelligence modules

The framework shall apply equally to research and future clinical implementations.

# 2.10.3 Algorithm Lifecycle

All OAM algorithms shall progress through the following lifecycle stages.

Concept → Specification → Development → Verification → Validation → Deployment → Monitoring → Revision → Retirement

*(The lifecycle is shown as a flow diagram in the Word original; it is rendered here as a single line.)*

No algorithm shall bypass any lifecycle stage.

## ALG-LC-001

Concept Stage

Each proposed algorithm shall have a documented clinical rationale.

Documentation shall include:

- intended purpose;

- physiological basis;

- expected benefits;

- known limitations;

- potential hazards.

## ALG-LC-002

Specification Stage

A formal specification shall be produced before implementation.

The specification shall include:

- mathematical description;

- required inputs;

- expected outputs;

- assumptions;

- operating limits;

- performance targets.

Examples include:

- OpenIBIS-R mathematical specification;

- Open nociception index feature specification.

## ALG-LC-003

Development Stage

All algorithm development shall occur within version-controlled repositories.

Development artefacts shall include:

- source code;

- documentation;

- test suites;

- change history.

Configuration management shall comply with the OAM configuration management process.

## ALG-LC-004

Verification Stage

Each algorithm shall undergo technical verification.

Verification activities may include:

- unit testing;

- integration testing;

- synthetic signal testing;

- stress testing.

Verification evidence shall be retained.

## ALG-LC-005

Validation Stage

Algorithms shall undergo clinical and physiological validation.

Validation methods may include:

- public datasets;

- simulator datasets;

- volunteer studies;

- observational clinical studies.

Validation shall evaluate:

- accuracy;

- robustness;

- reproducibility;

- generalisability.

## ALG-LC-006

Deployment Stage

Only validated algorithms may be deployed into production releases.

Released algorithms shall have:

- version number;

- release date;

- validation record;

- known limitations.

## ALG-LC-007

Monitoring Stage

Algorithm performance shall be continuously monitored following deployment.

Monitoring activities shall include:

- bug reporting;

- performance assessment;

- incident investigation;

- user feedback review.

## ALG-LC-008

Revision Stage

Algorithm modifications shall trigger reassessment.

The extent of reassessment shall be proportional to:

- algorithm complexity;

- clinical significance;

- magnitude of change.

## ALG-LC-009

Retirement Stage

Algorithms may be retired when:

- superseded;

- unsafe;

- unsupported;

- scientifically invalidated.

Retired algorithms shall remain archived and traceable.

# 2.10.4 Governance Structure

## Principle

Clinical governance of algorithms shall be performed by a multidisciplinary body rather than by software developers alone.

## OAM Algorithm Governance Board

The project shall establish an Algorithm Governance Board (AGB).

The AGB should include representation from:

- anaesthesia;

- intensive care;

- neurophysiology;

- biomedical engineering;

- software engineering;

- data science;

- patient safety.

## Responsibilities

The AGB shall:

- approve new algorithms;

- review validation evidence;

- assess algorithmic risks;

- approve major releases;

- review safety incidents;

- oversee algorithm retirement.

# 2.10.5 Algorithm Classification

Algorithms shall be assigned a risk classification.

| Class | Description                       |
|-------|-----------------------------------|
| A     | Informational only                |
| B     | Clinical decision support         |
| C     | High-impact decision support      |
| D     | Autonomous or closed-loop control |

Examples:

| Algorithm                          | Class |
|------------------------------------|-------|
| Signal Quality                     | A     |
| Kugler Classification              | B     |
| OpenIBIS-R                         | B     |
| Open nociception index             | B     |
| Future Closed-Loop TIVA Controller | D     |

# 2.10.6 Transparency Requirements

## ALG-TR-001

All algorithms shall have publicly available documentation.

## ALG-TR-002

The mathematical basis of every algorithm shall be documented.

## ALG-TR-003

The software implementation shall be version controlled.

## ALG-TR-004

Released algorithm versions shall remain reproducible.

## ALG-TR-005

Algorithm provenance shall be traceable from:

- specification;

- implementation;

- validation;

- deployment.

# 2.10.7 Dataset Governance

Datasets used for development or validation shall be documented.

Documentation shall include:

- source;

- inclusion criteria;

- exclusion criteria;

- preprocessing steps;

- limitations.

## Dataset Register

A maintained dataset register shall exist for:

- PhysioNet datasets;

- TUH EEG datasets;

- volunteer studies;

- clinical studies.

This aligns with the validation strategy already defined for OAM.

# 2.10.8 Incident Reporting

Algorithm-related incidents shall be documented.

Examples include:

- incorrect OpenIBIS outputs;

- false open nociception index alerts;

- cerebral oximetry failures;

- unexpected classifier behaviour.

Each incident shall undergo:

1.  investigation;

2.  root cause analysis;

3.  corrective action;

4.  verification of resolution.

# 2.10.9 Performance Metrics

Each algorithm shall maintain defined performance metrics.

Examples:

### OpenIBIS-R

- update latency;

- reproducibility;

- artefact sensitivity;

- signal quality tolerance.

### Open nociception index

- event detection rate;

- false-positive rate;

- false-negative rate.

### Cerebral Oximetry

- measurement stability;

- sensor robustness;

- dropout rate.

# 2.10.10 Future AI Governance

Machine-learning or AI models incorporated into OAM shall satisfy additional requirements:

- training dataset disclosure;

- model version traceability;

- performance reporting;

- bias assessment;

- external validation;

- human oversight.

No AI model shall be deployed without documented validation and governance approval.

# 2.10.11 Success Criteria

The algorithmovigilance programme shall be considered effective when:

1.  Every deployed algorithm is traceable to a formal specification.

2.  Every algorithm has documented validation evidence.

3.  Every algorithm change is version controlled.

4.  Safety incidents are reviewable and reproducible.

5.  Clinicians can understand how algorithmic outputs are generated.

6.  Independent investigators can reproduce published results.

## Design Intent

The OAM project shall treat algorithmovigilance as a first-class safety discipline equivalent in importance to:

- software quality assurance;

- electrical safety;

- risk management;

- clinical governance.

The long-term objective is to demonstrate that transparent, auditable and clinician-governed algorithms can provide a viable alternative to opaque black-box monitoring systems while maintaining scientific rigour and patient safety.
