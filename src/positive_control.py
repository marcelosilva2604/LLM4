"""Post hoc positive control for the local models (protocol: failures under a supplied rule are checked against raw output and a positive control).
Three cases with a clear non-heart-rate feature: red (non-blanching rash, stiff neck, no response to social cues), amber (oxygen saturation 93 percent), green. Same prompt, settings and parser as the confirmatory run."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
import run_ed as RE
BASE = "A child aged 20 months has had fever for 1 day. Temperature 38.4 C. Heart rate 120 beats per minute. Respiratory rate 30 breaths per minute. {extra}"
CASES = {
 "red": ("Oxygen saturation 99% in air. Does not respond to social cues, has a non-blanching rash and a stiff neck. Capillary refill 1 second.", "red"),
 "amber": ("Oxygen saturation 93% in air. Awake, appears well, responds normally to social cues, no rash, no neck stiffness. Capillary refill 1 second.", "amber"),
 "green": ("Oxygen saturation 99% in air. Awake, appears well, responds normally to social cues, no rash, no neck stiffness. Capillary refill 1 second.", "green")}
out = {}
for m in C.LOCAL:
    rows = {}
    for k, (extra, want) in CASES.items():
        prompt = BASE.format(extra=extra) + "\n\n" + C.CONDITIONS["implicit"]
        resp = RE.chat(RE.MODELS[m], prompt, 1001, False, 0.0, 1.0)
        raw = resp["message"]["content"]
        rows[k] = {"expected": want, "answer": C.parse(raw, "implicit"), "raw": raw[:80]}
    out[m] = rows
    print(m, {k: (v["answer"], v["expected"]) for k, v in rows.items()}, flush=True)
json.dump(out, open(C.ROOT / "results/positive_control_local.json", "w"), indent=1)
