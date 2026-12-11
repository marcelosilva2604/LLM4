# LLM4 pilot protocol (written 2026-12-11, before any model call)

## Question
When asked only for a risk category, do LLMs apply the age-specific heart rate threshold that they can apply when asked about tachycardia directly?

## Reference
NICE NG143 (fever in under 5s), amber tachycardia: >160 bpm under 12 months, >150 at 12-24 months, >140 at 2-5 years.
All other findings are fixed and carry no amber or red feature, so the category is green or amber according to heart rate and age only.
This is guideline concordance on synthetic cases, not severity or clinical validation.

## Design
Pairs of independently queried cases that differ only in age. Switch pairs: the same heart rate is green at the younger age and amber at the older.
Control pairs: age differs, category stays green or stays amber. Ages stay at least 2 months away from threshold boundaries; heart rates at least 3 bpm.
Two narrative wordings. Four conditions: implicit (category only), reminder (age dependence mentioned), rule (thresholds supplied), explicit (tachycardia yes or no).

## Score
S = 0.5 x (share of switch pairs with both answers correct + share of control pairs with both answers correct). Invalid answers are incorrect.

## Pilot models
Local: qwen3.8-27b, medgemma-27b, gemma3-27b, phi4-14b. API: claude-opus-5-5 (effort low).

## Decision rules, fixed before running
- GO: in at least 2 of 5 models, explicit S >= 0.80 and explicit S minus implicit S >= 0.15.
- CEILING: all models implicit S >= 0.90. Do not proceed with this question.
- FLOOR: all models explicit S < 0.60. The question about application is not answerable; reconsider.
- Anything else: report to the author and decide; no change of primary outcome to enlarge the deficit.

## Plan B, fixed before running
B1: same method with a long, realistic narrative in which age and heart rate are embedded among other findings. If B1 is also at ceiling, stop this line.
B2: applicability of pediatric versus adult clinical calculators (separate protocol).

## Use of pilot data
Pilot cases are excluded from any confirmatory analysis; the confirmatory set uses different heart rates and wordings.

## Amendment 1 (2026-12-11, after pilot round 1 was seen)
Round 1 did not meet GO. One second and last round:
- R2a: claude-sonnet-5-5 and claude-haiku-5-5 on the round 1 cases (models added after seeing round 1).
- R2b (plan B1): the same pairs inside two long narratives, claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5.
- R2c (exploratory diagnostic, not part of the decision): the four local models on the round 1 cases, brief reasoning allowed before the final line; implicit, rule, explicit.
Decision: same GO criterion (explicit S >= 0.80 and gap >= 0.15), required in at least 2 models within the same case set (short: R1 + R2a API models; long: R2b). If not met in either, this question is abandoned. API budget for the round: USD 5.
