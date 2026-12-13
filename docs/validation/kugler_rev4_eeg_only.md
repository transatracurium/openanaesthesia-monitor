# Kugler-type stage revision 4 — EEG-only (13 Dec 2026)

## Principle (decision: A. Humphreys, 13 Dec 2026)
**EMG and ocular activity must never be used as evidence of conscious state.** A paralysed,
awake patient has neither, so any depth measure that relies on them fails exactly where a
depth-of-anaesthesia monitor is needed. Revision 3 (EMG gate, eye movements read as awake)
was therefore rejected; revision 2 also used EMG (30–47 Hz) and is rejected on the same grounds.

Published support: the BIS fell to values consistent with anaesthesia in fully awake volunteers
given neuromuscular block (Messner et al., Anesth Analg 2003;97:488–91; Schuller et al., BJA
2015;115 Suppl 1:i95–i103), as did GE Entropy (Schuller et al., BJA 2023;131:882–92) and Conox
(Schuller et al., 2025).

## Revision 4 (`oam/kugler.py`)
- The stage uses **only 0.5–15 Hz** of the EEG; nothing in the EMG band.
- Ocular-type slow activity (transient, peaky 0.5–3.5 Hz with almost no alpha) and very large
  slow activity (> 50 µV rms) are labelled **artefact and removed** — never counted as awake or deep.
  If more than half the 30 s window is artefact, the stage is **INVALID**.
- **Positive evidence for depth:** delta counts towards D/E only if the window shows an
  anaesthetic-type frontal alpha peak (median alpha prominence ≥ 2 dB above the 1/f line).
- **EMG-invariance test** (`tests/test_eegmetrics.py`): adding synthetic EMG (> 20 Hz, 2, 5 or
  10 µV rms) to anaesthetic, alpha, theta and quiet-awake-paralysed patterns changes ≤ 5% of
  stage results. Passes.

## Development result — FAILS (no test set run)
105 VitalDB cases already seen (72 with an awake baseline), `analysis/kugler_awake_eval.py`:

| | Revision 4 |
|---|---|
| Awake results INVALID (too much artefact) | 45% |
| Awake **valid** results staged D1–E | **35%** (36 of 72 cases > 25%) |
| Awake valid results staged A0 (case median) | 0% |
| Maintenance results INVALID | 0.3% |
| Maintenance results staged D1–E | 53% pooled (case median 68%) |
| Maintenance results staged A0 | 0.7% |

On these recordings — one or two frontal BIS-sensor channels at 128 Hz — awake frontal EEG
below 15 Hz is dominated by ocular slow activity, and some awake patients have enough frontal
alpha to resemble anaesthesia. Without EMG, no rule tried here separated awake from
anaesthetised safely. Because development already fails, no fresh test set was used.

## OpenIBIS-R has the same dependence
Adding synthetic EMG to 10 min of maintenance EEG raised OpenIBIS-R from 43.6 → 79.0 (2 µV rms)
→ 93.5 (5 µV) in case 3158, and 56.8 → 89.7 → 97.5 in case 2850. Component 2 (40–47 Hz) is in
the EMG band, so — like BIS — OpenIBIS-R would be expected to fall in an awake patient when
neuromuscular block removes EMG. **OpenIBIS-R also fails the principle.**

## Proposed route (for decision)
1. **Montage:** add occipital channels (O1/O2 or Oz) and EOG reference channels to the frontal
   pair (the Cyton has 8). This gives positive cortical markers for both states — posterior
   alpha that blocks with eye opening (Kugler's A0 by definition) versus anteriorisation of alpha
   and slow waves under propofol/volatile agents (Kugler's A1, "alpha diffusion", becomes
   measurable) — and lets ocular artefact be regressed out rather than guessed at.
2. **Data to develop and test it:**
   - Chennu et al. propofol sedation dataset (University of Cambridge repository, CC BY 2.0 UK):
     91-channel EEG, eyes closed, baseline / mild / moderate sedation / recovery, with
     responsiveness and blood propofol — frontal and occipital channels; sedation, not GA.
   - Oxford ultra-slow propofol induction/emergence EEG (Ní Mhuircheartaigh et al. 2013;
     Zenodo, restricted, on request) — covers loss of consciousness.
   - Peter Schuller's awake-paralysed EEG recordings (BIS sensor) — the decisive test of any
     index under neuromuscular block; ask whether he would share them.
   - OAM-DATA with the new montage and an isolated forearm technique.
3. **EMG and EOG** are still measured and displayed, as signal quality and as separate
   physiological channels, never fused into the consciousness estimate.
4. Until then, neither the Kugler-type stage nor OpenIBIS-R should be presented to clinicians as
   a measure of conscious state.
