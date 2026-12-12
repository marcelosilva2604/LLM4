# Decisions log

- 2026-12-11: pilot protocol and code written before any model call. sha256:
    6d4accd2c9c1b8d2e2cde398c91538a050ea610f0570d5ce3143f2ea1f5ea94a  docs/PROTOCOL.md
    bd74a1fbee0aa755e335d3eeda61722bce1f7d130c04e1b26a381ce551b739aa  src/pilot.py
    9b0700914095b0fabd5ff4e8e54ea474d793065811f896b10e075a15c8688c79  results/pilot/cases.json
- 2026-12-11: pilot run once (4 local models + claude-opus-5-5, 288 calls each; API estimate USD 0.94). Rule outcome: GO not met (only claude-opus-5-5 had explicit S >= 0.80, and its gap was 0.06); CEILING not met; FLOOR not met. Falls under "report to the author and decide". No rule or outcome changed.
- 2026-12-11: amendment 1 and round 2 code written before round 2 calls. sha256:
    e8b3f4f575d46184e20b4134fc790f882ed6cca0203861224568db41c59877a1  docs/PROTOCOL.md
    1eba497bfdf940786cee3bec059b7b77074eecb99ac722b3da169bda3c81d5f7  src/pilot2.py
    b514a366b439d557f866a928a4d6d33bcfbbe766a2a4e283e122238c7e327c14  results/pilot_long/cases.json
- 2026-12-11: confirmatory draft v2 after a hostile review of v1; not frozen.
- 2026-12-11: exploratory pilot reasoning run stopped before completion to free the machine (qwen3.8-27b complete, medgemma-27b partial, two models not run).
- 2026-12-11: confirmatory protocol v3 frozen at commit 6866c55; runs started.
- 2026-12-11 about 17:07: local runner stopped and restarted as two processes (gemma3-27b resume, phi4-14b) after adding a --models argument; runs resume from the answered cases. No change to cases, prompts, parsing or analysis.
- 2026-12-11: extension protocol (docs/PROTOCOL_EXTENSIONS.md) written and published before any extension call; designs E1 to E5 follow the confirmatory results and are labelled extensions.
- 2026-12-11: extensions E1 to E5 completed (E1 to E4 by API on six commercial models; E5 on existing outputs). Deviations: call rate was raised by restarting the runner with more workers (resumed from answered jobs); no change to cases, prompts, parsing or analysis. Outputs for E4 are not redistributed.
- 2026-12-11: addendum 2 (E6 other small-tier and previous-generation models by a fixed roster rule; E7 local reasoning arm) published before any E6 or E7 call.
- 2026-12-11: E7 sampling changed from temperature 0 to the thinking-mode settings after repetition loops in test calls; recorded in addendum 2 before the run.
- 2026-12-12: E6 (ten further models, 261 calls each) and E7 (qwen3.8-27b with reasoning, 261 calls, 3 invalid outputs) completed under addendum 2; all eleven arms are reported whichever way they came out. E6 answers were read from the last matching answer in the output; reasoning effort was low for five models and the default for five. No model other than gpt-5.4 and gpt-5.4-mini met the identification criterion, and none met the criterion for identifying without applying.
- 2026-12-12: after an independent review, manuscript wording was changed (estimand described as binary-alert concordance, p values reported as below 0.001, rounding half up, E5 and error modes moved to the supplement); no data, prompts, parsing or analysis changed.
- 2026-12-12: the extension analysis code used 5,000 bootstrap resamples although the addenda specify 10,000; the analyses of E1 to E7 were rerun with 10,000 resamples and the reported intervals were updated (point estimates unchanged). Reported values are rounded half away from zero.
