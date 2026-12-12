"""Table of E6 (other small-tier and previous-generation models) from results/ext2_summary.json -> manuscript/table5.md"""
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
s = json.load(open(R / "results/ext2_summary.json"))
order = ["gpt-5.4", "gpt-5.4-mini", "gpt-5.4-nano", "gpt-4.1", "gpt-4.1-mini", "gpt-4o", "gpt-4o-mini", "claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"]
f2 = lambda x: f"{x:.2f}" if abs(x) >= 0.005 else "0.00"
rows = ["| Model | Recall | Explicit score (lower bound) | Implicit score | Rule score | gap (95% CI) | Identification criterion |", "|---|---|---|---|---|---|---|"]
for m in order:
    v = s[m]
    rows.append(f"| {m} | {f2(v['recall'])} | {f2(v['explicit_S'])} ({f2(v['explicit_lb'])}) | {f2(v['implicit_S'])} | {f2(v['rule_S'])} | {f2(v['D'])} ({f2(v['ci'][0])} to {f2(v['ci'][1])}) | {'Met' if v['competent'] else 'Not met'} |")
(R / "manuscript/table5.md").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
