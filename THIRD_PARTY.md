# Third-party material

| Item | Use in OAM | Licence / status |
|---|---|---|
| Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. Anesth Analg 2022;135:855-64 | Source of the OpenIBIS algorithm. `oam/openibis.py` and `oam/openibis_reference.py` were written from the code listing printed in this paper. | Published paper. Permission to redistribute a port of the listing has **not** been independently confirmed. |
| [galadriana/openibis](https://github.com/galadriana/openibis) | Third-party Python/MATLAB implementation, consulted for cross-checking only. No code copied. | Its README states MIT. Licence file and chain of rights to the paper's listing not confirmed. |
| Connor CW. A forensic disassembly of the BIS monitor. Anesth Analg 2020;131:1923-33; Emulation of the BIS engine. J Clin Monit Comput 2022;36:483-92 | Background and motivation. | Published papers. |
| BrainFlow | Cyton / Daisy / Ganglion acquisition (`oam/sources.py`). | MIT |
| NumPy, SciPy | Numerics, filtering, resampling. | BSD-3-Clause |
| pyEDFlib | Optional EDF+ recording. | BSD-3-Clause |

Known differences from galadriana/openibis, noted when it was read (verify in the files themselves): the MATLAB constant written `43-1` where the paper has 43.1; the Python takes the mid-band mean over frequency bins where the paper's listing takes it over epochs; and the Python uses `trim_mean(x, 0.5)`, which is not MATLAB's `trimmean(x, 50)`. Do not use that repository as a test oracle for this port without resolving these.

The commercial BIS and NOL names belong to their owners. OAM is not affiliated with, endorsed by, or equivalent to either product.
