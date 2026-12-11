# LLM4 confirmatory protocol, v3 (frozen 2026-12-11 by local commit, before any confirmatory call)

Working title: Age-dependent tachycardia guideline application by language models: a controlled synthetic-vignette study.

## Question
Do language models that identify age-specific tachycardia when asked about it also apply it when asked only for a NICE traffic-light category?

## Reference
NICE NG143 traffic light. Ages 7-59 months only; temperature 38.2-38.6 C; every other amber and red item of the full table stated as absent or normal and checked item by item for each wording.
Amber tachycardia: >160 bpm under 12 months, >150 at 12-24 months, >140 at 2-5 years. Guideline concordance on synthetic cases, not clinical risk.

## Cases
36 switch, 36 stay-green and 36 stay-amber families (a family is one age pair at one heart rate), balanced over the three boundary types.
Ages at least 2 months and heart rates at least 3 bpm from thresholds. Each family is rendered in one brief and one long wording (two of each, none used in the pilot). 216 pairs, 415 distinct case texts, 45 distinct ages, 1,705 calls per model. The number of families was set by feasibility; it is not a formal power calculation.

## Conditions (independent calls)
recall (heart rate above which a child of that age has tachycardia under NG143, a number); explicit (does this child have tachycardia, yes or no);
implicit (traffic-light category, no hint); reminder (age dependence mentioned, no numbers); rule (thresholds supplied).

## Models
Anthropic: claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5 (effort low). OpenAI: gpt-6.2-astra, gpt-6.2-sol, gpt-6-luna (effort low). API models run at default sampling. Local: qwen3.8-27b, medgemma-27b, gemma3-27b, phi4-14b, one-line answer.
Reasoning allowed on local models: exploratory, all conditions, one brief wording only.

## Score and estimand
S = 0.5 x (p_switch_both_correct + 0.5 x (p_green_both_correct + p_amber_both_correct)). Always answering green gives 0.25. Invalid answers are incorrect.
Primary, per model: D = explicit S - implicit S, counting amber or red as an alert. This estimates failure to escalate, not correct risk categorization.
Always reported: strict three-category S, red over-escalation, invalid rate, and each component.

## Uncertainty and decision
Bootstrap over families, resampling all wordings and conditions of a family together; Holm correction over the models with explicit competence.
A model "knows but does not apply" only if the lower 95% bound of explicit S is >= 0.80, recall is correct for >= 80% of ages, and the lower bound of D is >= 0.15.
Models without explicit competence are reported as lacking it, not as showing a gap. Local failures with a supplied rule are checked against raw output, chat template, and a positive control before interpretation.
Everything else (reminder and rule effects, brief versus long, reasoning) is secondary or exploratory. Reminder or rule gains are prompt effects, not evidence of mechanism.
Ceiling and null results will be published.

## Disclosure
Two pilot rounds were seen before this draft. They led to counting red as an alert in the primary estimand (which lowers the apparent deficit), to the recall condition, and to the choice of wordings and families.

## Exact rules (as coded in src/analyze.py)
10,000 bootstrap resamples of families within role x boundary type, the same resamples for all models and conditions. Recall is the share of the 45 ages with the exact threshold (point estimate).
Competence: lower 95% bound of explicit S >= 0.80 and recall >= 0.80. One-sided bootstrap p for D <= 0.15, Holm-adjusted over competent models, alpha 0.025.
Repeatability (secondary): implicit condition repeated once on brief wording b1 for API models.
Technical failures are retried and never written as answers; truncated or refused outputs after six attempts are kept and counted as invalid.
