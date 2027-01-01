# Contributing to the OpenAnaesthesia Monitor

Thank you for your interest. OAM is research software, not a medical device, and it is built in the open so that anyone can check how every number is made. Independent checks, bug reports and questions are as valuable as code.

## Ways to help

- **Report a problem.** Open an issue. For an output that looks wrong or unsafe, use the "Algorithm incident" template; to record evidence that a module does or does not work, use "Validation record". Say which version or commit, which data, and what you expected.
- **Check our work.** Rerun a documented analysis (`docs/validation/`, `analysis/`) or the Octave cross-check (`tests/test_octave_reference.py`, which needs GNU Octave with the signal package), and tell us whether you get the same answer.
- **Contribute code or documents** through a pull request (below).

## Pull requests

1. Fork the repository and make your change on a branch.
2. Run the tests: `pip install -r requirements.txt` then `python -m pytest -q`. Add tests for new behaviour. The Octave tests are skipped if Octave is not installed; CI runs them.
3. Explain in the pull request what you changed and why, and anything you could not test.
4. The project lead reviews every pull request. Changes to OpenIBIS-R, OpenBSR, the depth stage, the nociception index or anything safety-related get particular scrutiny, and may need a pre-registered test before they are merged.

## Rules that protect the science

- **Analyses of real data are pre-registered.** Before a test uses data it has not touched before, its plan, the case draw and the scoring script are each committed before they are run, and the test is scored once. Exploratory work is welcome, but label it as exploratory and keep it off data reserved for tests.
- **Fidelity to published algorithms.** Ports must reproduce the published code exactly, including language-specific behaviour (for example MATLAB's `trimmean` rounding). Do not add calibrations or trained models to OpenIBIS-R or OpenBSR.
- **The depth stage has fixed safety constraints**, set out in `plans/depth-stage-relative-scheme-brief.md`: nothing above 20 Hz may change the stage; EMG may only raise a separate alert; eye movements are never evidence of state; labels describe the EEG and never claim unconsciousness; when uncertain, show less depth or "withheld".

## Data

- **Never commit patient or participant data**, including de-identified recordings, to this repository. `results/` and `*.vital` are ignored by git for this reason.
- Use open datasets under their own licences (VitalDB is CC BY 4.0: credit it and do not attempt re-identification). Do not bring data from restricted datasets into the repository.

## Licences

By contributing, you agree that your contribution is licensed under the same terms as the part of the repository it goes into: **GPL-3.0-or-later** for software and **CC BY-SA 4.0** for documents (see the README). Only contribute work you have the right to license in this way. Material owned by others, such as published code listings, must be recorded in `THIRD_PARTY.md` with its source and permission.

## Style

- Documentation is written in British English, in plain language.
- Code is Python 3.10 or later, using NumPy and SciPy where possible. Keep functions small, and expose intermediate quantities rather than hiding them.

## Conduct

Be courteous and constructive, and assume good faith. Criticism of methods and results is welcome; criticism of people is not. The project lead may remove contributions or comments that do not meet this standard.

## Contact

Open an issue, or contact the project lead, Alice Humphreys (ORCID [0000-0002-0266-6530](https://orcid.org/0000-0002-0266-6530)).
