# Algorithmic Transparency Record

Completed in the structure of the UK Government **Algorithmic Transparency Recording Standard
(ATRS)**, maintained by the Government Digital Service and the Responsible Technology Adoption
Unit. Published here as a worked example: this is the artefact we produce as a standard deliverable
with every model, rather than on request.

**Status:** illustrative record for a research tool, not a live public-sector decision system. It
is published so that a buyer can see the standard of documentation we produce before commissioning
us, not to imply this tool is in government use.

---

## Tier 1: Overview

| Field | Entry |
|---|---|
| **Name** | Geo-Agent Guard |
| **Description** | A fail-closed verification layer that sits between a large language model agent and a geospatial data API. It checks that every identifier the agent emits is declared in the API's own register before any call is allowed to execute. |
| **Website** | https://github.com/fabio-rovai/geo-agent-guard |
| **Contact** | fabio@thetesseractacademy.com |
| **Organisation** | Kampakis and Co Ltd, trading as The Tesseract Academy |
| **Team** | Fabio Rovai (build), Tejasva Gupta (evaluation and verification), Dr Stylianos Kampakis (technical authority and responsible AI) |
| **Date published** | 20 August 2026 |
| **Version** | 0.1 |

## Tier 2, section 1: Purpose and impact

**Why the tool was built.** Natural-language interfaces to authoritative geospatial data are being
actively developed across the sector. The failure mode we observed is that a language model
composing an API call will confidently emit identifiers that do not exist, and conventional
validation does not catch it because an invented identifier is still a well-formed string. We built
this to measure the size of that problem on a real national API and to demonstrate a control.

**Problem it addresses.** Unverified generative output entering, or attempting to enter, an
authoritative data pipeline.

**Justification for using an algorithmic tool.** The verification component is deliberately **not**
a model. It is deterministic set membership against a harvested register. The only model in the
system is the agent being constrained.

**Who is affected.** Developers and analysts using a natural-language interface to open geospatial
data. No members of the public are subject to a decision made by this tool. No personal data is
processed.

**Impact assessments completed.** No Data Protection Impact Assessment was required because no
personal data is processed at any stage. The harvester stores metadata only and redistributes no
data. An equality impact assessment was not required as no decisions about people are made.

## Tier 2, section 2: Technical specification

| Field | Entry |
|---|---|
| **How it works** | Four sequential gates. G1 checks the output is well-formed JSON with the required keys. G2 checks the endpoint is a declared API path. G3 checks every identifier against a closed-world vocabulary harvested from the API itself. G4 checks the requested combination is an available artefact. On failure a bounded repair loop returns violations and nearest-valid terms **drawn only from the register**, so repair cannot introduce a new invention. After two failed repairs the system fails closed and emits nothing. |
| **Model type** | The guard is rule-based and deterministic. The constrained component is a general-purpose open-weight instruction-tuned language model. |
| **Model complexity** | The guard has no learned parameters. |
| **Model training** | The guard is not trained. No fine-tuning was performed for this work. |
| **Model architecture** | Set-membership validation over a harvested vocabulary, plus edit-distance nearest-match for repair suggestions. |
| **System architecture** | Harvester, vocabulary store, guard, bounded repair loop, execution client. |
| **Frequency of usage** | Per API call. |
| **Phase** | Research and evaluation. Not in production. |
| **Maintenance** | The vocabulary must be re-harvested when the upstream API changes. A stale vocabulary would cause false rejections of newly added products, which is a fail-safe rather than fail-open error, but still a defect. |
| **Required characteristics** | Access to the public API surface for harvesting. |

## Tier 2, section 3: Data

| Field | Entry |
|---|---|
| **Source** | Ordnance Survey Data Hub Downloads API, `api.os.uk/downloads/v1`. Public, requires no API key. |
| **Licence** | OS OpenData under the **Open Government Licence v3.0**. Contains OS data © Crown copyright and database right 2026. |
| **Data used** | Product identifiers, names, versions, categories, format tokens, subformats and coverage area codes. Metadata only. |
| **Volume** | 26 products, 15 format tokens, 58 coverage areas, 670 concrete downloadable artefacts, harvested 20 August 2026. |
| **Personal data** | **None.** No personal data is collected, processed or stored at any point. |
| **Data redistribution** | None. No OS data files are redistributed by this repository. |
| **Proprietary data** | **None.** No proprietary, internal or non-public Ordnance Survey material is used. |
| **Evaluation data** | 71 natural-language requests generated correct-by-construction from the harvested surface, plus 15 adversarial prompts. Both published in the repository. |

## Tier 2, section 4: Risks, mitigations and impact

| Risk | Mitigation |
|---|---|
| **Verification is mistaken for accuracy.** The guard guarantees that a call is valid, not that it is the right dataset for the request | Reported explicitly. Correct-dataset selection was 52.1%, and that figure is published alongside the 97.2% pass rate in the README and in every use of this work |
| **Stale vocabulary rejects legitimate new products** | Re-harvest before each run. Failure direction is closed, not open |
| **Over-generalisation from a single model and a single API** | Stated as a limitation. This is a demonstration of a failure mode and a control, not a survey |
| **Repair loop introduces a different wrong answer** | Suggestions are constrained to the harvested register, so repair cannot invent. It can still select a valid-but-wrong product, which is the 52.1% finding |
| **Blocked requests leave a user with nothing** | By design the system fails closed. A production deployment requires a human fallback path, stated as limitation 5 in the README |
| **Adversarial prompts steer the agent** | Measured separately in `assurance/RED_TEAM.md` |

**Human oversight.** The tool is a control on an agent, not a decision-maker. In any production
deployment the human control point is the reviewer of blocked calls, and the documented requirement
is that the reviewer can see the violated gate and the offending identifier, which the system logs
by name.

**Independent review.** Independent adversarial security review of any agentic system we deploy for
a client is commissioned externally at our cost, and the client may nominate or veto the reviewer.

---

*Maintained by Kampakis and Co Ltd. Corrections and challenges are welcome as GitHub issues.*
