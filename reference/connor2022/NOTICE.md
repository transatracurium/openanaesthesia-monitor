# Notice: Connor's MATLAB listings

The two files `openibis.m` and `openBSR.m` in this folder are **not covered by this project's GPL-3.0-or-later or CC BY-SA 4.0 licences.** They are verbatim transcriptions of code printed in two published papers, held here only so that anyone can rerun the cross-check of OpenIBIS-R and OpenBSR against the original code in GNU Octave or MATLAB.

| File | Source |
|---|---|
| `openibis.m` | Connor CW. Open reimplementation of the BIS algorithms for depth of anesthesia. *Anesth Analg* 2022;135:855–64. doi:[10.1213/ANE.0000000000006119](https://doi.org/10.1213/ANE.0000000000006119). Code lines of the published Table (lines 1–64); the original comments are omitted and nothing else is changed. |
| `openBSR.m` | Connor CW. OpenBSR: an open algorithm for burst suppression rate concordant with the BIS monitor. *Anesth Analg* 2025;140:220–3. doi:[10.1213/ANE.0000000000007141](https://doi.org/10.1213/ANE.0000000000007141). Code lines of Table 1 of the author manuscript (PMC11649468, lines 1–34); the original comments are omitted and nothing else is changed. |

**Rights.** Rights in the original listings remain with their author, Christopher W. Connor, and the publishers of the papers. The author has given permission for them to be used, modified and translated for academic purposes with appropriate citation, and has agreed to their inclusion in this repository. The project claims no rights in them.

**If you use these files**, cite the paper the file comes from (above). For any use other than academic research and teaching, ask the author first; this notice does not grant that permission, and the GPL on the rest of the repository does not extend to these files.

**What is covered by the project's licence.** The Octave compatibility shims in `octave_compat/` (`nanmean.m`, `trimmean.m`) were written for this project and are GPL-3.0-or-later, like the rest of the software. The Python implementations `oam/openibis.py`, `oam/openibis_reference.py` and `oam/openbsr.py` are this project's own code, written from the published algorithms with the author's permission, and are GPL-3.0-or-later; please cite Connor (2022) and Connor (2025) when you use them as well.
