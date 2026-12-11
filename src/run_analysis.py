"""Run the frozen analysis (first-answer parsing, as in the protocol) and the post hoc last-answer reparse, keeping separate outputs.
Only models with all 1,705 calls are analyzed. Outputs: results/confirm_summary_frozen.json and results/confirm_summary_reparsed.json."""
import json, re, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C, analyze as An

ROOT, SRC = C.ROOT, C.OUT
names = [m for m in An.MODELS if (SRC / f"{m}.jsonl").exists() and sum(1 for _ in open(SRC / f"{m}.jsonl")) == 1705]
print("complete models:", names)
An.MODELS = names
An.main()
shutil.copy(ROOT / "results/confirm_summary.json", ROOT / "results/confirm_summary_frozen.json")


def last(raw, cond):
    rx = {"explicit": r"TACHYCARDIA\W*\b(yes|no)\b", "recall": r"THRESHOLD\D{0,20}?(\d{2,3})"}.get(cond, r"CATEGORY\W*\b(green|amber|red)\b")
    m = re.findall(rx, raw, re.I)
    return m[-1].lower() if m else None


out = ROOT / "results/confirm_reparsed"
out.mkdir(exist_ok=True)
shutil.copy(SRC / "cases.json", out / "cases.json")
for n in names:
    for suffix in ("", "repeat_"):
        p = SRC / f"{suffix}{n}.jsonl"
        if p.exists():
            rows = [json.loads(l) for l in open(p)]
            for r in rows:
                r["answer"] = last(r["raw"], r["condition"])
            (out / f"{suffix}{n}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
C.OUT = out
print("\nPOST HOC (last answer in the output)")
An.main()
shutil.copy(ROOT / "results/confirm_summary.json", ROOT / "results/confirm_summary_reparsed.json")
shutil.copy(ROOT / "results/confirm_summary_frozen.json", ROOT / "results/confirm_summary.json")
