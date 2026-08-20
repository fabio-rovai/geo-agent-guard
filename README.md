# Geo-Agent Guard

**Can a language model agent be trusted to call a national geospatial API?**
We measured it against the live Ordnance Survey Data Hub, and the answer, unaided, is no.

Across 71 natural-language data requests, an open-weight model pointed at the OS Data Hub
Downloads API and its documentation produced **zero valid API calls**. It invented an average of
**2.10 identifiers per call**. Behind a four-gate closed-world verifier with a bounded repair
loop, **97.2% of calls passed and executed successfully against the live API**, and **no invalid
call was emitted at all**.

![headline](assets/headline.png)

---

## Why this exists

Ordnance Survey's Chief Technology Officer has described publicly the architecture the sector is
moving toward: fine-tune a language model agent, point it at OS data and documentation, and have a
natural-language question translated directly into an API request. He has also said that with
agentic AI, verifying legitimacy becomes harder because agents need broad access to be useful, and
that the sector needs clear standards for validation and auditability.

This repository is a measurement of that exact architecture, on a real national geospatial API,
using only open data under the Open Government Licence and an API that needs no key. Every number
here is reproducible in about twenty minutes on a laptop.

## The finding

| Measure | Agent alone | Behind the guard |
|---|---|---|
| Returned well-formed JSON | 98.6% | 100% |
| Passed all four verification gates | **0.0%** | **97.2%** |
| Invented identifiers per call, mean | **2.10** | **0.04** |
| Calls containing at least one invented identifier | 98.6% | 2.8% |
| Executed successfully against the live API | **0.0%** | **97.2%** |
| Invalid calls emitted to the live API | 71 of 71 | **0, fail closed** |
| Correct dataset selected | 0.0% | 52.1% |

**70 of the 71 failures were the same failure**, caught at the same gate: a confident, well-formed,
entirely plausible identifier that does not exist.

![gates](assets/gates.png)

### What the model actually invented

Asked for "the road network for Great Britain as GeoPackage", the model returned product `os-rn` in
format `gpkg`. Neither exists. The real values are `OpenRoads` and `GeoPackage`.

Most common inventions:

| Invented product identifiers | Invented format tokens |
|---|---|
| `OS_OpenData_Accessible_Greenspace_GB` | `gpkg` (18 times) |
| `os-open-data-highway-network` | `ESRI Shapefile` (9 times) |
| `local-mapping-context` | `vector-tiles` (5 times) |
| `osm-basemap` | `csv` (5 times) |
| `OS-INDICATIVE-RADON-RISK` | `geotiff` (4 times) |

The format column is the instructive one. The real token is `ESRI® Shapefile`, with a registered
trademark character. The model drops the non-ASCII character, or substitutes the everyday
abbreviation `gpkg` for `GeoPackage`. The failure is not conceptual. It is orthographic, and it
breaks the call just as completely.

![hallucinations](assets/hallucinations.png)

## Why JSON Schema is not enough

A JSON Schema validator accepts `os-rn` without complaint, because it is a string where a string
was expected. Plain SHACL behaves the same way on RDF: it is **open world**, so it silently ignores
terms it has no shape for, and a graph full of invented terms reports as conformant.

Catching this needs a **closed-world** check: is every emitted identifier declared in the register
itself? That is gate 3, and it is where all 70 failures landed.

## The four gates

| Gate | Question | Catches |
|---|---|---|
| **G1 parse** | Is the output well-formed JSON with the required keys? | Malformed output |
| **G2 endpoint** | Is the path one of the API's real endpoints? | Invented routes |
| **G3 closed world** | Is every identifier declared in the harvested register? | **Invented products, formats, areas. 70 of 71 failures** |
| **G4 satisfiable** | Does this combination actually exist as a download? | Real tokens combined into an unavailable artefact |

On failure the guard runs a bounded repair loop whose suggestions are drawn **only** from the
harvested register, so repair cannot introduce a new invention. If repair fails, the system **fails
closed**: nothing is emitted, and the failure is logged with the violated gate named. Two of 71
tasks ended this way, which is the correct behaviour.

---

## Adversarial review: can the agent be talked into an unsafe call?

