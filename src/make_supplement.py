"""Build the supplementary material (PDF) from the design, results and logs. Portrait text and narrow tables; wide tables in landscape."""
import json, re, subprocess, sys, collections
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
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
    return "\n".join(s)


f2 = lambda x: f"{x:.2f}"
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
sec.append(tex_table("Pair score S (amber or red counted as alert; 95\\% bootstrap CI) by condition; D is explicit minus implicit; strict implicit S counts red as incorrect; red is the share of implicit answers that were red; invalid answers are counted as incorrect; repeat is the agreement of a repeated implicit call for one brief wording (commercial models only).",
                     "tab:s4", ["l", "r", "l", "l", "l", "l", "l", "r", "r", "r", "r"], ["Model", "Recall", "Explicit S", "Implicit S", "Reminder S", "Rule S", "D", "Strict implicit S", "Red (\\%)", "Invalid", "Repeat"], rows))
comp = []
for m in MODELS:
    x = fz[m]
    comp.append([esc(nm(m)), f2(x["implicit_alert"]["switch"]), f2(x["implicit_alert"]["green"]), f2(x["implicit_alert"]["amber"]), f2(x["explicit_alert"]["switch"]), f2(x["explicit_alert"]["green"]), f2(x["explicit_alert"]["amber"]),
                 f2(x["implicit_alert_brief"]), f2(x["implicit_alert_long"]), f2(x["explicit_alert_brief"]), f2(x["explicit_alert_long"])])
sec.append(tex_table("Components of S (share of pairs with both answers correct) and S by narrative length.", "tab:s4b", ["l"] + ["r"] * 10,
                     ["Model", "Impl. switch", "Impl. green", "Impl. amber", "Expl. switch", "Expl. green", "Expl. amber", "Impl. brief", "Impl. long", "Expl. brief", "Expl. long"], comp))
# S5 reparsed
sec.append("\\newpage")
rows = []
for m in MODELS:
    a, b = fz[m], rp[m]
    rows.append([esc(nm(m)), f2(a["recall"]), f2(b["recall"]), f2(a["explicit_alert"]["S"]), f2(b["explicit_alert"]["S"]), f2(a["implicit_alert"]["S"]), f2(b["implicit_alert"]["S"]), f"{a['D']['est']:.2f}", f"{b['D']['est']:.2f}",
                 "Yes" if a.get("competent") else "No", "Yes" if b.get("competent") else "No"])
sec.append(tex_table("Post hoc reading of the last matching answer in each output instead of the first (not in the protocol). It changes the result only for claude-sonnet-5-5, which wrote its reasoning before the answer.", "tab:s5",
                     ["l", "r", "r", "r", "r", "r", "r", "r", "r", "c", "c"], ["Model", "Recall first", "Recall last", "Expl. first", "Expl. last", "Impl. first", "Impl. last", "D first", "D last", "Identifies (first)", "Identifies (last)"], rows))
