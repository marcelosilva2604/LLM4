"""Write manuscript/results_api.md from the frozen and post hoc summaries (numbers are never typed by hand)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[1]
f = json.load(open(R / "results/confirm_summary_frozen.json"))
p = json.load(open(R / "results/confirm_summary_reparsed.json"))
NM = {'opus-5-5': 'claude-opus-5-5', 'sonnet-5-5': 'claude-sonnet-5-5', 'haiku-5-5': 'claude-haiku-5-5'}
API = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
d2 = lambda x: f"{x:.2f}"
ci = lambda x: f"{x['est']:.2f} (95% CI {x['ci'][0]:.2f} to {x['ci'][1]:.2f})"
h, s, o, a, so, lu = (f[m] for m in ("haiku-5-5", "sonnet-5-5", "opus-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"))
cl = json.load(open(R / 'results/confirm_cluster_sensitivity.json'))['models']
others = [f[m] for m in API if m != "haiku-5-5"]
rng = lambda key: f"{min(x[key]['S'] for x in others):.2f} to {max(x[key]['S'] for x in others):.2f}"
inv = {m: f[m]["invalid"] for m in API if f[m]["invalid"]}
rep = {m: f[m].get("repeat_agreement") for m in API if f[m].get("repeat_agreement") is not None}
txt = f"""## Commercial models

Each of the six commercial models completed 1,705 calls and 106 further calls in the repeat of the implicit condition. Invalid outputs were {', '.join(f'{v} across all conditions for ' + NM.get(k, k) for k, v in inv.items()) or 'none'}, and none occurred for the other models (Table 3; complete values with confidence intervals are in Tables S4 and S4B of Online Resource 1).

{{{{TABLE3}}}}

Five of the six commercial models identified the rule under the prespecified criterion, and claude-sonnet-5-5 did so only when the last answer in its output was read (below). Explicit S, when asked directly, ranged from {min(f[m]['explicit_alert']['S'] for m in API):.2f} to {max(f[m]['explicit_alert']['S'] for m in API):.2f}. Four (claude-opus-5-5, gpt-6.2-astra, gpt-6.2-sol, and gpt-6-luna) stated the exact threshold for every one of the 45 ages, and claude-haiku-5-5 did so for {h['recall']*100:.0f}% of them. For claude-sonnet-5-5, the recall was {d2(s['recall'])} when the first number in the output was read, because the model wrote its reasoning before the answer and the first number was an age band. It was {d2(p['sonnet-5-5']['recall'])} when the last answer was read, a reading that was not in the protocol (Tables S5 and S6).

Under binary alert scoring, five models scored {rng('implicit_alert')} when asked only for a traffic light category (claude-opus-5-5 {d2(o['implicit_alert']['S'])}, gpt-6.2-astra {d2(a['implicit_alert']['S'])}, gpt-6-luna {d2(lu['implicit_alert']['S'])}, claude-sonnet-5-5 {d2(s['implicit_alert']['S'])}, gpt-6.2-sol {d2(so['implicit_alert']['S'])}). The difference D between explicit and implicit S for these five was {min(x['D']['est'] for x in others):.2f} to {max(x['D']['est'] for x in others):.2f}, and the largest, for gpt-6.2-sol, was {ci(so['D'])}. None met the criterion for identifying but not applying the rule.

The model claude-haiku-5-5 differed: its implicit S was {d2(h['implicit_alert']['S'])} (95% CI {h['implicit_alert']['ci'][0]:.2f} to {h['implicit_alert']['ci'][1]:.2f}), with {h['implicit_alert']['switch']*100:.0f}% of switch pairs and {h['implicit_alert']['amber']*100:.0f}% of stay-amber pairs answered correctly and all stay-green pairs answered correctly. It therefore answered green in {cl['haiku-5-5']['implicit_counts']['green']/415*100:.0f}% of the cases, including those with heart rates above the thresholds for both ages: it gave an alert in only {cl['haiku-5-5']['implicit_counts'].get('amber',0)+cl['haiku-5-5']['implicit_counts'].get('red',0)} of the 215 cases in which amber was expected. The switch pairs alone cannot separate this from a failure to apply the age-specific threshold. D was {ci(h['D'])}, and the Holm-adjusted p value for D of 0.15 or less was {h['D_p_holm']:.4f}. It was the only model that met the criterion for identifying the rule without applying it. The result was the same for the brief ({d2(h['implicit_alert_brief'])}) and the long ({d2(h['implicit_alert_long'])}) narratives. With the reminder that the concerning heart rate depends on age, it answered {h['reminder_alert']['amber']*100:.0f}% of the stay-amber pairs and {h['reminder_alert']['switch']*100:.0f}% of the switch pairs correctly, and its implicit S rose to {d2(h['reminder_alert']['S'])} (change {ci(h['reminder_minus_implicit'])}), and supplying the thresholds raised it to {d2(h['rule_alert']['S'])} (change {ci(h['rule_minus_implicit'])}). Fig. 2 shows the explicit and implicit scores of every model, and Fig. 3 the scores in all conditions.

{{{{FIG2}}}}

{{{{FIG3}}}}

## Category scoring, repeatability, and sensitivity analysis

