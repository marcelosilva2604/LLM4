"""Tables 1 (design example) and 2 (models) as markdown."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
R = C.ROOT
t1 = ["| Part | Item | Content | Expected answer |", "|---|---|---|---|",
      "| Pairs | Switch pair | 9 and 18 months, heart rate 155 | green, then amber |",
      "| Pairs | Stay-green control | 9 and 36 months, heart rate 125 | green, green |",
      "| Pairs | Stay-amber control | 9 and 36 months, heart rate 170 | amber, amber |",
      "| Conditions | Recall | Threshold in beats per minute for a child of a given age, no case | exact NICE threshold |",
      "| Conditions | Explicit | Does the child have tachycardia? (yes or no) | yes if above the threshold for the age |",
      "| Conditions | Implicit | Traffic light category, nothing said about age or heart rate | green or amber |",
      "| Conditions | Reminder | Category, with a note that the concerning heart rate depends on age | green or amber |",
      "| Conditions | Rule | Category, with the three thresholds supplied | green or amber |"]
(R / "manuscript/table1.md").write_text("\n".join(t1) + "\n")
NAME = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}
import run_ed as RE
rows = ["| Model | Access | Identifier | Settings |", "|---|---|---|---|"]
for m in ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]:
    api = m in C.CAPS
    ident = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}.get(m, m) if api else RE.MODELS[m]
    rows.append(f"| {NAME.get(m, m)} | {'Commercial API' if api else 'Local, Ollama, Q4_K_M'} | {ident} | {'Reasoning effort low, up to 4,000 tokens' if api else 'Temperature 0, up to 60 tokens'} |")
(R / "manuscript/table2.md").write_text("\n".join(rows) + "\n")
print("ok")
