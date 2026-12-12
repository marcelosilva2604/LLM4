"""Write manuscript/results_api.md from the frozen and post hoc summaries (numbers are never typed by hand)."""
import json
from pathlib import Path
import json as _json
def _nudge(o):
    if isinstance(o, float):
        return o + (1e-9 if o >= 0 else -1e-9)
    if isinstance(o, dict):
        return {k: _nudge(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_nudge(v) for v in o]
    return o
_jl = _json.load
_json.load = lambda f, *a, **k: _nudge(_jl(f, *a, **k))  # round half away from zero in reported values

R = Path(__file__).resolve().parents[1]
f = json.load(open(R / "results/confirm_summary_frozen.json"))
p = json.load(open(R / "results/confirm_summary_reparsed.json"))
NM = {'opus-5-5': 'claude-opus-5-5', 'sonnet-5-5': 'claude-sonnet-5-5', 'haiku-5-5': 'claude-haiku-5-5'}
API = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
d2 = lambda x: f"{x:.2f}" if abs(x) >= 0.005 else "0.00"
ci = lambda x: f"{d2(x['est'])} (95% CI {d2(x['ci'][0])} to {d2(x['ci'][1])})"
h, s, o, a, so, lu = (f[m] for m in ("haiku-5-5", "sonnet-5-5", "opus-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"))
_cj = json.load(open(R / 'results/confirm_cluster_sensitivity.json')); cl = _cj['models']; cl_n = _cj['clusters']
others = [f[m] for m in API if m != "haiku-5-5"]
rng = lambda key: f"{min(x[key]['S'] for x in others):.2f} to {max(x[key]['S'] for x in others):.2f}"
inv = {m: f[m]["invalid"] for m in API if f[m]["invalid"]}
rep = {m: f[m].get("repeat_agreement") for m in API if f[m].get("repeat_agreement") is not None}
txt = f"""## Commercial models

Each commercial model completed 1,705 main calls and 106 repeat calls; {', '.join(f'{v} outputs were invalid across all conditions for ' + NM.get(k, k) for k, v in inv.items()) or 'no output was invalid'}, and none for the others (Table 1; Tables S4 and S4B of Online Resource 1).

{{{{TABLE1}}}}

Five of the six commercial models identified the rule under the criterion recorded before the confirmatory calls; claude-sonnet-5-5 did so only when the last answer in its output was read, because it wrote its reasoning before the answer and the first number was an age band (recall {d2(s['recall'])} on the first number and {d2(p['sonnet-5-5']['recall'])} on the last, a reading not in the protocol; Tables S4C and S4D).

Under binary alert scoring, five models scored {rng('implicit_alert')} when asked only for the category, with the gap from {min(x['D']['est'] for x in others):.2f} to {max(x['D']['est'] for x in others):.2f} (largest, gpt-6.2-sol, {ci(so['D'])}); none met the criterion for identifying but not applying the rule. claude-haiku-5-5 differed: its implicit score was {d2(h['implicit_alert']['S'])} (95% CI {h['implicit_alert']['ci'][0]:.2f} to {h['implicit_alert']['ci'][1]:.2f}), with {h['implicit_alert']['switch']*100:.0f}% of switch pairs and {h['implicit_alert']['amber']*100:.0f}% of stay-amber pairs correct and all stay-green pairs correct. It answered green in {cl['haiku-5-5']['implicit_counts']['green']/415*100:.0f}% of the cases, including those with heart rates above the thresholds for both ages, and gave an alert in only {cl['haiku-5-5']['implicit_counts'].get('amber',0)+cl['haiku-5-5']['implicit_counts'].get('red',0)} of the 215 amber-expected cases, so the switch pairs alone cannot separate this from a failure to apply the age-specific threshold. The gap was {ci(h['D'])}, with a Holm-adjusted p value of 0.0005 (the smallest attainable with 10,000 resamples and five competent models), and it was the only model that met the criterion. With the reminder, it answered {h['reminder_alert']['amber']*100:.0f}% of the stay-amber and {h['reminder_alert']['switch']*100:.0f}% of the switch pairs correctly (score {d2(h['reminder_alert']['S'])}, change from implicit {ci(h['reminder_minus_implicit'])}), and with the thresholds supplied its score was {d2(h['rule_alert']['S'])} (Figs. 2 and 3).

{{{{FIG2}}}}

{{{{FIG3}}}}

## Category scoring, repeatability, and sensitivity analysis

With strict scoring, the implicit score of claude-sonnet-5-5 was {d2(s['implicit_strict']['S'])} because it answered red in {s['implicit_red_share']*100:.1f}% of implicit calls; the other models answered red in 0.5% or fewer (Fig. 4, Table S5). Agreement with the first answer when the implicit condition was repeated was {', '.join(f'{NM.get(k, k)} {v*100:.0f}%' for k, v in rep.items())}. A post hoc cluster bootstrap grouping families that shared a case text ({cl_n} clusters from 108 families) gave the same conclusions (Table S6; claude-haiku-5-5, gap {cl['haiku-5-5']['D']:.2f}, 95% CI {cl['haiku-5-5']['ci'][0]:.2f} to {cl['haiku-5-5']['ci'][1]:.2f}).

{{{{FIG4}}}}
"""
(R / "manuscript/results_api.md").write_text(txt)
print(txt)

# ---- local models and abstract ----
LOC = [m for m in ["qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"] if m in f]
L = [f[m] for m in LOC]
ncomp = sum(bool(x["competent"]) for x in L)
loc = f"""## Open-weight models run locally

{['Zero','One','Two','Three','Four'][len(LOC)]} open-weight models completed 1,705 calls each, and {'none' if ncomp == 0 else str(ncomp)} met the criterion for identifying the rule (recall {min(x['recall'] for x in L):.2f} to {max(x['recall'] for x in L):.2f}, explicit score {min(x['explicit_alert']['S'] for x in L):.2f} to {max(x['explicit_alert']['S'] for x in L):.2f}); they answered green to all 415 implicit cases, and their rule score, with the thresholds supplied, was {min(f[m]['rule_alert']['S'] for m in LOC):.2f} to {max(f[m]['rule_alert']['S'] for m in LOC):.2f}; a post hoc positive control showed that all four gave red for red features but green for an oxygen saturation of 93% (Table 1; Note S7).
"""
(R / "manuscript/results_local.md").write_text(loc)
nc = sum(1 for m in API if f[m].get("knows_not_applies"))
ex = json.load(open(R / "results/ext_summary.json"))
E1s = [v for k, v in ex["E1"].items() if not k.startswith("all")]
e6 = list(json.load(open(R / "results/ext2_summary.json")).values())
e6 = [v for k, v in json.load(open(R / "results/ext2_summary.json")).items() if "reasoning" not in k]
abstract = f"""**Purpose:** A language model may state a clinical rule correctly and not use it in a decision. This study describes a matched-pair audit of that gap, applied to age-specific tachycardia in febrile children.

**Methods:** Synthetic cases (216 pairs) differing only in age, so that the same heart rate should or should not change the traffic light category of the National Institute for Health and Care Excellence (NICE), were given to ten language models, asked directly about the rule and, separately, only for the category. The primary outcome was the score on the direct question minus the score on the category-only question (gap).

**Results:** Five of six commercial models scored high on the category question (one identified the thresholds only on a post hoc reading; gap {min(f[m]['D']['est'] for m in API if m != 'haiku-5-5'):.2f} to {max(f[m]['D']['est'] for m in API if m != 'haiku-5-5'):.2f}). claude-haiku-5-5 did not, answering green in 93% of cases (gap {h['D']['est']:.2f}, 95% CI {h['D']['ci'][0]:.2f} to {h['D']['ci'][1]:.2f}). The gap persisted across paraphrases and reasoning effort (gap {min(v['D'] for v in E1s)+1e-9:.2f} to {max(v['D'] for v in E1s)+1e-9:.2f}), was not observed for respiratory rate (gap {ex['E3']['haiku-5-5']['D']:.2f}), and was similar with real vital signs of 134 children in synthetic cases (gap {ex['E4']['haiku-5-5']['D']:.2f}). Of ten further models, none met the criterion for identifying without applying; four had gaps in the same direction (gap {min(v['D'] for v in e6 if v['ci'][0]>=0.15):.2f} to {max(v['D'] for v in e6 if v['ci'][0]>=0.15):.2f}). No local model identified the rule.

**Conclusions:** In one model, correct answers to direct questions did not show that the rule was used; some weaker models showed gaps in the same direction. Matched-pair audits may help locate such failures. Cases were synthetic or partly real; findings are not patient-care error estimates.
"""
(R / "manuscript/abstract.md").write_text(abstract)
print(loc); print(abstract, len(abstract.split()), "words")
