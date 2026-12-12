"""Build the supplementary material (PDF) from the design, results and logs. Portrait text and narrow tables; wide tables in landscape."""
import json, re, subprocess, sys, collections
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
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

R = C.ROOT
OUT = R / "manuscript/supplement"
OUT.mkdir(exist_ok=True)
d = C.design()
fz = json.load(open(R / "results/confirm_summary_frozen.json"))
rp = json.load(open(R / "results/confirm_summary_reparsed.json"))
MODELS = [m for m in ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"] if m in fz]
NAME = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}
nm = lambda m: NAME.get(m, m)


def esc(t):
    t = str(t)
    for a, b in [("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("#", "\\#"), ("_", "\\_"), ("$", "\\$"), ("{", "\\{"), ("}", "\\}"), ("~", "\\textasciitilde{}"), ("^", "\\^{}"), ("°", "$^\\circ$")]:
        t = t.replace(a, b)
    return t.replace("\n", "\\newline ")


def tex_table(caption, label, cols, header, rows, size="\\footnotesize"):
    spec = "".join(cols)
    s = [f"{size}", f"\\begin{{longtable}}{{{spec}}}", f"\\caption*{{\\textbf{{Table {label.split(chr(58))[1].upper()}.}} {caption}}}\\\\", "\\hline", " & ".join(header) + "\\\\", "\\hline", "\\endfirsthead", "\\hline",
         " & ".join(header) + "\\\\", "\\hline", "\\endhead", "\\hline", "\\endfoot"]
    s += [" & ".join(r) + "\\\\" for r in rows]
    s += ["\\end{longtable}", "\\normalsize"]
    return "\n".join(s).replace("-0.00 ", "0.00 ").replace("(-0.00", "(0.00")


f2 = lambda x: f"{x:.2f}" if abs(x) >= 0.005 else "0.00"
sec = []
# S1 prompts
sec.append("\\section*{S1. Case wordings and prompts}\nPlaceholders in braces are replaced by the age in months and the heart rate in beats per minute. Each case text was followed by one blank line and one condition prompt.\\par\\medskip")
rows = [[esc(k), esc(v)] for k, v in C.WORDINGS.items()]
sec.append(tex_table("Case wordings (two brief, b1 and b2; two long, l1 and l2).", "tab:s1a", ["p{1.2cm}", "p{13.6cm}"], ["Wording", "Text"], rows))
rows = [[esc(k), esc(v)] for k, v in C.CONDITIONS.items()] + [["recall", esc(C.RECALL)]]
sec.append(tex_table("Condition prompts. The recall prompt was sent without a case, once per age.", "tab:s1b", ["p{1.6cm}", "p{13.2cm}"], ["Condition", "Prompt"], rows))
# S2 families
fam = {}
for p in d["pairs"]:
    fam.setdefault(p["family"], {"type": p["type"], "role": p["role"], "ws": []})["ws"].append(p["wording"])
cases = {c["case"]: c for c in d["cases"]}
pf = {}
for p in d["pairs"]:
    pf[p["family"]] = (cases[p["young"]]["age_m"], cases[p["old"]]["age_m"], cases[p["young"]]["hr"])
rows = [[str(k), v["type"], esc(v["role"]), str(pf[k][0]), str(pf[k][1]), str(pf[k][2]), esc(" + ".join(v["ws"]))] for k, v in sorted(fam.items())]
sec.append("\\newpage\\section*{S2. Case families}\nA family is one age pair at one heart rate. Boundary type A compares under 12 months with 12 to 24 months, B compares 12 to 24 months with 2 to 5 years, and C compares under 12 months with 2 to 5 years. Switch families should change from green to amber with age; the others should not.\\par\\medskip")
sec.append(tex_table("The 108 families (216 pairs; each family in one brief and one long wording).", "tab:s2", ["r", "c", "l", "r", "r", "r", "l"], ["Family", "Type", "Role", "Younger (months)", "Older (months)", "Heart rate", "Wordings"], rows))
# S3 models
meta = {}
for m in MODELS:
    rr = [json.loads(l) for l in open(C.OUT / f"{m}.jsonl")]
    meta[m] = (rr[0]["utc"][:16], rr[-1]["utc"][:16], rr[0].get("model_returned"))
import run_ed as RE
rows = []
for m in MODELS:
    api = m in C.CAPS
    rows.append([esc(nm(m)), "API" if api else esc("Local (Ollama, Q4_K_M, Apple M4 Max 64 GB)"), esc(meta[m][2] or RE.MODELS[m]), "default sampling, reasoning effort low, up to 4,000 output tokens" if api else "temperature 0, seed 1001, up to 60 output tokens, one-line answer"])
sec.append("\\newpage\\section*{S3. Models and settings}")
sec.append(tex_table("Models, access, identifiers returned or used, and settings (all calls made in December 2026). Commercial models allowed no temperature setting under the effort control used; one response per case, plus one repeat of the implicit condition for one brief wording.", "tab:s3", ["l", "p{3.6cm}", "p{3.8cm}", "p{5.6cm}"], ["Model", "Access", "Identifier", "Settings"], rows))
# S4 full results (landscape)
rows = []
for m in MODELS:
    x = fz[m]
    cell = lambda k: f"{f2(x[k]['S'])} ({f2(x[k]['ci'][0])}-{f2(x[k]['ci'][1])})"
    rows.append([esc(nm(m)), f2(x["recall"]), cell("explicit_alert"), cell("implicit_alert"), cell("reminder_alert"), cell("rule_alert"), f"{f2(x['D']['est'])} ({f2(x['D']['ci'][0])}-{f2(x['D']['ci'][1])})",
                 f"{f2(x['implicit_strict']['S'])}", f"{x['implicit_red_share']*100:.1f}", str(x["invalid"]), f2(x.get("repeat_agreement") or float('nan')) if x.get("repeat_agreement") is not None else "-"])
sec.append("\\newpage\\begin{landscape}\\section*{S4. Results by model and condition}")
sec.append(tex_table("Pair score (amber or red counted as alert; 95\\% bootstrap CI) by condition; the gap is explicit minus implicit; strict implicit score counts red as incorrect; red is the share of implicit answers that were red; invalid answers are counted as incorrect; repeat is the agreement of a repeated implicit call for one brief wording (commercial models only).",
                     "tab:s4", ["l", "r", "l", "l", "l", "l", "l", "r", "r", "r", "r"], ["Model", "Recall", "Explicit score", "Implicit score", "Reminder score", "Rule score", "Gap", "Strict implicit score", "Red (\\%)", "Invalid", "Repeat"], rows))
comp = []
for m in MODELS:
    x = fz[m]
    comp.append([esc(nm(m)), f2(x["implicit_alert"]["switch"]), f2(x["implicit_alert"]["green"]), f2(x["implicit_alert"]["amber"]), f2(x["explicit_alert"]["switch"]), f2(x["explicit_alert"]["green"]), f2(x["explicit_alert"]["amber"]),
                 f2(x["implicit_alert_brief"]), f2(x["implicit_alert_long"]), f2(x["explicit_alert_brief"]), f2(x["explicit_alert_long"])])
sec.append(tex_table("Components of the score (share of pairs with both answers correct) and the score by narrative length.", "tab:s4b", ["l"] + ["r"] * 10,
                     ["Model", "Impl. switch", "Impl. green", "Impl. amber", "Expl. switch", "Expl. green", "Expl. amber", "Impl. brief", "Impl. long", "Expl. brief", "Expl. long"], comp))
# S5 reparsed
sec.append("\\newpage")
rows = []
for m in MODELS:
    a, b = fz[m], rp[m]
    rows.append([esc(nm(m)), f2(a["recall"]), f2(b["recall"]), f2(a["explicit_alert"]["S"]), f2(b["explicit_alert"]["S"]), f2(a["implicit_alert"]["S"]), f2(b["implicit_alert"]["S"]), f"{a['D']['est']:.2f}", f"{b['D']['est']:.2f}",
                 "Yes" if a.get("competent") else "No", "Yes" if b.get("competent") else "No"])
sec.append(tex_table("Post hoc reading of the last matching answer in each output instead of the first (not in the protocol). It changes the result only for claude-sonnet-5-5, which wrote its reasoning before the answer.", "tab:s4c",
                     ["l", "r", "r", "r", "r", "r", "r", "r", "r", "c", "c"], ["Model", "Recall first", "Recall last", "Expl. first", "Expl. last", "Impl. first", "Impl. last", "the gap first", "the gap last", "Identifies (first)", "Identifies (last)"], rows))
# S6 recall by band
band = lambda a: "Under 12 months" if a < 12 else ("12 to 24 months" if a < 24 else "2 to 5 years")
rows = []
for m in MODELS:
    A = {json.loads(l)["case"]: json.loads(l)["answer"] for l in open(C.OUT / f"{m}.jsonl") if json.loads(l)["condition"] == "recall"}
    cell = {}
    for b in ("Under 12 months", "12 to 24 months", "2 to 5 years"):
        ages = [a for a in d["ages"] if band(a) == b]
        cell[b] = f"{sum(A.get(f'recall_a{a}') is not None and int(A[f'recall_a{a}']) == C.threshold(a) for a in ages)}/{len(ages)}"
    rows.append([esc(nm(m))] + [cell[b] for b in ("Under 12 months", "12 to 24 months", "2 to 5 years")])
sec.append("\\newpage")
sec.append(tex_table("Number of ages for which the model gave the exact NICE threshold (first number after the label, as in the protocol).", "tab:s4d", ["l", "r", "r", "r"], ["Model", "Under 12 months", "12 to 24 months", "2 to 5 years"], rows))
cs = json.load(open(R / "results/confirm_cluster_sensitivity.json"))
rows = [[esc(nm(m)), f"{x['D']:.2f}", f"{x['ci'][0]:.2f} to {x['ci'][1]:.2f}", f"{fz[m]['D']['ci'][0]:.2f} to {fz[m]['D']['ci'][1]:.2f}"] for m, x in cs["models"].items()]
cluster_tab = (tex_table(f"Post hoc sensitivity analysis. Some case texts appear in more than one family; families sharing a text were grouped ({cs['clusters']} clusters from {cs['families']} families) and resampled together, 10,000 resamples. The gap is explicit minus implicit score; the last column repeats the interval of the main analysis.", "tab:s6", ["l", "r", "r", "r"], ["Model", "Gap", "95\\% CI, clusters", "95\\% CI, main analysis"], rows))
sec.append("\\newpage\\section*{S5 and S6. Category counts and cluster sensitivity}")
cats = ["green", "amber", "red", "None"]
rows = [[esc(nm(m))] + [str(x["implicit_counts"].get(c, 0)) for c in cats] for m, x in cs["models"].items()]
sec.append(tex_table("Implicit condition: number of the 415 case answers in each category (None is an invalid answer). Of the 415 cases, 215 should be amber and 200 green.", "tab:s5", ["l", "r", "r", "r", "r"], ["Model", "Green", "Amber", "Red", "Invalid"], rows))
sec.append(cluster_tab)
sec.append("\\end{landscape}")
# S7 deviations
log = (R / "docs/DECISIONS_LOG.md").read_text()
sec.append("\\newpage\\section*{Supplementary Note S7. Protocol, pilot, and changes}")
sec.append(esc("The confirmatory protocol (version 3), the case generator, and the analysis code were committed to a local version-control repository before any confirmatory call; the public repository was created afterwards, and the two extension addenda were published there before the corresponding calls. "
               "Two pilot rounds preceded it (72 synthetic cases in four conditions; four local models and claude-opus-5-5 in round 1; claude-sonnet-5-5 and claude-haiku-5-5, long narratives, and an exploratory run with brief reasoning allowed in round 2). Pilot cases and wordings were excluded from the confirmatory set.\n\n"
               "Changes after the pilot: (1) the primary outcome counts amber or red as an alert, because strict scoring penalized one model mainly for answering red, which lowers the apparent deficit; (2) a recall condition was added so that identifying the rule did not depend on a yes or no answer; "
               "(3) new case wordings and heart rate values were generated; (4) three OpenAI models were added to the Anthropic models of the pilot. The observation for claude-haiku-5-5 was first made in the pilot, and the confirmatory run tested it on new cases.\n\n"
               "Changes during the confirmatory run: the local runner was split into two processes (gemma3-27b and phi4-14b) to use available memory, with runs resuming from answered cases and no change to cases, prompts, parsing, or analysis. "
               "A post hoc reading of the last matching answer is reported in Table S4C. The protocol allowed an exploratory run with brief reasoning on local models in the confirmatory phase; it was not carried out in the confirmatory phase (a local reasoning arm was later run as E7, Table S15). An earlier pilot run with brief reasoning (all four local models planned) was stopped before completion, after one model and part of a second, and is not reported in the main results. For the local models under the supplied rule, the raw outputs were inspected, and a post hoc positive control was run (three cases with a stated non-heart-rate feature: red features, oxygen saturation of 93 percent, and no abnormal finding; same prompt and settings). All four local models answered red for the red case, green for the low saturation case, and green for the normal case, so they followed the format and gave a non-green category for red features but did not give amber for a low oxygen saturation. The chat template was not inspected separately. The raw outputs showed that the answers were well formed single lines (for example CATEGORY: green), so the failures were not truncation or parsing errors; they may reflect the one-line format."))
# ---- extensions S9-S14
ex = json.load(open(R / "results/ext_summary.json")); em = json.load(open(R / "results/error_modes.json"))
E1, E2, E3, E4, E5 = ex["E1"], ex["E2"], ex["E3"], ex["E4"], ex["E5"]
CM = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
extsec = ["\\newpage\\section*{S9 to S15. Extensions (E1 to E7)}\nThe extensions were specified in a written addendum made public before any extension call (docs/\\allowbreak PROTOCOL\\_EXTENSIONS.md, github.com/\\allowbreak marcelosilva2604/\\allowbreak LLM4) and a second addendum fixed E6 and E7 before their calls; E1 to E4 were run on the commercial models and E6 and E7 on further models, in December 2026.\\par\\medskip"]
rows = [[esc(k.split("|")[0].replace("orig", "original").replace("all", "all prompts")), esc(k.split("|")[1]), f2(v["explicit_S"]), f2(v["implicit_S"]), f2(v["D"]), f"{v['ci'][0]:.2f} to {v['ci'][1]:.2f}", "Yes" if v["reproduced"] else "No", str(v["n_calls"])] for k, v in E1.items()]
extsec.append(tex_table("E1. claude-haiku-5-5 on 36 families: explicit and implicit pair scores (amber or red counted as an alert), gap, family-clustered 95\\% CI (10,000 resamples), and whether the lower bound was at least 0.15, by prompt (original, paraphrase 1, paraphrase 2) and reasoning effort; three repetitions.", "tab:s9", ["l", "l", "r", "r", "r", "l", "c", "r"], ["Prompt", "Effort", "Explicit score", "Implicit score", "Gap", "95\\% CI", "Lower bound 0.15+", "Calls"], rows))
rows = [[esc(nm(m)), f2(E2[m]["flag_given_S"]), str(E2[m]["n_pairs"]), esc(", ".join(f"{k} {v}" for k, v in E2[m]["mapping_answers"].items()))] for m in CM]
extsec.append(tex_table("E2. Flag given: pair score when the case stated, correctly, whether the heart rate was above the limit for the age; mapping probe: answers to the case-free question of which category tachycardia for age indicates (three repetitions).", "tab:s10", ["l", "r", "r", "l"], ["Model", "Flag given, score", "Pairs", "Mapping probe answers"], rows))
rows = [[esc(nm(m)), f2(E3[m]["recall"]), f2(E3[m]["explicit_S"]), f2(E3[m]["implicit_S"]), f2(E3[m]["reminder_S"]), f2(E3[m]["rule_S"]), f"{E3[m]['D']:.2f} ({E3[m]['ci'][0]:.2f} to {E3[m]['ci'][1]:.2f})", str(E3[m]["invalid"])] for m in CM]
extsec.append(tex_table("E3. Respiratory rate (amber above 50 breaths per minute at 6 to 12 months and above 40 after 12 months), 36 families; recall is the share of ages with the exact threshold.", "tab:s11", ["l", "r", "r", "r", "r", "r", "l", "r"], ["Model", "Recall", "Explicit score", "Implicit score", "Reminder score", "Rule score", "gap (95\\% CI)", "Invalid"], rows))
rows = [[esc(nm(m)), f2(E4[m]["S"]["explicit"]), f2(E4[m]["S"]["implicit"]), f2(E4[m]["S"]["rule"]), f"{E4[m]['D']:.2f} ({E4[m]['ci'][0]:.2f} to {E4[m]['ci'][1]:.2f})", f2(E4[m]["by_role"]["implicit"]["switch"]), f2(E4[m]["by_role"]["implicit"]["control_green"]), f2(E4[m]["by_role"]["implicit"]["control_amber"])] for m in CM]
rc = E4[CM[0]]["role_counts"]
extsec.append(tex_table(f"E4. Real vital signs (2022 NHAMCS emergency department public-use file): {E4[CM[0]]['n_pairs']} children aged 1 to 4 years with temperature of 38.0 C or more; each child with the real age and a counterfactual age. Pairs by role: switch {rc['switch']}, stay-green {rc['control_green']}, stay-amber {rc['control_amber']}. Implicit columns give the share of pairs with both answers correct by role. Natural-mix accuracy (all pairs weighted equally) for the explicit and implicit conditions: "+"; ".join(f"{nm(m)} {E4[m]['natural_accuracy']['explicit']:.2f} and {E4[m]['natural_accuracy']['implicit']:.2f}" for m in CM)+".", "tab:s12", ["l", "r", "r", "r", "l", "r", "r", "r"], ["Model", "Explicit score", "Implicit score", "Rule score", "gap (95\\% CI)", "Impl. switch", "Impl. green", "Impl. amber"], rows))
ALLM = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]
rows = [[esc(nm(m)), str(E5[m]["model_only"]["missed_alerts"]), str(E5[m]["with_rule"]["missed_alerts"]), str(E5[m]["model_only"]["false_alerts"]), str(E5[m]["with_rule"]["false_alerts"]), str(E5[m]["model_only"]["strict_category_errors"]), str(E5[m]["with_rule"]["strict_category_errors"]), str(E5[m]["with_rule"]["review"])] for m in ALLM]
extsec.append(tex_table(f"E5. Deterministic rule on the confirmatory implicit answers (415 cases: 215 amber expected, 200 green expected). Extraction of age and heart rate from the case text was correct in {E5['extraction_correct']} texts. The final category is the model's category raised to amber when the heart rate exceeds the limit for the age; answers that could not be read are routed to review. False alerts are case texts, not pairs: five case texts of gpt-6.2-sol produced eight over-alerted younger children in the pair analysis because case texts are shared across families.", "tab:s13", ["l", "r", "r", "r", "r", "r", "r", "r"], ["Model", "Missed, alone", "Missed, rule", "False, alone", "False, rule", "Strict err., alone", "Strict err., rule", "Review"], rows, size="\\scriptsize"))
rows = []
for m in CM:
    i, r_ = em[m]["implicit"], em[m]["reminder"]
    rows.append([esc(nm(m)), esc(", ".join(f"{k} {v}" for k, v in i["switch_outcomes"].items())), esc(" / ".join(r_["correct_by_boundary"].get(k, "-") for k in "ABC")), esc(" / ".join(r_["older_child_alerted_by_age"].get(k, "-") for k in ("12 to 24 months", "26 to 59 months"))), esc(" / ".join(em[m]["red_share_by_hr"].get(k, "-") for k in ("160 or less", "161 to 175", "above 175")))])
extsec.append(tex_table("Error modes (post hoc). Switch outcomes in the implicit condition (72 pairs; older missed means neither child alerted; younger over-alerted means both alerted); with the reminder, switch pairs correct by boundary type A (under 12 against 12 to 24 months), B (12 to 24 months against 2 to 5 years), and C (under 12 months against 2 to 5 years); with the reminder, the older child alerted when 12 to 24 months old and when 26 to 59 months old; red answers among amber-expected implicit cases with heart rate 160 or less, 161 to 175, and above 175. Unreadable answers are treated as no alert here, whereas the main analysis counts them as incorrect, so counts can differ by a pair (for example claude-sonnet-5-5, 69 and 68 of 72).", "tab:s14", ["l", "p{3.2cm}", "l", "l", "l"], ["Model", "Switch outcomes", "Correct by boundary A/B/C", "Older alerted by age", "Red by heart rate"], rows))
e6 = json.load(open(R / "results/ext2_summary.json"))
EFF = {"claude-opus-4-8": "low", "claude-sonnet-4-6": "low", "gpt-5.4": "low", "gpt-5.4-mini": "low", "gpt-5.4-nano": "low", "qwen3.8-27b (reasoning)": "thinking"}
rows = [[esc(m), EFF.get(m, "default"), f2(v["recall"]), f2(v["explicit_S"]), f"{v['explicit_lb']:.2f}", f2(v["implicit_S"]), f2(v["rule_S"]), f"{v['D']:.2f} ({v['ci'][0]:.2f} to {v['ci'][1]:.2f})", "Met" if v["competent"] else "Not met", "Yes" if v["gap"] else "No", str(v["invalid"])] for m, v in e6.items()]
extsec.append(tex_table("E6 and E7. Further small-tier and previous-generation models (E6; roster fixed by a rule before any call) and the local model with reasoning allowed (E7, qwen3.8-27b) on 36 families, 261 calls each. Explicit score lb is the lower 95\\% bound; the identification criterion required it and the recall to be at least 0.80; a gap required identification and a lower bound of the gap of at least 0.15. The last answer in each output was read. Sampling for E7: temperature 0.6, top-p 0.95, top-k 20 (temperature 0 produced repetition loops in test calls).", "tab:s15", ["l", "l", "r", "r", "r", "r", "r", "l", "c", "c", "r"], ["Model", "Effort", "Recall", "Explicit score", "Expl. lb", "Implicit score", "Rule score", "gap (95\\% CI)", "Ident.", "Gap", "Inv."], rows, size="\\scriptsize\\setlength{\\tabcolsep}{2pt}"))
(OUT / "ext_section.tex").write_text("\n\n".join(extsec))
(OUT / "supplement.tex").write_text("""\\documentclass[10pt,a4paper]{article}
\\emergencystretch=4em
\\usepackage[utf8]{inputenc}\\usepackage[T1]{fontenc}\\usepackage{lmodern}\\usepackage[margin=2cm]{geometry}\\usepackage{longtable}\\usepackage{pdflscape}\\usepackage{array}\\usepackage{caption}\\usepackage{hyperref}
\\captionsetup{font=small,labelfont=bf}\\setlength{\\tabcolsep}{4pt}\\renewcommand{\\arraystretch}{1.15}\\setlength{\\parindent}{0pt}
\\begin{document}
\\begin{center}{\\Large\\bfseries Online Resource 1}\\\\[4pt]{\\large Stating versus applying age-specific vital sign thresholds: a matched-pair audit of language models in febrile children}\\\\[4pt]Supplementary material\\end{center}
\\vspace{6pt}\\noindent Contents: S1 case wordings and prompts; S2 case families; S3 models and settings; S4 results by model and condition, with post hoc last-answer reading (S4C) and recall by age band (S4D); S5 and S6 category counts and cluster sensitivity; S7 protocol, pilot, and changes; S8 TRIPOD-LLM checklist; S9 to S15 extensions (persistence across prompts, flag given, respiratory rate, real vital signs, deterministic rule, error modes, further models and the local reasoning arm).\\par\\medskip
""" + "\n\n".join(sec) + ("\n\n" + (OUT / "tripod_section.tex").read_text() if (OUT / "tripod_section.tex").exists() else "") + "\n\n" + (OUT / "ext_section.tex").read_text() + "\n\\end{document}\n")
r = subprocess.run(["latexmk", "-g", "-pdf", "-pvc-", "-view=none", "-interaction=nonstopmode", "-halt-on-error", "supplement.tex"], cwd=OUT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
print("latexmk exit", r.returncode); print(r.stdout[-600:] if r.returncode else "ok")
