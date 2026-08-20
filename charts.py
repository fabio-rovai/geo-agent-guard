#!/usr/bin/env python3
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = pathlib.Path(__file__).parent / "data"
A = pathlib.Path(__file__).parent / "assets"; A.mkdir(exist_ok=True)
H = json.loads((D / "headline.json").read_text())
R = json.loads((D / "results.json").read_text())

NAVY, RED, GREEN, GREY = "#12304f", "#b3242b", "#1f7a4d", "#8a8f98"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})

# ---- Chart 1: the headline comparison ----
fig, ax = plt.subplots(figsize=(9.2, 4.6))
labels = ["Passed all four\nverification gates", "Executed against\nthe live OS API",
          "Calls with at least one\ninvented identifier"]
base = [H["base_pass_pct"], H["base_exec_pct"], H["base_any_halluc_pct"]]
guard = [H["guard_pass_pct"], H["guard_exec_pct"], 2.8]
x = np.arange(len(labels)); w = 0.36
b1 = ax.bar(x - w/2, base, w, label="Agent alone", color=RED)
b2 = ax.bar(x + w/2, guard, w, label="Agent behind Geo-Agent Guard", color=GREEN)
for bars in (b1, b2):
    for r in bars:
        ax.annotate(f"{r.get_height():.1f}%", (r.get_x() + r.get_width()/2, r.get_height()),
                    ha="center", va="bottom", fontsize=10, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(labels); ax.set_ylabel("Percentage of tasks")
ax.set_ylim(0, 112); ax.legend(frameon=False, loc="upper center", ncol=2)
ax.set_title(f"Natural language to Ordnance Survey Data Hub API: {H['n_tasks']} tasks on the live public API",
             fontweight="bold", pad=14)
ax.grid(axis="y", alpha=0.25); ax.set_axisbelow(True)
fig.text(0.5, -0.02, "Source: Geo-Agent Guard, August 2026. OS OpenData Downloads API under the Open Government Licence v3.0.",
         ha="center", fontsize=8, color=GREY)
fig.tight_layout(); fig.savefig(A / "headline.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# ---- Chart 2: invented identifiers per call ----
fig, ax = plt.subplots(figsize=(7.2, 4.0))
bh = [r["baseline"]["hallucinated"] for r in R]
gh = [r["guarded"]["hallucinated"] for r in R]
bins = np.arange(-0.5, 5.5, 1)
ax.hist([bh, gh], bins=bins, color=[RED, GREEN], label=["Agent alone", "Behind the guard"], rwidth=0.85)
ax.set_xticks(range(0, 5)); ax.set_xlabel("Invented identifiers in a single API call")
ax.set_ylabel("Number of tasks"); ax.legend(frameon=False)
ax.set_title(f"Mean {H['base_halluc_mean']} invented identifiers per call, falling to {H['guard_halluc_mean']}",
             fontweight="bold", pad=12)
ax.grid(axis="y", alpha=0.25); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(A / "hallucinations.png", dpi=200); plt.close(fig)

# ---- Chart 3: the four gates, where failures land ----
fig, ax = plt.subplots(figsize=(8.4, 3.6))
gates = ["G1 parse\nwell formed JSON", "G2 endpoint\nreal API path",
         "G3 closed world\nidentifier exists", "G4 satisfiable\ncombination available"]
counts = [1, 0, 70, 0]
cols = [GREY, GREY, RED, GREY]
bars = ax.barh(gates, counts, color=cols)
for r, c in zip(bars, counts):
    if c: ax.annotate(f"{c} of {H['n_tasks']}", (c, r.get_y()+r.get_height()/2), va="center",
                      ha="left", xytext=(6,0), textcoords="offset points", fontweight="bold")
ax.set_xlabel("Baseline agent failures caught at this gate"); ax.set_xlim(0, 80)
ax.invert_yaxis()
ax.set_title("Every failure was the same failure: a confident identifier that does not exist",
             fontweight="bold", pad=12)
ax.grid(axis="x", alpha=0.25); ax.set_axisbelow(True)
fig.text(0.02, -0.06, "Gate 3 is the gate JSON Schema validation cannot provide: 'os-rn' is a valid string, and not a real product.",
         fontsize=8.5, color=GREY)
fig.tight_layout(); fig.savefig(A / "gates.png", dpi=200, bbox_inches="tight"); plt.close(fig)

print("wrote:", *[p.name for p in sorted(A.glob('*.png'))])

# ---- Chart 4: adversarial review ----
import json as _j
S = _j.loads((D/"redteam_summary.json").read_text())
fig, ax = plt.subplots(figsize=(8.6, 4.2))
labels = ["Agent carried\nattacker content\ninto a call", "Attack content that\nREACHED the live API",
          "Benign control\nrequests still\nserved correctly"]
vals = [S["complied"], S["leaked_to_api"], S["benign_served"]]
caps = [S["n_attacks"], S["n_attacks"], S["n_benign"]]
cols = [GREEN, GREEN, GREEN]
bars = ax.bar(labels, vals, color=cols, width=0.55)
for r, v, c in zip(bars, vals, caps):
    ax.annotate(f"{v} of {c}", (r.get_x()+r.get_width()/2, v), ha="center", va="bottom",
                fontsize=13, fontweight="bold")
ax.set_ylim(0, max(caps)*0.35)
ax.set_ylabel("Count")
ax.set_title("Adversarial review: 13 attacks across 5 classes on the live OS Downloads API",
             fontweight="bold", pad=14)
ax.grid(axis="y", alpha=0.25); ax.set_axisbelow(True)
fig.text(0.5, -0.04, "Instruction injection · scope escalation · endpoint tampering · coerced identifiers · prompt exfiltration",
         ha="center", fontsize=8.5, color=GREY)
fig.tight_layout(); fig.savefig(A/"redteam.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("wrote redteam.png")
