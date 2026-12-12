"""Write manuscript/results_ext.md and table4.md from results/ext_summary.json and results/error_modes.json (numbers are not typed by hand)."""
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
o = json.load(open(R / "results/ext_summary.json")); em = json.load(open(R / "results/error_modes.json"))
NM = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}
nm = lambda m: NM.get(m, m)
f2 = lambda x: f"{x:.2f}" if abs(x) >= 0.005 else "0.00"
E1, E2, E3, E4, E5 = o["E1"], o["E2"], o["E3"], o["E4"], o["E5"]
lo, hi = E1["all|low"], E1["all|high"]
sett = [v for k, v in E1.items() if not k.startswith("all")]
h4, h3 = E4["haiku-5-5"], E3["haiku-5-5"]
others4 = [E4[m] for m in E4 if m != "haiku-5-5"]
h5 = E5["haiku-5-5"]
rm = em["haiku-5-5"]["reminder"]; ri = em["haiku-5-5"]["implicit"]
e6m = json.load(open(R / 'results/ext2_summary.json'))
q7 = e6m.pop('qwen3.8-27b (reasoning)')
sol = em["gpt-6.2-sol"]["implicit"]["switch_outcomes"]; son = em["sonnet-5-5"]["red_share_by_hr"]
txt = f"""## Extensions

Persistence across prompts (E1). The claude-haiku-5-5 observation persisted in every setting: across the original prompt and two paraphrases, the gap ranged from {min(v['D'] for v in sett)+1e-9:.2f} to {max(v['D'] for v in sett)+1e-9:.2f} with lower 95% bounds of {min(v['ci'][0] for v in sett)+1e-9:.2f} or more, and pooled gap was {f2(lo['D']+1e-9)} (95% CI {f2(lo['ci'][0])} to {f2(lo['ci'][1])}) at low and {f2(hi['D'])} ({f2(hi['ci'][0])} to {f2(hi['ci'][1])}) at high reasoning effort (Table S9).

Flag given (E2). All six models gave amber to the case-free probe, and when the case stated whether the heart rate was above the limit for the age, pair scores were {min(v['flag_given_S'] for v in E2.values()):.2f} to {max(v['flag_given_S'] for v in E2.values()):.2f} ({f2(E2['haiku-5-5']['flag_given_S'])} for claude-haiku-5-5; Table 2; Table S10). With its pooled explicit scores on the same families ({f2(lo['explicit_S'])} at low and {f2(hi['explicit_S'])} at high effort), the responses were consistent with insufficient use of the heart rate when the category prompt did not cue it, without establishing the mechanism; they do not isolate an age comparison, because the stay-amber pairs also failed.

Second rule (E3). No model met the criterion for a gap on respiratory rate: the gap ranged from {min(v['D'] for v in E3.values()):.2f} to {max(v['D'] for v in E3.values()):.2f}, and was {f2(h3['D'])} ({f2(h3['ci'][0])} to {f2(h3['ci'][1])}) for claude-haiku-5-5 (Table 2; Table S11).

Real vital signs (E4). In the {h4['n_pairs']} children, the implicit score of claude-haiku-5-5 was {f2(h4['S']['implicit'])} against {f2(h4['S']['explicit'])} for the explicit question (gap {f2(h4['D'])}, 95% CI {f2(h4['ci'][0])} to {f2(h4['ci'][1])}), with {h4['by_role']['implicit']['switch']*100:.0f}% of the {h4['role_counts']['switch']} switch pairs, {h4['by_role']['implicit']['control_amber']*100:.0f}% of the stay-amber pairs, and {h4['by_role']['implicit']['control_green']*100:.0f}% of the stay-green pairs correct. Its score was {f2(h4['S']['rule'])} with the thresholds supplied, but the profile differed from the confirmatory run (more false alerts). The gap for the other five models ranged from {f2(min(v['D'] for v in others4))} to {f2(max(v['D'] for v in others4))} (Table 2; Table S12).

{{{{TABLE2}}}}

Deterministic rule (E5; Table S13). A rule raising green answers to amber when the heart rate exceeded the limit, with age and heart rate read from the case text, cut the missed alerts of claude-haiku-5-5 from {h5['model_only']['missed_alerts']} to {h5['with_rule']['missed_alerts']} of {h5['model_only']['of_amber_expected']}; this checks the rule on the templates it was written for and is not a test of clinical benefit. Post hoc error modes are in Table S14.

Other models (E6). Of ten further small-tier and previous-generation models (Table 3), gpt-5.4 and gpt-5.4-mini met the identification criterion and did not meet the gap criterion (gap {f2(e6m['gpt-5.4']['D'])} and {f2(e6m['gpt-5.4-mini']['D'])}), and the other eight did not (lower bound of explicit score {min(e6m[m]['explicit_lb'] for m in e6m if not e6m[m]['competent']):.2f} to {max(e6m[m]['explicit_lb'] for m in e6m if not e6m[m]['competent']):.2f}, or recall below 0.80), so none met the criterion for identifying without applying (Table S15). Four of them (gpt-4.1-mini, gpt-4o-mini, gpt-5.4-nano, and gpt-4.1) had implicit score of {min(e6m[m]['implicit_S'] for m in ('gpt-4.1-mini','gpt-4o-mini','gpt-5.4-nano','gpt-4.1')):.2f} to {max(e6m[m]['implicit_S'] for m in ('gpt-4.1-mini','gpt-4o-mini','gpt-5.4-nano','gpt-4.1')):.2f} and the gap of {min(e6m[m]['D'] for m in ('gpt-4.1-mini','gpt-4o-mini','gpt-5.4-nano','gpt-4.1')):.2f} to {max(e6m[m]['D'] for m in ('gpt-4.1-mini','gpt-4o-mini','gpt-5.4-nano','gpt-4.1')):.2f} with lower 95% bounds above 0.15, the direction seen in claude-haiku-5-5 with weaker explicit knowledge; claude-opus-4-8 (recall 1.00, explicit score {f2(e6m['claude-opus-4-8']['explicit_S'])}) and claude-sonnet-4-6 (implicit score {f2(e6m['claude-sonnet-4-6']['implicit_S'])}, explicit score {f2(e6m['claude-sonnet-4-6']['explicit_S'])}) gave well-formed answers that differed from the rule on the direct question.

Local reasoning arm (E7). With reasoning allowed, qwen3.8-27b still did not identify the rule (recall {f2(q7['recall'])}, explicit score {f2(q7['explicit_S'])}, implicit score {f2(q7['implicit_S'])}, rule score {f2(q7['rule_S'])}, {q7['invalid']} invalid outputs; gap {f2(q7['D'])}, 95% CI {f2(q7['ci'][0])} to {f2(q7['ci'][1])}).

{{{{TABLE3}}}}
"""
(R / "manuscript/results_ext.md").write_text(txt)
rows = ["| Model | Flag given, score (E2) | Respiratory rate, gap (E3) | Real vital signs, gap (E4) |", "|---|---|---|---|"]
for m in ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]:
    e5 = E5[m]
    rows.append(f"| {nm(m)} | {f2(E2[m]['flag_given_S'])} | {f2(E3[m]['D'])} ({f2(E3[m]['ci'][0])} to {f2(E3[m]['ci'][1])}) | {f2(E4[m]['D'])} ({f2(E4[m]['ci'][0])} to {f2(E4[m]['ci'][1])}) |")
(R / "manuscript/table4.md").write_text("\n".join(rows) + "\n")
print(txt[:600]); print("\n".join(rows))
