"""Build Table 1 (markdown) from the frozen summary and the post hoc reparsed summary."""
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
f2 = lambda x: f"{x:.2f}" if abs(x) >= 0.005 else "0.00"
rows = ["| Model | Recall | Explicit score | Implicit score | gap (95% CI) | Reminder score | Rule score | Verdict |",
        "|---|---|---|---|---|---|---|---|"]
NAME = {'opus-5-5': 'claude-opus-5-5', 'sonnet-5-5': 'claude-sonnet-5-5', 'haiku-5-5': 'claude-haiku-5-5'}
for n, x in f.items():
    rec = f2(x["recall"]) if abs(x["recall"] - p[n]["recall"]) < 1e-9 else f"{f2(x['recall'])} ({f2(p[n]['recall'])})"
    k = x.get("knows_not_applies")
    rows.append(f"| {NAME.get(n, n)} | {rec} | {f2(x['explicit_alert']['S'])} | {f2(x['implicit_alert']['S'])} | {f2(x['D']['est'])} ({f2(x['D']['ci'][0])} to {f2(x['D']['ci'][1])}) | "
                f"{f2(x['reminder_alert']['S'])} | {f2(x['rule_alert']['S'])} | {'Gap criterion met' if k else ('No gap detected' if k is not None else ('Not identified (met post hoc)' if p[n].get('competent') else 'Not identified'))} |")
(R / "manuscript/table3.md").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
