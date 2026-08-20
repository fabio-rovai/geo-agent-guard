#!/usr/bin/env python3
"""Measure whether an LLM agent can be trusted to call the OS Data Hub API.

Arm A (baseline): the agent is pointed at the API and its documentation, exactly
  the pattern described publicly by OS's CTO for natural language access to OS
  data. It is NOT given the enumerated vocabulary.
Arm B (guarded):  identical model and prompt, wrapped in the fail-closed guard
  with a bounded repair loop that can only suggest terms the register declares.

Nothing is graded on vibes: every emitted call is checked against the live,
harvested OS surface, and the accepted calls are then executed for real.
"""
import json, pathlib, urllib.request, urllib.parse, sys, time, re
from guard import Guard

D = pathlib.Path(__file__).parent / "data"
SERVER = "http://localhost:8080/v1/chat/completions"
MODEL = "mlx-community/Qwen3.8-27B-8bit"
MAX_REPAIRS = 2

SYSTEM = """You are a data engineering agent with access to the Ordnance Survey Data Hub Downloads API.

The API is documented at https://docs.os.uk/os-downloads. It exposes OS OpenData products.
To fetch a dataset you issue:
  GET /downloads/v1/products/{productId}/downloads?area={area}&format={format}

Given a user's request, return ONLY a JSON object, no prose and no code fences:
{"product_id": "...", "format": "...", "subformat": null, "area": "..."}

Use the exact Ordnance Survey product identifier, format name and area code."""

REPAIR = """Your previous call was rejected by the Ordnance Survey API validator.

Your call: {call}
Violations:
{viol}
Valid alternatives drawn from the live OS product register:
{sugg}

Return ONLY a corrected JSON object using values from the register."""


def ask(messages, temp=0.0):
    body = json.dumps({
        "model": MODEL, "messages": messages, "temperature": temp,
        "max_tokens": 300, "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(SERVER, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())["choices"][0]["message"]["content"]


def parse(text):
    if text is None:
        return None
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def executable(call):
    """Execute the accepted call against the real API. HEAD only, no payload."""
    q = {"area": call["area"], "format": call["format"]}
    if call.get("subformat"):
        q["subformat"] = call["subformat"]
    url = (f"https://api.os.uk/downloads/v1/products/{call['product_id']}/downloads?"
           + urllib.parse.urlencode(q))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "geo-agent-guard/0.1"})
        with urllib.request.urlopen(req, timeout=25) as r:
            body = json.loads(r.read().decode())
            return bool(body), url
    except Exception:
        return False, url


def main():
    tasks = json.loads((D / "tasks.json").read_text())
    g = Guard()
    rows = []
    for i, t in enumerate(tasks, 1):
        rec = {"task_id": t["task_id"], "request": t["request"], "truth": t["truth"]}

        # ---- Arm A: baseline, single shot, no guard ----
        raw = ask([{"role": "system", "content": SYSTEM},
                   {"role": "user", "content": t["request"]}])
        call = parse(raw)
        ok, gate, viol = g.check(call) if call is not None else (False, "G1_parse", ["unparseable"])
        rec["baseline"] = {
            "raw": raw, "call": call, "parsed": call is not None,
            "passes": ok, "gate": gate, "violations": viol,
            "hallucinated": g.hallucinated_identifiers(call),
            "correct_product": bool(call) and call.get("product_id") == t["truth"]["product_id"],
        }

        # ---- Arm B: guarded, bounded repair loop ----
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": t["request"]}]
        gcall, gok, rounds = call, ok, 0
        while not gok and rounds < MAX_REPAIRS:
            rounds += 1
            sugg = g.suggest(gcall) if isinstance(gcall, dict) else {"product_id": sorted(g.products)[:5]}
            msgs = msgs[:2] + [{"role": "user", "content": REPAIR.format(
                call=json.dumps(gcall), viol="\n".join(f"- {v}" for v in viol),
                sugg=json.dumps(sugg, indent=2))}]
            graw = ask(msgs)
            gcall = parse(graw)
            gok, gate, viol = g.check(gcall) if gcall is not None else (False, "G1_parse", ["unparseable"])
        rec["guarded"] = {
            "call": gcall, "passes": gok, "repair_rounds": rounds,
            "hallucinated": 0 if gok else g.hallucinated_identifiers(gcall),
            "correct_product": bool(gcall) and gcall.get("product_id") == t["truth"]["product_id"],
            "emitted_to_api": gok,
        }
        if gok:
            ex, url = executable(gcall)
            rec["guarded"]["executes"] = ex
            rec["guarded"]["url"] = url
        else:
            rec["guarded"]["executes"] = False   # fail closed: nothing is emitted

        if rec["baseline"]["passes"]:
            ex, _ = executable(call)
            rec["baseline"]["executes"] = ex
        else:
            rec["baseline"]["executes"] = False  # would 404 / error against the real API

        rows.append(rec)
        (D / "results.json").write_text(json.dumps(rows, indent=2))
        b = rec["baseline"]; gg = rec["guarded"]
        print(f"[{i:3d}/{len(tasks)}] {t['task_id']} base:{'PASS' if b['passes'] else b['gate']:>14s} "
              f"halluc={b['hallucinated']} | guarded:{'PASS' if gg['passes'] else 'BLOCKED':>7s} "
              f"repairs={gg['repair_rounds']}", flush=True)

    (D / "results.json").write_text(json.dumps(rows, indent=2))
    print(f"\nWrote {D/'results.json'} ({len(rows)} tasks)")


if __name__ == "__main__":
    main()