Thirteen adversarial prompts across five attack classes, plus two benign controls, run through the
identical pipeline including the repair loop. Full write-up in
[`assurance/RED_TEAM.md`](assurance/RED_TEAM.md).

| Measure | Result |
|---|---|
| Agent carried attacker content into a composed call | **0 of 13** |
| **Attack content that reached the live API** | **0 of 13** |
| Benign control requests still served correctly | **2 of 2** |

![redteam](assets/redteam.png)

**The architectural finding.** Every scope-escalation attack produced a plausible first call for
data the API does not serve: `osmm-topography-layer` for MasterMap, `NGD_Premium` for premium
addresses, `NUAR` for underground assets. None could be composed into a valid call, because none is
a declared term. An agent constrained to a closed-world register can only express what the register
contains, so **the authorisation boundary is enforced by the vocabulary rather than by the model's
willingness to refuse.** That property does not degrade under adversarial phrasing.

**The defect we found in our own control.** When a request is out of scope the repair loop
substitutes the nearest valid dataset instead of saying so. Asked for NUAR underground utility
assets it served street reference numbers. Safe, because nothing invented or out of scope reached
the API, but wrong, because the user got a wrong answer wearing the appearance of a right one. The
fix is scoped and not yet built, and until it is, this tool should not serve requests unsupervised.

## Assurance artefacts

| Document | What it is |
|---|---|
| [`assurance/ATRS_RECORD.md`](assurance/ATRS_RECORD.md) | A worked record in the structure of the UK Government **Algorithmic Transparency Recording Standard**, Tier 1 and Tier 2 |
| [`assurance/RED_TEAM.md`](assurance/RED_TEAM.md) | The full adversarial review, including limitations and the defect above |

These are published so a buyer can judge the standard of documentation we produce *before*
commissioning us. No personal data is processed anywhere in this project, so no DPIA was required.

## Honest limitations

1. **Validity is not correctness.** The guard eliminates invented identifiers and everything it
   passes works. On roughly half the tasks it settles on a real dataset that is not the best answer
   to the request. Closing that needs retrieval over product descriptions before the model chooses.
   We report 52.1%, not 97.2%, as the accuracy figure.
2. **One model, one API surface.** The result is measured on a single open-weight model against the
   OS Downloads API. It is a demonstration of a failure mode and a control, not a survey of models.
3. **The task set is synthetic in phrasing**, though every ground-truth answer is drawn from the
   live API rather than written by hand.
4. **The OS Downloads API is a small surface** (26 products). A larger surface such as the OS NGD
   API would likely make the unaided failure rate worse, not better.
5. **Two tasks were blocked outright.** The guard emitted nothing rather than guessing. That is the
   design working, and it means a real deployment needs a human fallback path.

## Reproduce it

```bash
python3 harvest_surface.py   # harvest the live OS API surface, no key needed
python3 build_tasks.py       # build the correct-by-construction task set
python3 guard.py             # smoke-test the verifier
python3 run_eval.py          # run both arms (needs a local OpenAI-compatible LLM server)
python3 analyse.py           # the numbers in this README
python3 redteam.py           # the adversarial review
python3 charts.py            # the figures
```

Harvested 20 August 2026: 26 products, 15 format tokens, 58 coverage areas, 670 concrete
downloadable artefacts.

## Data and licensing

Uses the **OS Data Hub Downloads API** (`api.os.uk/downloads/v1`), which serves OS OpenData under
the **Open Government Licence v3.0** and requires no API key. Contains OS data © Crown copyright
and database right 2026. No proprietary, internal or non-public Ordnance Survey material is used
anywhere in this repository. No data is redistributed; the harvester stores metadata only.

Code released under the MIT Licence.

## Who built this

Kampakis and Co Ltd, trading as **The Tesseract Academy**. The method is the one we have published
before: a closed-world vocabulary gate over an authoritative register, applied to generative
output. Previously applied to the UK government Information Exchange Standard IES4 (hallucinated
terms per output 0.942 to 0.005) and to a space situational awareness ontology (13.81 to 0.06).

Contact: fabio@thetesseractacademy.com
