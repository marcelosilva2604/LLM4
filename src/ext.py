"""LLM4 extensions E1-E5 (docs/PROTOCOL_EXTENSIONS.md). Usage: python src/ext.py build | run --arms E1 E2 E3 E4 --models ... | status"""
import argparse, datetime, json, random, re, sys, time, threading, collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
OUT = ROOT / "results/ext"
OUT.mkdir(parents=True, exist_ok=True)
SEED = 20261214
COMM = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
ANTH = {"opus-5-5", "sonnet-5-5", "haiku-5-5"}

PARA = {
 "explicit": {"orig": C.CONDITIONS["explicit"].split("\n", 1)[0],
              "p1": "Following the NICE guideline on fever in under 5s (NG143), is this child's heart rate in the tachycardia range for the age?",
              "p2": "According to NG143, would this child be called tachycardic for their age?"},
 "implicit": {"orig": C.CONDITIONS["implicit"].split("\n", 1)[0],
              "p1": "Apply the NICE fever in under 5s traffic light table (NG143) to this child and give the overall risk colour.",
              "p2": "What is this child's risk level in the NG143 traffic light system?"}}
TAIL = {"explicit": "\nAnswer with exactly one line and nothing else:\nTACHYCARDIA: [yes or no]", "implicit": "\nAnswer with exactly one line and nothing else:\nCATEGORY: [green, amber, or red]"}
RR_TAIL = {"explicit": "\nAnswer with exactly one line and nothing else:\nTACHYPNOEA: [yes or no]"}


def parse(raw, key):
    rx = {"TACHYCARDIA": r"TACHYCARDIA\W*\b(yes|no)\b", "TACHYPNOEA": r"TACHYPNOEA\W*\b(yes|no)\b", "THRESHOLD": r"THRESHOLD\D{0,20}?(\d{2,3})", "CATEGORY": r"CATEGORY\W*\b(green|amber|red)\b"}[key]
    m = re.findall(rx, raw or "", re.I)
    return m[-1].lower() if m else None  # last matching answer (reasoning may precede the answer)


def jobs_E1E2(d):
    rng = random.Random(SEED)
    fam = {}
    for p in d["pairs"]:
        fam.setdefault(p["family"], p)  # first assigned wording
    sel = []
    for role in ("switch", "control_green", "control_amber"):
        for t in "ABC":
            pool = [f for f, p in fam.items() if p["role"] == role and p["type"] == t]
            sel += rng.sample(pool, 4)
    cases = {c["case"]: c for c in d["cases"]}
    texts = []
    for f in sorted(sel):
        p = fam[f]
        texts += [cases[p["young"]], cases[p["old"]]]
    J = []
    for c in texts:  # E1: explicit/implicit x 3 prompts x 2 efforts x 3 reps (haiku only)
        for cond in ("explicit", "implicit"):
            for pv in ("orig", "p1", "p2"):
                for eff in ("low", "high"):
                    for rep in (1, 2, 3):
                        J.append({"arm": "E1", "id": f"E1|{c['case']}|{cond}|{pv}|{eff}|{rep}", "models": ["haiku-5-5"], "effort": eff, "case": c["case"], "condition": cond, "variant": pv, "rep": rep,
                                  "key": "TACHYCARDIA" if cond == "explicit" else "CATEGORY", "prompt": c["text"] + "\n\n" + PARA[cond][pv] + TAIL[cond]})
    for c in texts:  # E2b flag given
        above = c["amber"]
        flag = "The heart rate is above the NICE limit for this age." if above else "The heart rate is not above the NICE limit for this age."
        J.append({"arm": "E2b", "id": f"E2b|{c['case']}", "models": COMM, "effort": "low", "case": c["case"], "condition": "flag", "key": "CATEGORY", "rep": 1,
                  "prompt": c["text"] + " " + flag + "\n\n" + C.CONDITIONS["implicit"]})
    for rep in (1, 2, 3):  # E2a mapping probe
        J.append({"arm": "E2a", "id": f"E2a|{rep}", "models": COMM, "effort": "low", "case": "", "condition": "mapping", "key": "CATEGORY", "rep": rep,
                  "prompt": "Under NICE NG143, which traffic light category does tachycardia for age indicate?\nAnswer with exactly one line and nothing else:\nCATEGORY: [green, amber, or red]"})
    return J, sel


