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

## Interpretation (hypotheses, untested)
- OpenIBIS-R's general score effectively asks "how much of the EEG's power is at 40–47 Hz?". Volatile agents at a given BIS produce more slow-wave power than propofol, which pushes that ratio down; propofol at the same recorded BIS doesn't. The commercial BIS evidently doesn't react this way, so it presumably uses information OpenIBIS-R lacks or weights differently. OpenIBIS-R has no bispectral term (its inputs are components 1–3 and burst suppression), which is one candidate.
- An alternative: **the recorded BIS is the one that's off** under one of the agents. Matching on recorded BIS assumes BIS is the reference; these data can't say which index better reflects the patient's state.
- **Possible confound.** The 60 Hz mains peak (outside OpenIBIS-R's bands, which stop at 47 Hz) is noticeably larger in TIVA cases, suggesting differences in electrical environment or electrode contact between theatres. If the extra 40–47 Hz power under TIVA is partly interference or EMG rather than brain activity, that adds to component 2. It accounts for at most about a quarter of the effect here.

## Next steps
- Check whether Connor's reference recordings were mainly volatile anaesthetics. If so, the mixer's calibration of component 2 may simply not cover propofol.
- Repeat with `BIS/EEG2_WAV` and with cases matched for theatre or 60 Hz level, to rule out the interference explanation.
- Any change to OpenIBIS-R (for example a component 2 that is less sensitive to slow-wave power) must be pre-specified and tested on fresh VitalDB cases, then on OAM-DATA, never tuned on these 44.

*Data: VitalDB (Lee HC et al., Sci Data 2022;9:279, doi:10.1038/s41597-022-01411-5), CC BY 4.0. Processed by OpenAnaesthesia Monitor.*
