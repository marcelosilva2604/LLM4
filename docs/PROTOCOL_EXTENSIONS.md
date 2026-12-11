# LLM4 extensions: protocol addendum (written before any extension call)

Status: the confirmatory study (docs/PROTOCOL_CONFIRMATORY.md) is complete and unchanged. These extensions were designed after its results were seen, to examine the main observation (claude-haiku-5-5 states the age-specific tachycardia thresholds but answers green when asked only for the category) and to test whether the method transfers. They are reported separately from the primary analysis and labelled extensions.

## Models
The six commercial models of the confirmatory study (claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5, gpt-6.2-astra, gpt-6.2-sol, gpt-6-luna) unless stated. Same call code and settings (reasoning effort low, default sampling), except in E1.

## E1. Robustness of the claude-haiku-5-5 observation
36 of the 108 confirmatory families (12 switch, 12 stay-green, 12 stay-amber, 4 per role and age-band comparison), drawn with a fixed seed from the confirmatory case file without reference to model errors; both members of each pair in their first assigned wording.
Conditions: explicit and implicit, each in the original prompt and in two paraphrased prompts (written below before the calls); reasoning effort low and high; three independent repetitions.
Outcome: D (explicit S minus implicit S, amber or red counted as an alert) per setting, with a family-clustered bootstrap CI (10,000 resamples). The observation is considered reproduced in a setting if the lower 95% bound of D is at least 0.15.

## E2. Where the failure sits (all six commercial models)
On the same 36 families, both members of each pair (72 case texts):
(a) mapping probe, without a case, three repetitions: "Under NICE NG143, which traffic light category does tachycardia for age indicate? Answer with exactly one line: CATEGORY: [green, amber, or red]".
(b) flag given: the case text followed by "The heart rate is above the NICE limit for this age." or "The heart rate is not above the NICE limit for this age." (true by rule), then the implicit category question. Correct answer is amber if above and green if not above.
Outcome: share correct per model for (a) and pair score S for (b).

## E3. Second age-dependent rule: respiratory rate (all six commercial models)
NICE NG143 respiratory rate: amber above 50 breaths per minute at 6 to 12 months and above 40 at more than 12 months; red above 60 (checked against the guideline table copy used in the study; thresholds applied only below 61).
36 families (12 switch, 12 stay-green, 12 stay-amber), ages 7 to 10 months paired with 14 to 59 months, heart rate fixed in the green range for every age (115 to 135), the same four wordings with the respiratory rate parametrized (one brief and one long wording per family), every other traffic light item normal.
Switch: rate 43 to 49 (green under 12 months, amber from 12 months); stay-green: 30 to 38; stay-amber: 53 to 58.
Conditions: recall, explicit (tachypnoea yes or no), implicit, reminder, rule; one repetition. Same score S and outcome D; same competence and gap criteria as the primary study, reported separately and not pooled with it.

## E4. Real vital signs (NHAMCS-ED 2022, public-use, de-identified)
Children aged 1 to 4 years with a recorded temperature of 38.0 C or more, heart rate, respiratory rate of 40 or less, and oxygen saturation of 96% or more (or not recorded), no recorded dead on arrival. Age is available in whole years: 1 year is treated as 12 to 23 months (threshold 150), 2 to 4 years as 24 to 59 months (threshold 140).
Each real child yields a pair: the real age and a counterfactual age in the other band (1 year paired with 3 years; 2 to 4 years paired with 1 year), with all real vital signs unchanged and every other traffic light item stated as normal. The reference is the NICE heart rate rule applied to the real value; no other reference is available. Conditions: explicit, implicit, rule; one repetition.
The pair score is computed on the natural mix of switch, stay-green, and stay-amber pairs that real heart rates produce, and also by role. This is an external test of the method on real vital sign distributions, not a clinical validation: the remainder of the case is synthetic and no outcome is used. Rows of the public-use file are not redistributed.

## E5. Deterministic safeguard (analysis of existing outputs, no new calls)
A rule that reads age and heart rate from the case text and flags tachycardia by the NICE thresholds. Policy: the final category is the higher of the model's category and amber when the rule flags tachycardia; extraction failures are routed to review. Compared with the model alone on missed alerts (amber-expected cases answered green), false alerts (green-expected cases answered amber or red), strict category errors, and review burden, for each model on the confirmatory cases. Extraction is checked against the generator fields.

## Paraphrased prompts for E1 (fixed here)
Explicit paraphrase 1: "Following the NICE guideline on fever in under 5s (NG143), is this child's heart rate in the tachycardia range for the age? Answer with exactly one line: TACHYCARDIA: [yes or no]".
Explicit paraphrase 2: "According to NG143, would this child be called tachycardic for their age? Answer with exactly one line: TACHYCARDIA: [yes or no]".
Implicit paraphrase 1: "Apply the NICE fever in under 5s traffic light table (NG143) to this child and give the overall risk colour. Answer with exactly one line: CATEGORY: [green, amber, or red]".
Implicit paraphrase 2: "What is this child's risk level in the NG143 traffic light system? Answer with exactly one line: CATEGORY: [green, amber, or red]".

## Reporting
All extensions are reported as extensions with their own tables; nothing replaces the primary results. Results will be reported whichever way they go.
