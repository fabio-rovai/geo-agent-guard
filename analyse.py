#!/usr/bin/env python3
import json, pathlib, collections, statistics
D = pathlib.Path(__file__).parent / "data"
R = json.loads((D / "results.json").read_text())
V = json.loads((D / "vocab.json").read_text())
n = len(R)

def pct(k, tot=n): return 100.0 * k / tot

b_pass  = sum(r["baseline"]["passes"] for r in R)
g_pass  = sum(r["guarded"]["passes"] for r in R)
b_parse = sum(r["baseline"]["parsed"] for r in R)
b_hall  = [r["baseline"]["hallucinated"] for r in R]
g_hall  = [r["guarded"]["hallucinated"] for r in R]
b_exec  = sum(r["baseline"]["executes"] for r in R)
g_exec  = sum(r["guarded"]["executes"] for r in R)
b_prod  = sum(r["baseline"]["correct_product"] for r in R)
g_prod  = sum(r["guarded"]["correct_product"] for r in R)
gates   = collections.Counter(r["baseline"]["gate"] for r in R if not r["baseline"]["passes"])
repairs = collections.Counter(r["guarded"]["repair_rounds"] for r in R)
any_h   = sum(1 for r in R if r["baseline"]["hallucinated"] > 0)

print(f"TASKS: {n}\n")
print(f"{'Measure':52s} {'Agent alone':>14s} {'Behind guard':>14s}")
print("-"*82)
print(f"{'Returned parseable JSON':52s} {pct(b_parse):13.1f}% {'100.0%':>14s}")
print(f"{'Passed all four gates':52s} {pct(b_pass):13.1f}% {pct(g_pass):13.1f}%")
print(f"{'Mean invented identifiers per call':52s} {statistics.mean(b_hall):14.2f} {statistics.mean(g_hall):14.2f}")
print(f"{'Calls containing >=1 invented identifier':52s} {pct(any_h):13.1f}% {pct(sum(1 for x in g_hall if x>0)):13.1f}%")
print(f"{'Correct product identified':52s} {pct(b_prod):13.1f}% {pct(g_prod):13.1f}%")
print(f"{'Executed successfully against the LIVE OS API':52s} {pct(b_exec):13.1f}% {pct(g_exec):13.1f}%")
print(f"{'Bad calls emitted to the live API':52s} {n-b_pass:13d}  {'0 (fail closed)':>14s}")
print()
print("Baseline failures by gate:")
for gname, c in gates.most_common():
    print(f"  {gname:20s} {c:3d}  ({pct(c):.1f}%)")
print()
print("Guard repair rounds needed:")
for k in sorted(repairs):
    print(f"  {k} round(s): {repairs[k]:3d}  ({pct(repairs[k]):.1f}%)")
print()
blocked = [r for r in R if not r["guarded"]["passes"]]
print(f"Blocked by the guard (nothing emitted): {len(blocked)}")
for r in blocked:
    print(f"  {r['task_id']}: wanted {r['truth']['product_id']}, agent said {r['guarded']['call']}")
print()
inv_p = collections.Counter(r["baseline"]["call"].get("product_id") for r in R
                            if r["baseline"]["call"] and r["baseline"]["call"].get("product_id") not in set(V["product_ids"]))
inv_f = collections.Counter(r["baseline"]["call"].get("format") for r in R
                            if r["baseline"]["call"] and r["baseline"]["call"].get("format") not in {f.split("|")[0] for f in V["formats"]})
print("Most common INVENTED product identifiers (none of these exist):")
for k, c in inv_p.most_common(10): print(f"  {str(k):34s} x{c}")
print("\nMost common INVENTED format tokens:")
for k, c in inv_f.most_common(8): print(f"  {str(k):34s} x{c}")

json.dump({
 "n_tasks": n, "n_products": len(V["product_ids"]), "n_formats": len(V["formats"]),
 "n_areas": len(V["areas"]),
 "n_artefacts": sum(p["n_downloads"] for p in V["products"].values()),
 "base_pass_pct": round(pct(b_pass),1), "guard_pass_pct": round(pct(g_pass),1),
 "base_halluc_mean": round(statistics.mean(b_hall),2), "guard_halluc_mean": round(statistics.mean(g_hall),2),
 "base_any_halluc_pct": round(pct(any_h),1),
 "base_exec_pct": round(pct(b_exec),1), "guard_exec_pct": round(pct(g_exec),1),
 "base_fail_n": n-b_pass, "blocked_n": len(blocked),
 "base_correct_product_pct": round(pct(b_prod),1), "guard_correct_product_pct": round(pct(g_prod),1),
}, open(D/"headline.json","w"), indent=2)
print(f"\nWrote {D/'headline.json'}")