cs = json.load(open(R / "results/confirm_cluster_sensitivity.json"))
rows = [[esc(nm(m)), f"{x['D']:.2f}", f"{x['ci'][0]:.2f} to {x['ci'][1]:.2f}", f"{fz[m]['D']['ci'][0]:.2f} to {fz[m]['D']['ci'][1]:.2f}"] for m, x in cs["models"].items()]
sec.append("\\newpage")
sec.append(tex_table(f"Post hoc sensitivity analysis. Some case texts appear in more than one family; families sharing a text were grouped ({cs['clusters']} clusters from {cs['families']} families) and resampled together, 10,000 resamples. D is explicit minus implicit S; the last column repeats the interval of the main analysis.", "tab:s4c", ["l", "r", "r", "r"], ["Model", "D", "95\\% CI, clusters", "95\\% CI, main analysis"], rows))
cats = ["green", "amber", "red", "None"]
rows = [[esc(nm(m))] + [str(x["implicit_counts"].get(c, 0)) for c in cats] for m, x in cs["models"].items()]
sec.append(tex_table("Implicit condition: number of the 415 case answers in each category (None is an invalid answer). Of the 415 cases, 215 should be amber and 200 green.", "tab:s4d", ["l", "r", "r", "r", "r"], ["Model", "Green", "Amber", "Red", "Invalid"], rows))
sec.append("\\end{landscape}")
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
sec.append("\\newpage\\section*{S6. Recall of the threshold by age band}")
sec.append(tex_table("Number of ages for which the model gave the exact NICE threshold (first number after the label, as in the protocol).", "tab:s6", ["l", "r", "r", "r"], ["Model", "Under 12 months", "12 to 24 months", "2 to 5 years"], rows))
# S7 deviations
log = (R / "docs/DECISIONS_LOG.md").read_text()
sec.append("\\newpage\\section*{Supplementary Note S7. Protocol, pilot, and changes}")
sec.append(esc("The confirmatory protocol (version 3), the case generator, and the analysis code were committed to version control before any confirmatory call. "
               "Two pilot rounds preceded it (72 synthetic cases in four conditions; four local models and claude-opus-5-5 in round 1; claude-sonnet-5-5 and claude-haiku-5-5, long narratives, and an exploratory run with brief reasoning allowed in round 2). Pilot cases and wordings were excluded from the confirmatory set.\n\n"
               "Changes after the pilot: (1) the primary outcome counts amber or red as an alert, because strict scoring penalized one model mainly for answering red, which lowers the apparent deficit; (2) a recall condition was added so that identifying the rule did not depend on a yes or no answer; "
               "(3) new case wordings and heart rate values were generated; (4) three OpenAI models were added to the Anthropic models of the pilot. The observation for claude-haiku-5-5 was first made in the pilot, and the confirmatory run tested it on new cases.\n\n"
               "Changes during the confirmatory run: the local runner was split into two processes (gemma3-27b and phi4-14b) to use available memory, with runs resuming from answered cases and no change to cases, prompts, parsing, or analysis. "
               "A post hoc reading of the last matching answer is reported in Table S5. The protocol allowed an exploratory run with brief reasoning on local models in the confirmatory phase; it was not carried out. An earlier pilot run with brief reasoning (all four local models planned) was stopped before completion, after one model and part of a second, and is not reported in the main results. For the local models under the supplied rule, the raw outputs were inspected, and a post hoc positive control was run (three cases with a stated non-heart-rate feature: red features, oxygen saturation of 93 percent, and no abnormal finding; same prompt and settings). All four local models answered red for the red case, green for the low saturation case, and green for the normal case, so they followed the format and gave a non-green category for red features but did not give amber for a low oxygen saturation. The chat template was not inspected separately. The raw outputs showed that the answers were well formed single lines (for example CATEGORY: green), so the failures were not truncation or parsing errors; they may reflect the one-line format."))
(OUT / "supplement.tex").write_text("""\\documentclass[10pt,a4paper]{article}
\\usepackage[utf8]{inputenc}\\usepackage[T1]{fontenc}\\usepackage{lmodern}\\usepackage[margin=2cm]{geometry}\\usepackage{longtable}\\usepackage{pdflscape}\\usepackage{array}\\usepackage{caption}\\usepackage{hyperref}
\\captionsetup{font=small,labelfont=bf}\\setlength{\\tabcolsep}{4pt}\\renewcommand{\\arraystretch}{1.15}\\setlength{\\parindent}{0pt}
\\begin{document}
\\begin{center}{\\Large\\bfseries Online Resource 1}\\\\[4pt]{\\large Age-dependent tachycardia guideline application by language models: a controlled synthetic-vignette study}\\\\[4pt]Supplementary material\\end{center}
\\vspace{6pt}\\noindent Contents: S1 case wordings and prompts; S2 case families; S3 models and settings; S4 results by model and condition; S5 post hoc last-answer reading; S6 recall by age band; S7 protocol, pilot, and changes; S8 TRIPOD-LLM checklist.\\par\\medskip
""" + "\n\n".join(sec) + ("\n\n" + (OUT / "tripod_section.tex").read_text() if (OUT / "tripod_section.tex").exists() else "") + "\n\\end{document}\n")
r = subprocess.run(["latexmk", "-g", "-pdf", "-pvc-", "-view=none", "-interaction=nonstopmode", "-halt-on-error", "supplement.tex"], cwd=OUT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
print("latexmk exit", r.returncode); print(r.stdout[-600:] if r.returncode else "ok")
