# OpenAnaesthesia Monitor (OAM)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25870205.svg)](https://doi.org/10.5281/zenodo.25870205)

An open, inspectable platform for neurophysiological monitoring in anaesthesia and critical care. Every number on the screen should be traceable to a signal, a documented processing step, a published method and a versioned implementation, and every algorithm is governed through a documented lifecycle (algorithmovigilance).

> **Research software. Not a medical device.** OAM has no regulatory approval and must not be used to guide patient care. Nothing it displays, including OpenIBIS-R and the depth stage, is evidence that a patient is unconscious. The OpenBCI Cyton board used for acquisition is a non-medical research board; do not connect it to a person outside an approved research and ethics framework.

**Status: pre-alpha (v0.2.0-alpha1).** The acquisition engine works end to end on synthetic data. OpenIBIS-R, OpenBSR and the depth-stage work have been checked exploratorily against real recordings (VitalDB, with its recorded BIS, and public sleep databases), and OpenIBIS-R agrees with the original author's own outputs within ±1 point 99.8% of the time once timestamps are aligned (31 Dec 2026). But **no module is validated, and there is no depth-of-anaesthesia output fit for clinical display** (status as of 1 Jan 2027; see [What exists today](#what-exists-today)). The acquisition hardware path is untested on a person. See [Verification status](#verification-status).

## Why

Commercial depth-of-anaesthesia and nociception monitors are black boxes. Connor's work on the BIS algorithm showed that this has real costs: undocumented behaviour, a bug in a spectral-edge routine, and a score driven by frequency bands the display never shows. OAM aims to show that trust in a clinical algorithm can be earned through openness, replication and surveillance after release, and not through secrecy. The project's principles are in the [specification](docs/spec/OAM_specification_0.1.md) and the [governance framework](docs/governance/OAM_algorithmovigilance_lifecycle_governance_0.1.md).

Openness is necessary here but not sufficient: a transparent algorithm still needs evidence that it works. The aim is to supply both.

## What exists today

