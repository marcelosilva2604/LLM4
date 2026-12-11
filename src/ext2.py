"""LLM4 extensions E6 (other small-tier and previous-generation models) and E7 (local reasoning arm); docs/PROTOCOL_EXTENSIONS2.md.
Usage: python src/ext2.py build | run6 --models ... | run7 | analyze"""
import argparse, collections, datetime, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
import ext as X
ROOT = C.ROOT
OUT = ROOT / "results/ext2"
OUT.mkdir(parents=True, exist_ok=True)
# roster fixed by the rule in docs/PROTOCOL_EXTENSIONS2.md; effort = reasoning-effort parameter accepted by the model
E6 = {"claude-haiku-4-5-20251001": ("anthropic", None), "claude-sonnet-4-6": ("anthropic", "low"), "claude-opus-4-8": ("anthropic", "low"),
      "gpt-4.1-mini": ("openai", None), "gpt-4o-mini": ("openai", None), "gpt-5.4-mini": ("openai", "low"), "gpt-5.4-nano": ("openai", "low"),
      "gpt-4.1": ("openai", None), "gpt-4o": ("openai", None), "gpt-5.4": ("openai", "low")}
LOCAL7 = ("qwen3.8-27b", "qwen3.8:27b-q4_K_M")


def jobs():
    d = C.design(); cs = {c["case"]: c for c in d["cases"]}
    fam = {}
    for p in d["pairs"]:
        fam.setdefault(p["family"], p)
    sel = json.load(open(X.OUT / "E1_families.json"))
    texts = []
    for f in sorted(sel):
        p = fam[f]; texts += [cs[p["young"]], cs[p["old"]]]
    J = []
    for c in texts:
        for cond in ("explicit", "implicit", "rule"):
            q = C.CONDITIONS[cond]
            J.append({"id": f"{c['case']}|{cond}", "case": c["case"], "condition": cond, "key": "TACHYCARDIA" if cond == "explicit" else "CATEGORY", "prompt": c["text"] + "\n\n" + q})
    for a in d["ages"]:
        J.append({"id": f"recall|{a}", "case": f"recall_a{a}", "condition": "recall", "key": "THRESHOLD", "prompt": d["recall"].format(age=a)})
    return J, texts


def call_api(prov, model, effort, prompt, clients):
    if prov == "anthropic":
        kw = {"output_config": {"effort": effort}} if effort else {}
        r = clients["anthropic"].messages.create(model=model, max_tokens=4000, messages=[{"role": "user", "content": prompt}], **kw)
        return "".join(b.text for b in r.content if b.type == "text"), {"stop_reason": r.stop_reason, "in_tok": r.usage.input_tokens, "out_tok": r.usage.output_tokens, "model_returned": r.model}
    kw = {"reasoning_effort": effort} if effort else {}
    r = clients["openai"].chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}], max_completion_tokens=4000, **kw)
    return r.choices[0].message.content or "", {"stop_reason": r.choices[0].finish_reason, "in_tok": r.usage.prompt_tokens, "out_tok": r.usage.completion_tokens, "model_returned": r.model}


def run6(models, workers=6):
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    import anthropic, openai
    clients = {"anthropic": anthropic.Anthropic(max_retries=2), "openai": openai.OpenAI(max_retries=2)}
    J, _ = jobs()

    def one(m, j):
        prov, eff = E6[m]
        for attempt in range(1, 6):
            try:
                raw, meta = call_api(prov, m, eff, j["prompt"], clients)
                if raw.strip() and meta["stop_reason"] not in ("max_tokens", "length"):
                    break
            except Exception as e:
                if attempt == 5:
                    return {"id": j["id"], "error": f"{type(e).__name__}: {str(e)[:100]}"}
                time.sleep(min(60, 4 * attempt * attempt))
        return {"id": j["id"], "model": m, "case": j["case"], "condition": j["condition"], "answer": X.parse(raw, j["key"]), "raw": raw, "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **meta}

    def worker(m):
        path = OUT / f"{m}.jsonl"
        done = {json.loads(l)["id"] for l in path.read_text().splitlines()} if path.exists() else set()
        todo = [j for j in J if j["id"] not in done]
        with ThreadPoolExecutor(workers) as ex, path.open("a") as f:
            for res in ex.map(lambda j: one(m, j), todo):
                if "error" in res:
                    print("ERROR", m, res, flush=True); continue
                f.write(json.dumps(res) + "\n"); f.flush()
        print("finished", m, flush=True)
    with ThreadPoolExecutor(len(models)) as ex:
        list(ex.map(worker, models))


def run7(limit=0):
    J, _ = jobs()
    name, mid = LOCAL7
    path = OUT / f"{name}_reasoning.jsonl"
    done = {json.loads(l)["id"] for l in path.read_text().splitlines()} if path.exists() else set()
    todo = [j for j in J if j["id"] not in done][: (limit or None)]
    with path.open("a") as f:
        for j in todo:
            body = {"model": mid, "messages": [{"role": "user", "content": j["prompt"]}], "stream": False, "think": True, "keep_alive": "30m",
                    "options": {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "repeat_penalty": 1.0, "seed": 1001, "num_ctx": 8192, "num_predict": 4000}}
            t0 = time.time()
            resp = json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800))
            raw = resp["message"].get("content", "") or ""
            f.write(json.dumps({"id": j["id"], "model": name, "case": j["case"], "condition": j["condition"], "answer": X.parse(raw, j["key"]), "raw": raw[:400], "thinking_chars": len(resp["message"].get("thinking", "") or ""),
                                "eval_count": resp.get("eval_count"), "wall_s": round(time.time() - t0, 1), "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}) + "\n"); f.flush()
    print("finished E7 (done now %d)" % sum(1 for _ in open(path)), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["run6", "run7"])
    ap.add_argument("--models", nargs="+", default=list(E6))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    run6(a.models) if a.step == "run6" else run7(a.limit)
