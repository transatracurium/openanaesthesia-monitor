# Third-party material

| Item | Use in OAM | Licence / status |
|---|---|---|
| Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855-64 | Source of the OpenIBIS algorithm. `oam/openibis.py` and `oam/openibis_reference.py` were written from the code listing printed in this paper. | Published paper. Permission to redistribute a port of the listing has **not** been independently confirmed. |
| [galadriana/openibis](https://github.com/galadriana/openibis) | Third-party Python/MATLAB implementation, consulted for cross-checking only. No code copied. | Its README states MIT, but the repository as cloned on 20 Nov 2026 contains no LICENSE file. Chain of rights to the paper's listing not confirmed. It is not used as a dependency or test oracle: see the check recorded below. |
| Connor CW. A forensic disassembly of the BIS monitor. Anesth Analg 2020;131:1923-33; Emulation of the BIS engine. J Clin Monit Comput 2022;36:483-92 | Background and motivation. | Published papers. |
| Wehrman JJ, Schuller PJ, Casey CP, et al. The relationship of bispectral index values to conscious state: an analysis of two volunteer cohort studies. Br J Anaesth 2025;134:727-35. doi:10.1016/j.bja.2024.09.032 | Independent use of Connor's MATLAB openibis (not this port) on 70 volunteers. Cited as supporting evidence and as the source of the epoch-summary and Pk methods proposed in `docs/validation/OAM_alpha_test_strategy_0.1_draft.md` section 7.4. Its reported r = 0.675 between openibis and a BIS Vista analogue replay is context for our own comparison, not a target. | Published paper (copyright Elsevier / BJA). No code or data taken from it. Whether its data or supplementary replay results can be reused has not been checked. |
| Smith WD, Dutton RC, Smith NT. Measuring the performance of anesthetic depth indicators. Anesthesiology 1996;84:38-51 | Definition of prediction probability (Pk), proposed as an outcome measure in the test strategy. | Published paper. Only the method is used. |
| pk4adi (Python package v0.1.3.2, Zhejiang University; https://github.com/xfz329/pk4adi) | Used by Wehrman et al. to compute Pk. A candidate for the planned comparison tool; **not a dependency yet**. | Licence not checked. Check it is compatible with GPL-3.0-or-later, and check its Pk output against a hand calculation on a small example, before adding it. |
| BrainFlow | Cyton / Daisy / Ganglion acquisition (`oam/sources.py`). | MIT |
| PyQt6 | Dashboard window (`oam/dashboard.py`). | GPL-3.0 (or commercial). Consistent with OAM's GPL-3.0-or-later. |
| pyqtgraph, matplotlib | Plotting. | MIT / matplotlib licence (BSD-style). |
| NumPy, SciPy | Numerics, filtering, resampling. | BSD-3-Clause |
| pyEDFlib | Optional EDF+ recording. | BSD-3-Clause |

Known differences from galadriana/openibis, noted when it was read (verify in the files themselves): the MATLAB constant written `43-1` where the paper has 43.1; the Python takes the mid-band mean over frequency bins where the paper's listing takes it over epochs; and the Python uses `trim_mean(x, 0.5)`, which is not MATLAB's `trimmean(x, 50)`. Do not use that repository as a test oracle for this port without resolving these.

The commercial BIS and NOL names belong to their owners. OAM is not affiliated with, endorsed by, or equivalent to either product.

## Check of galadriana/openibis (20 Nov 2026, commit 6b83624)

The repository contains `README.md`, `openibis.m` and `openibis.py` only; the README mentions a LICENSE, requirements, tests, a notebook and a `compute_bis` function that are not present. Running its Python `openibis(eeg)` on the same 128 Hz test signal as `tests/test_openibis.py` returned a 463 x 588 array of zeros instead of one value per epoch (reading the code, likely causes are that the mixer uses constant `piecewise` branches where the paper's listing interpolates, and that the burst-suppression arrays are column vectors that broadcast against 1-D arrays; the cause was not isolated). Our engine, which matches the literal transcription of the paper's listing (`oam/openibis_reference.py`), gave about 95 for the awake segment and about 17 for the burst segment. The MATLAB file `openibis.m` was not run (no MATLAB or Octave in the sandbox).
