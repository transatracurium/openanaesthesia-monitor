# Third-party material

| Item | Use in OAM | Licence / status |
|---|---|---|
| Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855-64 | Source of the OpenIBIS algorithm. `oam/openibis.py` and `oam/openibis_reference.py` were written from the code listing printed in this paper. | Published paper. Permission to redistribute a port of the listing has **not** been independently confirmed. |
| [galadriana/openibis](https://github.com/galadriana/openibis) | Third-party Python/MATLAB implementation, consulted for cross-checking only. No code copied. | Its README states MIT, but the repository as cloned on 20 Nov 2026 contains no LICENSE file. Chain of rights to the paper's listing not confirmed. It is not used as a dependency or test oracle: see the check recorded below. |
| Connor CW. A forensic disassembly of the BIS monitor. Anesth Analg 2020;131:1923-33; Emulation of the BIS engine. J Clin Monit Comput 2022;36:483-92 | Background and motivation. | Published papers. |
| Wehrman JJ, Schuller PJ, Casey CP, et al. The relationship of bispectral index values to conscious state: an analysis of two volunteer cohort studies. Br J Anaesth 2025;134:727-35. doi:10.1016/j.bja.2024.09.032 | Independent use of Connor's MATLAB openibis (not this port) on 70 volunteers. Cited as supporting evidence and as the source of the epoch-summary and Pk methods proposed in `docs/validation/OAM_alpha_test_strategy_0.1_draft.md` section 7.4. Its reported r = 0.675 between openibis and a BIS Vista analogue replay is context for our own comparison, not a target. | Published paper (copyright Elsevier / BJA). No code or data taken from it. Whether its data or supplementary replay results can be reused has not been checked. |
| Smith WD, Dutton RC, Smith NT. Measuring the performance of anesthetic depth indicators. Anesthesiology 1996;84:38-51 | Definition of prediction probability (Pk), proposed as an outcome measure in the test strategy. | Published paper. Only the method is used. |
| pk4adi (Python package v0.1.3.2, Zhejiang University; https://github.com/xfz329/pk4adi) | Used by Wehrman et al. to compute Pk. **Not a dependency**: OAM now has its own Pk (`oam/agreement.py`, checked against hand examples and brute force). It could still serve as an independent cross-check once its licence is reviewed. | Licence not checked. Check it is compatible with GPL-3.0-or-later, and check its Pk output against a hand calculation on a small example, before adding it. |
| VitalDB open dataset (Lee HC, Park Y, Yoon SB, Yang SM, Park D, Jung CW. Sci Data 2022;9:279. doi:10.1038/s41597-022-01411-5; https://vitaldb.net) | Source data for the exploratory OpenIBIS-R comparison (`oam/vitaldb_client.py`, `oam/vitaldb_compare.py`). Downloaded at run time into a local cache; **no VitalDB data are in this repository**, and `results/` and `*.vital` are git-ignored. | CC BY 4.0: published outputs must credit VitalDB, link the licence and state changes. Users must not attempt re-identification. |
| vitaldb (Python package, v1.7.2 used; https://pypi.org/project/vitaldb/) | Reads `.vital` case files (`VitalFile`). Its source was read to confirm the API paths and that the per-track CSV endpoint is deprecated. No code copied. | MIT (per package metadata). Compatible with GPL-3.0-or-later. Pulls in pandas (BSD-3-Clause). |
| BrainFlow | Cyton / Daisy / Ganglion acquisition (`oam/sources.py`). | MIT |
| PyQt6 | Dashboard window (`oam/dashboard.py`). | GPL-3.0 (or commercial). Consistent with OAM's GPL-3.0-or-later. |
| pyqtgraph, matplotlib | Plotting. | MIT / matplotlib licence (BSD-style). |
| NumPy, SciPy | Numerics, filtering, resampling. | BSD-3-Clause |
| pyEDFlib | Optional EDF+ recording. | BSD-3-Clause |
| Shimmer3R GSR+ (Consensys GSR development kit; Shimmer Research Ltd) | Planned alpha-2 input for skin conductance and PPG (open nociception index work). **Closed hardware, bought off the shelf**; chosen on 7 Dec 2026 so that alpha prototypes use no home-built electronics. OAM will record its raw samples, calibration parameters, model and firmware version, and will use its own detectors, not Shimmer's derived values (PHIL-001, 003, 004, 010). | Hardware designs not found published. Shimmer3R firmware is published at https://github.com/ShimmerResearch/shimmer3r-firmware (licence not yet checked). Vendor confirmed on 11 Dec 2026: Classic Bluetooth SPP (RFCOMM) and BLE 5.4; raw 12-bit GSR counts streamed with the active range; not a medical device. GSR **noise floor** and **sustained GSR + PPG throughput** are still **unconfirmed**. See "Closed-hardware input" below. |
| pyshimmer (https://github.com/seemoo-lab/pyshimmer) | Candidate Python interface to the Shimmer. **Not a dependency yet.** | Listed as GPL-3.0 (a third-party BrainFlow pull request describes it as GPL v3.0); whether it is "v3 only" or "or later" is not checked. Documented for Shimmer3 LogAndStream firmware; Shimmer3R support not verified. A draft BrainFlow pull request adds a Shimmer3 board over Bluetooth SPP; it is not merged. |

Known differences from galadriana/openibis, noted when it was read (verify in the files themselves): the MATLAB constant written `43-1` where the paper has 43.1; the Python takes the mid-band mean over frequency bins where the paper's listing takes it over epochs; and the Python uses `trim_mean(x, 0.5)`, which is not MATLAB's `trimmean(x, 50)`. Do not use that repository as a test oracle for this port without resolving these.

The commercial BIS and NOL names belong to their owners. OAM is not affiliated with, endorsed by, or equivalent to either product.

## Closed-hardware input: Shimmer3R GSR+ (decision recorded 7 Dec 2026)

The skin-conductance and PPG input for the alpha is closed, commercial hardware. It is the first OAM input that is not open hardware. The reason is the alpha policy of using only off-the-shelf parts, not any claim that closed hardware is preferable. The rules that keep this consistent with the philosophy:

- Record raw signals, not vendor-derived values. Do not use Consensys's PPG-to-heart-rate output.
- Store the raw counts, calibration parameters, device model, serial number and firmware version with every recording.
- Keep the source behind OAM's acquisition interface so that another front end can replace it. The vendor's earlier Shimmer3 GSR+ is already listed as discontinued by at least one reseller.
- OAM's own hardware designs (CERN-OHL-S-2.0, planned) will not cover the Shimmer. Documentation should say plainly that this input is closed.
- Revisit if the vendor's answers show that raw data cannot be streamed, or that the signal chain cannot meet the skin-conductance requirements in the open nociception index spec.

### Vendor answers (Shimmer, 11 Dec 2026)

Shimmer answered questions sent on 7 Dec 2026. Points that affect OAM:

- **Radio.** Ezurio Vela IF820 dual-mode module: Classic Bluetooth (BR/EDR) and BLE 5.4. The unit appears as two devices, `Shimmer3R-XXXX-BT` and `Shimmer3R-XXXX-BLE`, with no PIN. Shimmer recommends the Classic serial port profile, which is RFCOMM under BlueZ on the Compute Module 5.
- **GSR front end.** Range about 0.2–100 µS (spec sheet) or 0.2–125 µS (user guide), ±10%; ±3% for 1.5–45 µS. Four feedback ranges (40.2 kΩ, 287 kΩ, 1 MΩ, 3.3 MΩ), fixed or auto-selected. Bias 0.5 V, analogue bandwidth DC–15.9 Hz, 12-bit ADC (TI ADS7028, 3.0 V reference).
- **Resolution per ADC count** is about 0.036, 0.0051, 0.0015 and 0.00044 µS on ranges 0–3. It is finer than 0.002 µS only when skin conductance is below about 4.5 µS. On range 0 a 0.02 µS fluctuation (Storm's minimum) is smaller than one count. Resolution is not noise; the noise floor was not given.
- **Raw data.** Each GSR sample is an uncalibrated 16-bit word: top 2 bits are the active range, lower 12 bits are the ADC count. The conversion is in GSR+ User Guide section 3.2. OAM will store the raw word and convert it in its own code. The EEPROM has 2,032 bytes of user storage, readable and writable with LogAndStream firmware.
- **Sampling.** Configurable 1–2048 Hz. Whether GSR at 50 Hz or more and PPG at 100 Hz or more can be streamed together without packet loss was not answered.
- **Software.** Shimmer offers Python sample scripts and points to a third-party Python API; it also has C#, Java/Android and MATLAB APIs, and a JavaScript BLE API in development. Licences, and Shimmer3R support in pyshimmer, are not yet checked.
- **Intended use.** Research instrument; not a medical device and not for clinical or diagnostic use. Research with healthy volunteers under ethics approval is within its intended use. OAM will use it for volunteer work only.
- **Safety.** Shimmer states that GSR electrodes must not be attached to a participant while the unit is docked or connected by USB-C. OAM protocols must require battery-only operation while electrodes are attached.

### Consequences for OAM

- Store the range bits with every sample. Mask a short window around each range change (or fix the range for a session) so that range switches are not counted as fluctuations.
- Flag samples on range 0 as unable to resolve 0.02 µS fluctuations.
- Proposed change to the open nociception index spec: replace the resolution requirement with "quantisation step ≤ 0.005 µS and measured noise SD ≤ 0.002 µS", so that 0.02 µS is at least 10 × noise.
- Before any recording: bench-test noise and accuracy with fixed reference resistors on each range (GSR+ User Guide section 8.1), and run a 1-hour streaming test with GSR and PPG enabled, logging packet loss.

Still to confirm with the vendor: noise floor per range, sustained GSR + PPG throughput, per-unit calibration values, and software licences.

## Check of galadriana/openibis (20 Nov 2026, commit 6b83624)

The repository contains `README.md`, `openibis.m` and `openibis.py` only; the README mentions a LICENSE, requirements, tests, a notebook and a `compute_bis` function that are not present. Running its Python `openibis(eeg)` on the same 128 Hz test signal as `tests/test_openibis.py` returned a 463 x 588 array of zeros instead of one value per epoch (reading the code, likely causes are that the mixer uses constant `piecewise` branches where the paper's listing interpolates, and that the burst-suppression arrays are column vectors that broadcast against 1-D arrays; the cause was not isolated). Our engine, which matches the literal transcription of the paper's listing (`oam/openibis_reference.py`), gave about 95 for the awake segment and about 17 for the burst segment. The MATLAB file `openibis.m` was not run (no MATLAB or Octave in the sandbox).
