#!/usr/bin/env python3
"""Harvest the real, keyless OS Data Hub Downloads API surface.

Produces vocab.json: the closed-world vocabulary an LLM agent must stay inside
when it composes an OS Data Hub API call. No API key is required for the
OS OpenData Downloads API, so this is fully reproducible by anyone.
"""
import json, sys, time, urllib.request, urllib.parse, pathlib

BASE = "https://api.os.uk/downloads/v1"
OUT = pathlib.Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "geo-agent-guard/0.1 (research)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if i == tries - 1:
                print(f"  FAIL {url}: {e}", file=sys.stderr)
                return None
            time.sleep(2 * (i + 1))


def main():
    print("Harvesting OS Data Hub Downloads API surface (keyless, OGL data)...")
    products = get(f"{BASE}/products")
    if not products:
        sys.exit("could not reach the OS Downloads API")
    print(f"  {len(products)} OpenData products")

    surface = {}
    for p in products:
        pid = p["id"]
        detail = get(f"{BASE}/products/{pid}") or {}
        downloads = get(f"{BASE}/products/{pid}/downloads") or []
        time.sleep(0.4)  # be polite to a public national service

        fmts, areas, combos = set(), set(), set()
        for d in downloads:
            f = d.get("format")
            sf = d.get("subformat")
            a = d.get("area")
            if f:
                fmts.add(f if not sf else f"{f}|{sf}")
            if a:
                areas.add(a)
            if f and a:
                combos.add(json.dumps({"format": f, "subformat": sf, "area": a}, sort_keys=True))

        surface[pid] = {
            "id": pid,
            "name": p.get("name"),
            "version": detail.get("version") or p.get("version"),
            "category": detail.get("category"),
            "categories": detail.get("categories", []),
            "dataStructures": detail.get("dataStructures", []),
            "documentationUrl": detail.get("documentationUrl"),
            "declared_formats": [
                (f["format"] if not f.get("subformat") else f"{f['format']}|{f['subformat']}")
                for f in detail.get("formats", []) if f.get("format")
            ],
            "download_formats": sorted(fmts),
            "areas": sorted(areas),
            "n_downloads": len(downloads),
            "valid_combos": sorted(combos),
        }
        print(f"  {pid:32s} formats={len(fmts):3d} areas={len(areas):4d} downloads={len(downloads):5d}")

    vocab = {
        "source": BASE,
        "licence": "OS OpenData under the Open Government Licence v3.0",
        "harvested_products": len(surface),
        "product_ids": sorted(surface),
        "formats": sorted({f for s in surface.values() for f in s["download_formats"]}),
        "areas": sorted({a for s in surface.values() for a in s["areas"]}),
        "categories": sorted({c for s in surface.values() for c in s["categories"]}),
        "endpoints": [
            "/downloads/v1/products",
            "/downloads/v1/products/{productId}",
            "/downloads/v1/products/{productId}/downloads",
        ],
        "query_params": ["area", "format", "subformat", "redirect"],
        "products": surface,
    }
    (OUT / "vocab.json").write_text(json.dumps(vocab, indent=2))
    print(f"\nWrote {OUT/'vocab.json'}")
    print(f"  {len(vocab['product_ids'])} product ids")
    print(f"  {len(vocab['formats'])} distinct format tokens")
    print(f"  {len(vocab['areas'])} distinct area codes")
    tot = sum(s['n_downloads'] for s in surface.values())
    print(f"  {tot} concrete downloadable artefacts")


if __name__ == "__main__":
    main()