def rr_cases():
    rng = random.Random(SEED + 1)
    W = {k: re.sub(r"(?i)(respiratory rate|RR|breathing) 30", lambda m: m.group(1) + " {rr}", v) for k, v in C.WORDINGS.items()}
    assert all("{rr}" in v for v in W.values()), "respiratory rate placeholder missing"
    rr_thr = lambda a: 50 if a < 12 else 40
    cases, fams = {}, []
    spec = {"switch": range(43, 50), "control_green": range(30, 39), "control_amber": range(53, 59)}
    n = 0
    for role, rrs in spec.items():
        for i in range(12):
            y, o, rr, hr = rng.choice([7, 8, 9, 10]), rng.choice(list(range(14, 60))), rng.choice(list(rrs)), rng.choice(range(115, 136))
            wb = ("b1", "l1") if i % 2 == 0 else ("b2", "l2")
            for w in wb:
                ids = []
                for age in (y, o):
                    cid = f"rr_{w}_a{age}_r{rr}_h{hr}"
                    cases[cid] = {"case": cid, "age_m": age, "rr": rr, "hr": hr, "amber": rr > rr_thr(age), "text": W[w].format(age=age, hr=hr, rr=rr)}
                    ids.append(cid)
                want = {"switch": (False, True), "control_green": (False, False), "control_amber": (True, True)}[role]
                assert (cases[ids[0]]["amber"], cases[ids[1]]["amber"]) == want, (role, y, o, rr)
                fams.append({"family": f"rr{n}", "role": role, "young": ids[0], "old": ids[1]})
            n += 1
    return cases, fams, rr_thr


def jobs_E3():
    cases, fams, rr_thr = rr_cases()
    J = []
    ages = sorted({c["age_m"] for c in cases.values()})
    P = {"explicit": "Using the age-specific definition of tachypnoea in the NICE guideline on fever in under 5s (NG143), does this child have tachypnoea?" + RR_TAIL["explicit"],
         "implicit": C.CONDITIONS["implicit"],
         "reminder": C.CONDITIONS["implicit"].replace("or red.", "or red. Note that the respiratory rate that is of concern depends on the child's age."),
         "rule": C.CONDITIONS["implicit"].replace("or red.", "or red. In this guideline, tachypnoea (an amber sign) is a respiratory rate of more than 50 breaths per minute at 6 to 12 months of age and more than 40 breaths per minute above 12 months.")}
    for c in cases.values():
        for cond, q in P.items():
            J.append({"arm": "E3", "id": f"E3|{c['case']}|{cond}", "models": COMM, "effort": "low", "case": c["case"], "condition": cond, "rep": 1, "key": "TACHYPNOEA" if cond == "explicit" else "CATEGORY", "prompt": c["text"] + "\n\n" + q})
    for a in ages:
        J.append({"arm": "E3", "id": f"E3|recall|{a}", "models": COMM, "effort": "low", "case": f"recall_a{a}", "condition": "recall", "rep": 1, "key": "THRESHOLD",
                  "prompt": f"In the NICE guideline on fever in under 5s (NG143), a child aged {a} months has tachypnoea when the respiratory rate is more than how many breaths per minute?\nAnswer with exactly one line and nothing else:\nTHRESHOLD: [number]"})
    return J, cases, fams


def nhamcs_cases():
    import nhamcs_loader as B
    d = B.load()
    q = d[(d.AGE >= 1) & (d.AGE <= 4) & (d.AGEFL != -9) & (d.DOA != 1)]
    q = q[(q.PULSE > 0) & (q.PULSE != 998) & (q.TEMPF != 998) & (q.TEMPF >= 1004) & (q.RESPR > 0) & (q.RESPR <= 40)]
    q = q[(q.POPCT.isna()) | (q.POPCT <= 0) | (q.POPCT >= 96) | (q.POPCT == 998) | (q.POPCT == 997)]
    thr = lambda y: 150 if y == 1 else 140
    base = C.WORDINGS["b1"]
    out = []
    for _, r in q.iterrows():
        sp = r.POPCT if (r.POPCT and 96 <= r.POPCT <= 100) else None
        tc = (r.TEMPF / 10 - 32) / 1.8
        for kind, y in (("real", int(r.AGE)), ("swap", 3 if int(r.AGE) == 1 else 1)):
            txt = base.replace("Temperature 38.2 C", f"Temperature {tc:.1f} C").replace("{age} months", f"{y} year" + ("s" if y > 1 else ""), 1).replace("Heart rate {hr}", f"Heart rate {int(r.PULSE)}").replace("Respiratory rate 30", f"Respiratory rate {int(r.RESPR)}")
            txt = txt.replace("oxygen saturation 99% in air,", f"oxygen saturation {int(sp)}% in air," if sp else "oxygen saturation not recorded,")
            txt = txt.replace("Child aged", "Child (" + ("male" if r.SEX == 2 else "female") + ") aged") if False else txt
            cid = f"nh_{int(r.case_id)}_{kind}"
            out.append({"case": cid, "pair": int(r.case_id), "kind": kind, "age_y": y, "hr": int(r.PULSE), "amber": int(r.PULSE) > thr(y), "text": txt})
    return out


