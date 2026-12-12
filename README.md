# LLM4: stating versus applying an age-specific tachycardia threshold

Matched-pair audit of language models on synthetic febrile-child cases (7 to 59 months), scored against the NICE NG143 traffic light system
(tachycardia: more than 160 beats per minute under 12 months, more than 150 at 12 to 24 months, more than 140 at 2 to 5 years).

Each model is asked, in separate calls, (1) the threshold for an age (recall), (2) whether the child has tachycardia (explicit), (3) the traffic light category only (implicit),
(4) the category with a reminder that the concerning heart rate depends on age, and (5) the category with the thresholds supplied (rule).
The score S for a condition is 0.5 x (switch pairs with both answers correct) + 0.5 x mean(stay-green pairs, stay-amber pairs with both answers correct); always answering green gives 0.25.
The primary outcome is D, explicit S minus implicit S, with amber or red counted as an alert.

## Contents
- `docs/PROTOCOL.md`, `docs/PROTOCOL_CONFIRMATORY.md`: pilot and confirmatory protocols (written before the corresponding calls); `docs/DECISIONS_LOG.md`: dated decisions and changes.
- `src/pilot.py`, `src/pilot2.py`: pilot rounds. `src/confirm.py`: case generator and runner for the confirmatory study (108 families, 216 pairs, 415 case texts, 1,705 calls per model). `src/analyze.py`, `src/run_analysis.py`: frozen analysis and post hoc last-answer reading. `src/sens_cluster.py`, `src/positive_control.py`: post hoc checks. `src/lib/`: helper modules for the local (Ollama) and API calls, copied unchanged.
- `results/`: case files, raw model outputs (`*.jsonl`), and analysis summaries. Models: six commercial (claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5, gpt-6.2-astra, gpt-6.2-sol, gpt-6-luna) and four local (qwen3.8-27b, medgemma-27b, gemma3-27b, phi4-14b), all run in December 2026.

## Extensions (E1 to E5)
`docs/PROTOCOL_EXTENSIONS.md` (published before any extension call) specifies five extensions run on the six commercial models: E1 reproducibility of the claude-haiku-5-5 observation (paraphrased prompts, low and high reasoning effort, three repetitions), E2 where the failure sits (case-free mapping probe and a condition stating whether the heart rate is above the limit), E3 a second age-dependent rule (respiratory rate), E4 real vital signs from the 2022 NHAMCS emergency department public-use file (134 children aged 1 to 4 years, real age and a counterfactual age), and E5 a deterministic safeguard evaluated on the confirmatory outputs.
Code: `src/ext.py` (cases and runner), `src/ext_analyze.py`, `src/error_modes.py`; results in `results/ext/` and `results/ext_summary.json`. The E4 case file and model outputs are not included because they restate rows of the survey file; `src/lib/nhamcs_loader.py` reads the official file (set `NHAMCS_DIR`) so that `python src/ext.py build` can regenerate them.

## Reproducing
`python src/confirm.py build` regenerates the cases (fixed seed); `python src/run_analysis.py` recomputes the tables from `results/confirm/*.jsonl`. New model calls need API keys in `.env` (not included) or a local Ollama server.

## Extensions
`docs/PROTOCOL_EXTENSIONS.md` (E1 to E5) and `docs/PROTOCOL_EXTENSIONS2.md` (E6, ten further models, and E7, a local reasoning arm) were published before the corresponding calls. Outputs of E6 and E7 are in `results/ext2/` and their summary in `results/ext2_summary.json` (`python src/ext2_analyze.py`); the E6 table is built by `src/make_table5.py`.

## Provenance and limits
- The confirmatory protocol, case generator, and analysis code were committed to a local repository (commit 6866c55) before any confirmatory call. This public repository was created afterwards, so it carries no timestamp from before the runs; later additions are marked in `docs/DECISIONS_LOG.md`.
- The only edits to the code relative to that commit are the import paths for the helper modules and the `.env` location.
- All cases are synthetic. No patient data are included. Results describe the models and settings tested in December 2026 and are not estimates of error in patient care.
- Large language model tools were used to assist with code and text drafting; the author is responsible for the content.

## License
Code: MIT. Case texts, prompts, and outputs: free to reuse with attribution.
