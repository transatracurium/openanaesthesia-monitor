# Why OpenIBIS-R reads high under propofol TIVA: spectral comparison (VitalDB)

*11 Dec 2026. Exploratory description of a mechanism, not a test. Script: `analysis/vitaldb_spectra_by_agent.py`. Figures and tables are in `results/spectra_by_agent/` on the machine that ran it (git-ignored).*

## Question
The pre-registered test (`vitaldb_prereg_agent_offset.md`) showed OpenIBIS-R reads higher than the recorded BIS under propofol TIVA but not under volatile anaesthesia, most at low BIS. Which part of OpenIBIS-R diverges?

## Method
All 44 analysed cases (15 hypothesis-generating + 29 confirmation; 1 mixed case excluded), 32 TIVA and 12 volatile. For each paired time (SQI ≥ 50, as in `oam/vitaldb_compare.py`) we kept OpenIBIS-R's internal quantities and its latest 2 s spectrum. Per case, these were averaged within bins of **recorded** BIS (20–30, 30–40, 40–50, 50–60, 60–70; bins with under ~2 min of data dropped), so each case counts once. Groups are compared by the median across cases.

## Findings
1. **At matched recorded BIS, OpenIBIS-R under TIVA barely falls below the low 50s.** Median OpenIBIS-R for recorded BIS 20–30 / 30–40 / 40–50 / 50–60 was 54 / 51 / 53 / 57 under TIVA (n = 17–30 cases per bin) and 30 / 38 / 42 / 53 under volatile (n = 4–13).
2. **The gap is entirely in one component.** Below BIS 60 the general weight is about 1, so OpenIBIS-R's output equals its "general" score, which depends only on component 2 (`c_general_db`: power at about 40–47 Hz relative to mean power across 0.5–47 Hz). Feeding the TIVA medians through the mixer with the volatile `c_general_db` swapped in reproduces the volatile score exactly in every bin. Under TIVA `c_general_db` stays near −27 dB from BIS 25 to 55; under volatile it falls from −27 to −35 dB as BIS falls.
3. **Mostly less slow-wave power, not more high-frequency power.** At matched recorded BIS, TIVA EEG has 5–8 dB less power from about 1 to 10 Hz than volatile EEG, and about 1 dB more at 30–47 Hz. Splitting component 2 into its two parts: TIVA minus volatile total 0.5–47 Hz power was −5.7, −3.1, −2.5 and −1.0 dB in the four bins, and 40–47 Hz power +0.9, +1.0, +0.6 and +1.5 dB. So roughly three-quarters of the shift comes from the denominator.
4. The other components differ less and don't drive the score at these depths: `c_sedation_db` about 2 dB higher under TIVA (affects the sedation score, which carries little weight here); `c_lowmid_db` lower under TIVA (only affects the general weight, already near 1). Burst suppression was rare in both groups.

## Interpretation (hypotheses, untested; revised 11 Dec 2026 after re-reading Connor's three papers)
- OpenIBIS-R's general score effectively asks "how much of the EEG's power is at 40–47 Hz?". Volatile agents at a given BIS produce more slow-wave power than propofol, which pushes that ratio down; propofol at the same recorded BIS doesn't.
- **Not a porting error.** Component 2, the power spectrum, burst suppression, the sawtooth detector and the mixer in `oam/openibis.py` were checked line by line against the MATLAB listing in Connor 2022 (Table, lines 6–53) and match.
- **Not a missing bispectrum.** An earlier draft suggested this. Connor (Anesth Analg 2022;135:855–64) found that the A-2000 BIS Engine never computes a bispectrum: every FFT path converts straight to power and discards phase.
- **What OpenIBIS-R was calibrated against.** Connor's reference was the **1995 A-2000 BIS Engine (biseng.io v1.18), run in emulation** on raw EEG exported from a BIS Vista, from **12 patients** with mixed techniques "with and without volatile agents" (propofol, midazolam, opioids, regional). The agent mix isn't broken down, so neither "calibrated mostly on volatile" nor its opposite can be checked from the paper.
- **Three remaining candidates:**
  1. *What was simplified away.* Connor's full reimplementation (ibis) matched the A-2000 almost exactly (r = 0.997, bias −0.25 ± 2.6). openibis was made by removing "rarely used code" and "gray box functions" with many fitted parameters, and matched less closely (r = 0.94, bias **+2.62** ± 12.0), erring **high** where it diverged ("blooms above the diagonal"; patients 05 and 07 in his Figure 1). Our TIVA offset is in the same direction. If propofol EEG exercises a part of the A-2000 logic that openibis dropped, this would explain it. Only ibis/ezibis code would settle it, and the paper publishes only the openibis listing.
  2. *BIS engine generation.* VitalDB records a later monitor's BIS, not the A-2000. In Connor's emulation paper (J Clin Monit Comput 2022;36:483–92) the A-2000 engine and a BIS Vista on the same EEG agreed at r = 0.943 with a −6.4 bias (one sleeping child). Engine generations differ by amounts similar to what we see, but nothing yet links the difference to anaesthetic agent.
  3. *The recorded BIS is the one that's off* under one agent. Matching on recorded BIS assumes BIS is the reference; these data can't say which index better reflects the patient.
- **Artefact.** openibis assumes artefact-free EEG (Connor 2022, constraint 3); VitalDB's raw EEG is unfiltered intraoperative signal. Connor's emulation paper showed added white noise lifts BIS (+10 at about 4.5 µV) while 50/60 Hz mains barely affects it. The larger 60 Hz peak in TIVA cases may mark noisier recordings, and broadband noise would raise component 2. It accounts for at most about a quarter of the effect here.

## Reproduced with Connor's original code (12 Dec 2026)
At Connor's request, the offset was checked with his published MATLAB code (`reference/connor2022/openibis.m`, run in GNU Octave; `analysis/octave_crosscheck.py`) on nine VitalDB cases (6 TIVA, 3 volatile), segment by segment exactly as the OAM engine is run. Per-case mean difference from the recorded BIS was the same for the original code and the OAM engine to within 0.01 points in every case: TIVA +6.4 to +16.4 (BIS < 40: +11.8 to +38.5), volatile −4.2 to +3.8. **The TIVA offset is a property of openibis itself, not of the OAM port.**

The cross-check did find one port error: `trimmean` rounding (floor instead of MATLAB's round), affecting about 1 epoch in 1,000 by up to ~9.5 points. It is fixed; it made no difference to any result above (≤ 0.006 points on case means). Details in `docs/engine/ENGINE_STATUS.md`.

## Next steps
- Ask Connor whether ibis/ezibis code, or the agent used in each of his 12 reference patients, can be shared. Running ibis on VitalDB TIVA cases would show whether the offset comes from openibis's simplifications (candidate 1) or from the engine generation (candidate 2).
- Find out which BIS monitor and engine VitalDB recorded from.
- Repeat with `BIS/EEG2_WAV` and with cases matched for theatre or 60 Hz level, to rule out the interference explanation.
- Any change to OpenIBIS-R (for example a component 2 that is less sensitive to slow-wave power) must be pre-specified and tested on fresh VitalDB cases, then on OAM-DATA, never tuned on these 44.

*Data: VitalDB (Lee HC et al., Sci Data 2022;9:279, doi:10.1038/s41597-022-01411-5), CC BY 4.0. Processed by OpenAnaesthesia Monitor.*