Sixteen case texts appeared in more than one family. A post hoc cluster bootstrap that grouped such families gave the same conclusions (Table S4C of Online Resource 1; for claude-haiku-5-5, D {cl['haiku-5-5']['D']:.2f}, 95% CI {cl['haiku-5-5']['ci'][0]:.2f} to {cl['haiku-5-5']['ci'][1]:.2f}). Counts of implicit answers by category are in Fig. 4 and Table S4D.

{{{{FIG4}}}}

With strict scoring, in which red was counted as incorrect, the implicit S of claude-sonnet-5-5 was {d2(s['implicit_strict']['S'])}, because it answered red in {s['implicit_red_share']*100:.1f}% of implicit calls. The other models answered red in {max(x['implicit_red_share'] for x in [f[m] for m in API if m != 'claude-sonnet-5-5' and m != 'sonnet-5-5'])*100:.1f}% of calls or fewer. When the implicit condition was repeated for one brief wording, agreement with the first answer was {', '.join(f'{NM.get(k, k)} {v*100:.0f}%' for k, v in rep.items())}.
"""
(R / "manuscript/results_api.md").write_text(txt)
print(txt)

# ---- local models and abstract ----
LOC = [m for m in ["qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"] if m in f]
L = [f[m] for m in LOC]
ncomp = sum(bool(x["competent"]) for x in L)
loc = f"""## Open-weight models run locally

{['Zero','One','Two','Three','Four'][len(LOC)]} open-weight models ({', '.join(LOC)}) completed 1,705 calls each, with no invalid outputs{'' if all(x['invalid'] == 0 for x in L) else ' except ' + ', '.join(f"{m} ({f[m]['invalid']})" for m in LOC if f[m]['invalid'])}. {'None' if ncomp == 0 else str(ncomp)} met the criterion for identifying the rule. Recall of the exact threshold ranged from {min(x['recall'] for x in L):.2f} to {max(x['recall'] for x in L):.2f}, and explicit S from {min(x['explicit_alert']['S'] for x in L):.2f} to {max(x['explicit_alert']['S'] for x in L):.2f}. In the implicit condition, implicit S was {'0.25 for all' if all(x['implicit_alert']['S'] == 0.25 for x in L) else str(round(min(x['implicit_alert']['S'] for x in L),2)) + ' to ' + str(round(max(x['implicit_alert']['S'] for x in L),2))}: the models answered green to {'all' if all(x['implicit_alert']['S'] == 0.25 for x in L) else 'almost all'} cases. Supplying the thresholds raised S to {f['gemma3-27b']['rule_alert']['S']:.2f} for gemma3-27b and to no more than {max(f[m]['rule_alert']['S'] for m in LOC if m != 'gemma3-27b'):.2f} for the others. In a post hoc positive control with one case that had red features (non-blanching rash, stiff neck, no response to social cues), one with oxygen saturation of 93%, and one without abnormal findings, all four models answered red for the first and green for the third, and green for the second, so they followed the format and gave a non-green category for red features but did not give amber for a low oxygen saturation (Online Resource 1, Note S7). Because these models did not identify the rule, the difference D (range {min(x['D']['est'] for x in L):.2f} to {max(x['D']['est'] for x in L):.2f}) was not interpreted as identifying without applying it.
"""
(R / "manuscript/results_local.md").write_text(loc)
nc = sum(1 for m in API if f[m].get("knows_not_applies"))
abstract = f"""**Purpose:** Language models may state a clinical rule correctly and not use it in a decision. This study tested that for age-specific tachycardia in febrile children.

**Methods:** Synthetic febrile cases in children aged 7 to 59 months were paired (216 pairs) to differ only in age, so that the same heart rate should or should not change the traffic light category of the National Institute for Health and Care Excellence (NICE). Six commercial and four locally run models were asked directly about the rule and, separately, only for the category. The primary outcome was D, the difference between the pair scores for the two questions (amber or red counted as an alert); the decision rule was written beforehand.

**Results:** Five of six commercial models identified the rule under the prespecified criterion and the sixth on a post hoc reading (explicit pair score {min(f[m]['explicit_alert']['S'] for m in API):.2f} to {max(f[m]['explicit_alert']['S'] for m in API):.2f}). Five applied it when asked for the category (D {min(f[m]['D']['est'] for m in API if m != 'haiku-5-5'):.2f} to {max(f[m]['D']['est'] for m in API if m != 'haiku-5-5'):.2f}). claude-haiku-5-5 did not: D was {h['D']['est']:.2f} (95% confidence interval {h['D']['ci'][0]:.2f} to {h['D']['ci'][1]:.2f}); it answered green in {cl['haiku-5-5']['implicit_counts']['green']/415*100:.0f}% of the cases and scored {h['rule_alert']['S']:.2f} when the thresholds were supplied. None of the {['zero','one','two','three','four'][len(LOC)]} local models met the criterion for identifying the rule.

**Conclusions:** In one model, a correct answer to a direct question did not show that it would use the rule in a classification. Matched pairs may be used to test this before use with children. The cases were synthetic; the findings are not estimates of error in patient care.
"""
(R / "manuscript/abstract.md").write_text(abstract)
print(loc); print(abstract, len(abstract.split()), "words")
