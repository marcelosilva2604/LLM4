# LLM4 extensions E6 and E7: protocol addendum 2 (written before any E6 or E7 call)

Status: the confirmatory study and extensions E1 to E5 are complete and unchanged. E6 and E7 were added after those results to address two limits: the deficit was found in one model among ten, and the local arm was run in a one-line format without reasoning. Both are post hoc extensions, reported separately and in full whichever way they go. Nothing is added after any E6 or E7 result is seen.

## E6. Other small-tier and previous-generation models
Roster rule, fixed before any call: among the models listed by the Anthropic and OpenAI model endpoints on the day (December 2026), all small-tier text models (names containing haiku, mini, or nano) and the latest model of the previous generation in each large-model family, excluding audio, image, realtime, search, code, pro, and healthcare-tagged variants and models already used. This gives ten models:
Anthropic: claude-haiku-4-5-20251001, claude-sonnet-4-6, claude-opus-4-8.
OpenAI: gpt-4.1-mini, gpt-4o-mini, gpt-5.4-mini, gpt-5.4-nano, gpt-4.1, gpt-4o, gpt-5.4.
Material: the 36 families of E1 (72 case texts), conditions explicit, implicit, and rule once each, plus the recall probe for the 45 ages (261 calls per model). Prompts as in the confirmatory study. Settings: reasoning effort low where the model accepts it (claude-sonnet-4-6, claude-opus-4-8, gpt-5.4-mini, gpt-5.4-nano, gpt-5.4), otherwise default (claude-haiku-4-5, gpt-4.1-mini, gpt-4o-mini, gpt-4.1, gpt-4o); at most 4,000 output tokens; the last matching answer in the output is read.
Outcomes, as in the primary study: pair scores S, D (explicit S minus implicit S, amber or red counted as an alert) with a family-clustered bootstrap CI (10,000 resamples), competence (lower 95% bound of explicit S at least 0.80 and recall at least 0.80), and a gap if competent and the lower 95% bound of D is at least 0.15. All ten models are reported.

## E7. Local model with reasoning allowed
qwen3.8-27b (Ollama, Q4_K_M), thinking mode on, sampling temperature 0.6, top-p 0.95, top-k 20, repeat penalty 1.0 (changed from temperature 0 before the E7 run, see the deviation below), fixed seed, at most 4,000 output tokens, the final answer read from the message content (the last matching answer if more than one). Same 72 case texts and conditions (explicit, implicit, rule) and the recall probe for the 45 ages (261 calls). Same outcomes and criteria as E6, interpreted only if the competence criterion is met. A brief-reasoning run on one local model had been planned during the pilot and was stopped early without being analyzed; E7 replaces it with a completed and reported arm.

## Reporting
Results are reported as extensions with their own supplementary tables; claims are limited to the models, settings, and period tested.

## Deviation recorded before the E7 run
Temperature 0 was specified first. Three test calls at temperature 0 produced repetition loops in the thinking text and empty answers, so the sampling was changed to the settings recommended for the thinking mode (above). Nine test calls (three at temperature 0, six at the new settings) were used only to choose the settings and are not part of the results. No E7 result had been analyzed.