| Module | State |
|---|---|
| Acquisition (BrainFlow, Cyton) with packet-loss gap filling, 128 Hz resampling, montage | Written. Tested on synthetic data only; the BrainFlow source is untested here. |
| OpenIBIS (open reimplementation of a BIS-like index, after Connor 2022) | Written. Matches the published listing run in Octave to about 1e-13, and the author's own outputs on 32 VitalDB recordings within ±1 point 99.8% of the time once OAM's later timestamp convention (4.25 s) is allowed for ([results](docs/validation/openibis_connor_comparison_results.md)). Compared with recorded BIS: see the OpenIBIS-R rows below. |
| Storage: SQLite metrics, events, quality; raw EEG as EDF+ | Written; EDF+ writer not yet exercised here. |
| Event marking (induction, intubation, incision, stimulus, etc.) | Written. |
| Dashboard (raw EEG, DSA with the 30-47 Hz band marked, index and components, trend, event buttons) | Written (`python -m oam.dashboard`). The data behind it is tested; the window itself has not yet been run on a real screen. |
| Replay viewer (stored values, DSA from recorded raw, events, quality ticks, time slider) | Written (`python -m oam.replay`). Headless output and the reader are tested; the interactive window has not been run on a real screen. The EDF reader is tested on a hand-built file, not on a file from pyEDFlib. |
| VitalDB client and exploratory OpenIBIS-R vs recorded BIS comparison (Bland-Altman for repeated measures, band agreement, Pk, lag) | Written (`python -m oam.vitaldb_compare`; see [docs/validation/vitaldb_exploratory_run.md](docs/validation/vitaldb_exploratory_run.md)). First exploratory run on 15 cases 11 Dec 2026 (pooled r 0.59, bias +6.7). Exploratory, not validation. |
| EEG metrics: band powers (slow-gamma), SEF90/95, alpha/delta ratio, OAM SQI (artefact + impedance), EMG 70-110 Hz | Written and stored per 0.5 s ([spec](docs/spec/OAM_eeg_metrics_specification_0.1_draft.md)). Tested on synthetic signals. SEF95 is unfiltered (0.5–30 Hz), so it is not comparable with the BIS monitor's SEF, which uses a 2 Hz display high-pass; an exploratory check on 8 VitalDB cases supports this explanation, and a confirmation is [pre-registered in draft](docs/validation/sef95_bis_style_prereg.md). |
| OpenIBIS-R: **core output; EMG-dependent** | Kept as a core output of the monitor because BIS is the current standard of care (project lead's decision, 15 Dec 2026). Known limitation, shared with BIS: adding synthetic EMG to anaesthetised VitalDB EEG raised OpenIBIS-R from 44-57 to 79-90 (2 uV rms), and like BIS it would be expected to fall in an awake, paralysed patient. It must therefore be displayed with that limitation stated and never treated as OAM's evidence of conscious state. Not validated; reads about 7 points higher relative to BIS under TIVA than volatile anaesthesia. |
| **Depth output fit for clinical display** | **None yet.** OpenIBIS-R is not validated and is EMG-dependent; the Kugler-type stage, intended as the primary output, is currently non-functional and failed its pre-registered test (rows below). |
| OAM Kugler-type stage (A0-F) and EMG alert, research display (`oam/kugler_research.py`) | **Intended primary output of the finished monitor; currently non-functional.** Since 16 Dec 2026 the display shows Kugler revision 3 with EMG and eye epochs set aside (WITHHELD when they fill half the 30 s window) and a separate alert, "EMG present: possible responsiveness", which never changes the stage; its absence never means unconsciousness (project lead's decisions, 15 and 16 Dec 2026). **Failed its pre-registered Narcotrend-equivalent test** on 40 fresh TIVA VitalDB cases (16 Dec 2026): state separation matched BIS only because of the alert; drug tracking at induction failed (median rho 0.09); in awake patients 19.5% of readings showed D1-E with no alert. Research display only, with that notice. See `docs/validation/kugler_narcotrend_equivalent_results.md`. Revision 4 (`oam/kugler.py`) is kept but no longer used. Candidate revision 3N (`oam/kugler_rev3n.py`, 1 Jan 2027) adds two Narcotrend-derived rules; it is not on the display and has not been tested on data. |
| Slow-wave detector for the depth stage, revision 5 candidate (`oam/slowwave.py`) | Written and tested on synthetic signals. **Failed gate G1** on 84 locked HMC sleep nights (14 Dec 2026): a single frontal channel did not separate ocular activity from slow waves (wake epochs read D0 or deeper 14.2% of the time against a 3% limit). Not used by the monitor. See `docs/validation/depth_stage_g1_hmc.md`. |
| Ocular flag and "depth withheld" state (`oam/slowwave.py`) | Written; exhaustive unit tests show a withheld window never displays as a lighter stage. **Failed gate G1b** on 133 Sleep-EDF recordings (14 Dec 2026): wake epochs still displayed D0 or deeper 6.1% of the time against a 2% limit, and the flag did not transfer from F4-M1 to Fpz-Cz. Not used by the monitor. See `docs/validation/depth_stage_g1b_sleepedf.md`. |
| Slow-wave depth stages on the BIS sensor (VitalDB) | **Development check failed in sample** (14 Dec 2026): with the 75 µV criterion fixed, D0–E was displayed in 0.03% of maintenance time against a required 50%, and no flag could raise it above 13%. Anaesthetic slow waves on this sensor are mostly 20–50 µV. See `docs/validation/depth_stage_vitaldb_dev.md`. |
| BIS Vista `.r2a` reader and writer (`oam/r2a.py`) | Written and tested, including on the 32 files exported for the Connor comparison. Waveform only; for the rest of a BIS data download use the open [bisdecode](https://github.com/bsharif/bisdecode) package. Not yet checked against a real monitor's download. |
| OpenBSR (Connor 2025) burst suppression: the reported BSR | Written; equals Connor's published code run in Octave exactly. Against VitalDB's recorded BIS SR, Lin's concordance 0.45-0.94 (vs 0.06-0.65 for openibis's simplified BSR). OpenIBIS-R keeps its own BSR internally. |
| ECG/HRV | Planned. |
| Open nociception index | Planned; will be trained against commercial NOL output as a surrogate, which makes validation against independent clinical events essential. |
| Cerebral oximetry | Planned. |

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                                              # tests, no hardware needed
python -m oam.run --board synthetic --duration 400 --out ./demo  # synthetic EEG, no hardware
python -m oam.run --board cyton --port /dev/ttyUSB0 --out ./case001   # Cyton via BrainFlow, research use only
python -m oam.dashboard --board synthetic --realtime              # live display, no hardware
python -m oam.snapshot --out demo.png                            # draw the dashboard layout to a PNG
python -m oam.replay SESSION_DIR [--png out.png --t 120]            # review a recorded session (stored values + DSA from raw)
python -m oam.vitaldb_compare --n 15 --seed 2026 --out results/vitaldb_explore   # exploratory OpenIBIS-R vs BIS on VitalDB (downloads data)
```

Output is written to the chosen folder: `oam.db` (SQLite: OpenIBIS depth, burst-suppression ratio, components, weights, validity flags, events, signal quality) and `raw.edf` (the raw EEG, so every score can be recomputed offline). The synthetic demo's values are not calibrated physiology and mean nothing clinically.

Default derivations are `L` = channel 0 and `R` = channel 1, each against the board reference. Change them with `--derivation NAME:POS[:NEG]`. The montage affects the numbers, so record it.

## Verification status

Read [docs/engine/ENGINE_STATUS.md](docs/engine/ENGINE_STATUS.md) before relying on anything. In short:

* **Done:** the streaming engine agrees with a line-by-line port of the paper's listing (maximum difference about 1e-13); chunk-size invariance; resampler gain and alias rejection; gap filling; an end-to-end synthetic run with packet loss. The test suite runs on every push (GitHub Actions, Python 3.10 and 3.12, with the Octave cross-checks).
* **Cross-checked against Connor's original code (12 Dec 2026):** the published MATLAB listing, transcribed verbatim into `reference/connor2022/openibis.m` and run in GNU Octave, gives the same output as the streaming engine to about 1e-13 on synthetic EEG and on nine VitalDB cases, after fixing one rounding difference in `trimmean` (see `docs/engine/ENGINE_STATUS.md`). The transcription should still be proof-read by a person against the paper's Table, and the check repeated in MATLAB.
* **Compared with real BIS:** exploratory VitalDB work in `docs/validation/`; Connor's original code reproduces the same agent-dependent offset.
* **Compared with the author's own outputs (31 Dec 2026):** Connor ran his own openibis, ezibis and ibis on 32 exported VitalDB recordings. OpenIBIS-R agreed with his openibis within ±1 point 99.8% of the time once timestamps were aligned; the pre-registered check failed at first because OAM stamps each value 4.25 s later, at the last sample it uses. See [docs/validation/openibis_connor_comparison_results.md](docs/validation/openibis_connor_comparison_results.md).
* **Provisional policies** (warm-up, gap and artefact handling) are OAM choices, not from the paper, and are for the Algorithm Governance Board to decide.

## Repository layout

```
oam/            acquisition engine, OpenIBIS-R, OpenBSR, metrics, depth-stage research code (Python package)
tests/          unit and end-to-end tests
analysis/       scripts for the pre-registered and exploratory analyses (draw, scoring, cross-checks)
reference/      Connor's published MATLAB listings, for the Octave cross-check (own notice, not GPL)
docs/spec/      OAM specification (v0.1 draft), philosophy section (v0.2 draft), metric and index specifications
docs/governance/ algorithmovigilance lifecycle and governance (v0.1 draft)
docs/validation/ pre-registrations and results, each committed before its data were opened
docs/studies/   study plans; docs/literature/ prior-work review
docs/engine/    verification status of the engine
docs/hardware/  Phase 1 hardware diagram
docs/getting-started.md  setup guide: parcels to first recording
plans/          design briefs and decision notes for the depth stage
THIRD_PARTY.md  third-party code, papers and licence status
CONTRIBUTING.md how to contribute
```

## Governance

Algorithms are meant to pass through a fixed lifecycle (concept, specification, development, verification, validation, deployment, monitoring, revision, retirement), be risk-classified A to D, and be overseen by a multidisciplinary Algorithm Governance Board. That board does not yet exist, so nothing in this repository should be described as governed. To report an unexpected or unsafe algorithm output, or to record validation evidence, use the issue templates.

## Licence

| What | Licence | File |
|---|---|---|
| Software (`oam/`, `tests/`) | GNU General Public License v3.0 or later (GPL-3.0-or-later) | [LICENSE](LICENSE) |
| Documents (`docs/`, including the specification, governance, philosophy and OpenIBIS-R documents, the setup guides and the hardware diagram) | Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0) | [LICENSE-DOCS.txt](LICENSE-DOCS.txt) |
| Future hardware designs (none yet) | CERN-OHL-S-2.0 (strongly reciprocal), to be added with the first design files | |
| Connor's MATLAB listings (`reference/connor2022/openibis.m`, `openBSR.m`) | **Not covered by this project's licences.** Transcribed from published papers for the Octave cross-check, with the author's permission for academic use with citation | [reference/connor2022/NOTICE.md](reference/connor2022/NOTICE.md) |

The three project licences are all copyleft: modified versions that you distribute must be offered under the same terms. The Qt bindings used by the dashboard (PyQt6) are themselves GPL-licensed, which is consistent with this choice.

These licences cover what this project's contributors wrote. They do not grant rights in material that others own. In particular, OpenIBIS-R and OpenBSR were written from the listings printed in Connor (2022) and Connor (2025), with the author's permission; the listings themselves, transcribed in `reference/connor2022/`, carry their own notice. See [THIRD_PARTY.md](THIRD_PARTY.md). The licences give no warranty, and this software is not a medical device.

## Citing OAM

If you use OAM, please cite it using [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository" button reads it). The Zenodo DOI [10.5281/zenodo.25870205](https://doi.org/10.5281/zenodo.25870205) always points to the latest release; each release also has its own DOI (v0.2.0-alpha1: [10.5281/zenodo.25870206](https://doi.org/10.5281/zenodo.25870206)). If you use OpenIBIS-R or OpenBSR, please also cite Connor (2022) and Connor (2025), whose algorithms they implement.

## Contributing

Contributions, bug reports and independent checks are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## References

* Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855-64.
* Connor CW. OpenBSR: an open algorithm for burst suppression rate concordant with the BIS monitor. Anesth Analg 2025;140:220-3.
* Connor CW. Emulation of the BIS engine. J Clin Monit Comput 2022;36:483-92.
* Connor CW. A forensic disassembly of the BIS monitor. Anesth Analg 2020;131:1923-33.
* Embi PJ. Algorithmovigilance. JAMA Netw Open 2021;4(4):e214622.

## Author

Concept and specification: Alice Humphreys.
