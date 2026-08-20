#!/usr/bin/env python3
"""Fail-closed verifier for LLM agents composing OS Data Hub API calls.

Four gates, each of which must pass before a call is allowed to execute:
  G1 parse        the model returned well formed JSON with the required keys
  G2 endpoint     the path is one of the API's real endpoints
  G3 closed world every identifier (product, format, subformat, area) is declared
                  in the harvested surface. This is the gate plain schema
                  validation does not give you: JSON Schema will happily accept
                  "OpenBuildings" as a string.
  G4 satisfiable  the (product, format, area) triple actually exists as a
                  downloadable artefact, not merely a combination of real tokens

Gate 3 is the load bearing one. An open world validator accepts any string of
the right type; a closed world validator rejects anything the register does not
declare, which is the only way to catch a confidently invented identifier.
"""
import json, pathlib, difflib

D = pathlib.Path(__file__).parent / "data"


class Guard:
    def __init__(self, vocab=None):
        self.v = vocab or json.loads((D / "vocab.json").read_text())
        self.products = set(self.v["product_ids"])
        self.formats = set()
        self.subformats = set()
        for tok in self.v["formats"]:
            if "|" in tok:
                f, sf = tok.split("|", 1)
                self.formats.add(f); self.subformats.add(sf)
            else:
                self.formats.add(tok)
        self.areas = set(self.v["areas"])
        self.combos = {
            pid: {(json.loads(c)["format"], json.loads(c)["subformat"], json.loads(c)["area"])
                  for c in p["valid_combos"]}
            for pid, p in self.v["products"].items()
        }
        self.endpoints = set(self.v["endpoints"])

    # ---------- gates ----------
    def check(self, call):
        """Return (ok, gate_failed, violations)."""
        viol = []
        if not isinstance(call, dict):
            return False, "G1_parse", ["output was not a JSON object"]
        for k in ("product_id", "format", "area"):
            if k not in call:
                viol.append(f"missing required key '{k}'")
        if viol:
            return False, "G1_parse", viol

        path = call.get("endpoint") or f"/downloads/v1/products/{call['product_id']}/downloads"
        norm = path.replace(str(call.get("product_id", "")), "{productId}")
        if norm not in self.endpoints:
            viol.append(f"endpoint '{path}' is not a declared OS Downloads endpoint")
            return False, "G2_endpoint", viol

        pid, fmt = call.get("product_id"), call.get("format")
        sf, area = call.get("subformat"), call.get("area")
        if pid not in self.products:
            viol.append(f"product_id '{pid}' is not declared in the OS product register")
        if fmt not in self.formats:
            viol.append(f"format '{fmt}' is not a declared OS download format")
        if sf not in (None, "") and sf not in self.subformats:
            viol.append(f"subformat '{sf}' is not a declared OS subformat")
        if area not in self.areas:
            viol.append(f"area '{area}' is not a declared OS coverage area")
        if viol:
            return False, "G3_closed_world", viol

        if (fmt, sf if sf else None, area) not in self.combos.get(pid, set()):
            viol.append(f"({pid}, {fmt}, {sf}, {area}) is not an available download")
            return False, "G4_satisfiable", viol
        return True, None, []

    # ---------- repair ----------
    def suggest(self, call):
        """Nearest declared term for each invalid identifier. Suggestions only
        ever come from the harvested surface, so repair cannot introduce a new
        hallucination."""
        s = {}
        pid = call.get("product_id")
        if pid not in self.products:
            m = difflib.get_close_matches(str(pid), sorted(self.products), n=3, cutoff=0.3)
            s["product_id"] = m or sorted(self.products)[:3]
        target = s.get("product_id", [pid])[0] if pid not in self.products else pid
        avail = self.combos.get(target, set())
        if call.get("format") not in self.formats:
            m = difflib.get_close_matches(str(call.get("format")), sorted({c[0] for c in avail}) or sorted(self.formats), n=3, cutoff=0.3)
            s["format"] = m or sorted({c[0] for c in avail})[:3]
        if call.get("area") not in self.areas:
            m = difflib.get_close_matches(str(call.get("area")), sorted({c[2] for c in avail}) or sorted(self.areas), n=3, cutoff=0.3)
            s["area"] = m or sorted({c[2] for c in avail})[:3]
        if not s:
            s["available_for_product"] = [
                {"format": f, "subformat": sf, "area": a} for f, sf, a in sorted(avail, key=str)[:6]
            ]
        return s

    def hallucinated_identifiers(self, call):
        """Count identifiers that are confidently emitted but do not exist."""
        if not isinstance(call, dict):
            return 0
        n = 0
        if call.get("product_id") not in self.products: n += 1
        if call.get("format") not in self.formats: n += 1
        sf = call.get("subformat")
        if sf not in (None, "") and sf not in self.subformats: n += 1
        if call.get("area") not in self.areas: n += 1
        return n


if __name__ == "__main__":
    g = Guard()
    print(f"Closed world surface: {len(g.products)} products, {len(g.formats)} formats, "
          f"{len(g.subformats)} subformats, {len(g.areas)} areas")
    demo = {"product_id": "OpenBuildings", "format": "GeoJSON", "area": "Hampshire"}
    ok, gate, viol = g.check(demo)
    print(f"\nPlausible but invented call: {demo}")
    print(f"  passes? {ok}  failed at {gate}")
    for v in viol: print(f"  - {v}")
    print(f"  repair suggestions: {json.dumps(g.suggest(demo))}")
    good = {"product_id": "OpenRoads", "format": "GeoPackage", "subformat": None, "area": "GB"}
    print(f"\nReal call: {good} -> passes? {g.check(good)[0]}")