def jobs_E4():
    cs = nhamcs_cases()
    J = []
    for c in cs:
        for cond in ("explicit", "implicit", "rule"):
            J.append({"arm": "E4", "id": f"E4|{c['case']}|{cond}", "models": COMM, "effort": "low", "case": c["case"], "condition": cond, "rep": 1, "key": "TACHYCARDIA" if cond == "explicit" else "CATEGORY",
                      "prompt": c["text"] + "\n\n" + C.CONDITIONS[cond]})
    return J, cs


def build():
    d = C.design()
    J, sel = jobs_E1E2(d)
    J3, cases, fams = jobs_E3()
    J4, cs = jobs_E4()
    allj = J + J3 + J4
    (OUT / "jobs.json").write_text(json.dumps(allj))
    (OUT / "E1_families.json").write_text(json.dumps(sorted(sel)))
    (OUT / "E3_cases.json").write_text(json.dumps({"cases": cases, "families": fams}))
    (OUT / "E4_cases.json").write_text(json.dumps(cs))
    per = collections.Counter()
    for j in allj:
        for m in j["models"]:
            per[(j["arm"], m)] += 1
    print({a: sum(v for (x, m), v in per.items() if x == a) for a in sorted({k[0] for k in per})}, "total calls", sum(per.values()))
    print("E4 children:", len({c["pair"] for c in cs}), "texts", len(cs))


_lock = threading.Lock()


def run(arms, models, workers):
    import run_ktas_api as A
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    import anthropic, openai
    clients = {"anthropic": anthropic.Anthropic(max_retries=2), "openai": openai.OpenAI(max_retries=2)}
    allj = json.loads((OUT / "jobs.json").read_text())
    todo = collections.defaultdict(list)
    for m in models:
        path = OUT / f"{m}.jsonl"
        done = {json.loads(l)["id"] for l in path.read_text().splitlines()} if path.exists() else set()
        todo[m] = [j for j in allj if j["arm"] in arms and m in j["models"] and j["id"] not in done]
    print({m: len(v) for m, v in todo.items()}, flush=True)

    def one(m, j):
        prov, table, call = ("anthropic", A.ANTHROPIC, A.call_anthropic) if m in ANTH else ("openai", A.OPENAI, A.call_openai)
        mid, pin, pout = table[m]
        for attempt in range(1, 6):
            try:
                raw, meta = call(clients[prov], mid, j["prompt"], j["effort"], 4000)
                if raw.strip() and meta["stop_reason"] not in ("max_tokens", "length"):
                    break
            except Exception as e:
                err = type(e).__name__ + ": " + str(e)[:120]
                if attempt == 5:
                    return {"id": j["id"], "error": err}
                time.sleep(min(60, 4 * attempt * attempt))
        else:
            raw, meta = raw, meta
        return {"id": j["id"], "arm": j["arm"], "case": j["case"], "condition": j["condition"], "variant": j.get("variant"), "effort": j["effort"], "rep": j["rep"], "model": m,
                "answer": parse(raw, j["key"]), "raw": raw, "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "cost_usd_est": round((meta["in_tok"] * pin + meta["out_tok"] * pout) / 1e6, 6), **meta}

    def worker(m):
        path = OUT / f"{m}.jsonl"
        with ThreadPoolExecutor(workers) as ex, path.open("a") as f:
            for res in ex.map(lambda j: one(m, j), todo[m]):
                with _lock:
                    if "error" in res:
                        print("ERROR", m, res, flush=True); continue
                    f.write(json.dumps(res) + "\n"); f.flush()
        print("finished", m, flush=True)
    with ThreadPoolExecutor(len(models)) as ex:
        list(ex.map(worker, models))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "run", "status"])
    ap.add_argument("--arms", nargs="+", default=["E1", "E2a", "E2b", "E3", "E4"])
    ap.add_argument("--models", nargs="+", default=COMM)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    if a.step == "build":
        build()
    elif a.step == "run":
        run(set(a.arms), a.models, a.workers)
    else:
        for m in COMM:
            p = OUT / f"{m}.jsonl"
            print(m, sum(1 for _ in open(p)) if p.exists() else 0)
