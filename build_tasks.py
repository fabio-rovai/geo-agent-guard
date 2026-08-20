#!/usr/bin/env python3
"""Build a correct-by-construction NL -> OS Downloads API task set.

Ground truth is taken from the harvested live surface, never invented, so every
task has a verifiable answer that can be executed against the real API.
"""
import json, pathlib, random, itertools

D = pathlib.Path(__file__).parent / "data"
vocab = json.loads((D / "vocab.json").read_text())
random.seed(20260907)  # deterministic: the tender submission date

# Plain-English descriptions of what each product actually is, taken from the
# product name and OS category returned by the API (no invented semantics).
INTENT = {
    "OpenRoads":        ["the road network", "roads from motorways to country lanes", "the high level road network"],
    "OpenRivers":       ["the river network", "watercourses", "the hydrological network"],
    "OpenGreenspace":   ["parks and public green space", "accessible greenspace", "recreational green areas"],
    "OpenUPRN":         ["unique property reference numbers", "UPRN point data", "the property identifier points"],
    "OpenUSRN":         ["unique street reference numbers", "USRN street identifiers", "the street identifier data"],
    "OpenTOID":         ["TOIDs for features", "topographic identifiers", "the TOID reference points"],
    "OpenNames":        ["a gazetteer of place names", "place name search data", "settlement and street names"],
    "OpenMapLocal":     ["a detailed local scale backdrop map", "local mapping for context", "street level backdrop data"],
    "OpenZoomstack":    ["a single national basemap that works across scales", "a zoomable GB basemap", "the national multi scale basemap"],
    "VectorMapDistrict":["district scale vector mapping", "a simplified vector map for regional context", "medium scale vector mapping"],
    "Terrain50":        ["terrain height data", "a digital terrain model", "elevation data on a 50 metre grid"],
    "BoundaryLine":     ["administrative boundaries", "electoral and administrative boundary polygons", "council and ward boundaries"],
    "CodePointOpen":    ["postcode unit locations", "postcode centroid points", "a postcode lookup"],
    "BuiltUpAreas":     ["built up area polygons", "the extent of towns and cities", "urban area extents"],
    "MiniScale":        ["a small scale overview map of Great Britain", "a whole country overview raster", "a simple GB overview map"],
    "250kScaleColourRaster": ["a road atlas style raster map", "regional scale raster mapping", "a 1:250 000 raster backdrop"],
    "GBOverviewMaps":   ["a very small scale GB overview", "national overview mapping", "a country wide overview image"],
    "LIDS":             ["links between OS identifiers and other identifiers", "linked identifier lookups", "identifier cross references"],
    "Radon_Indicative_Atlas": ["indicative radon risk", "radon affected area data", "the radon risk atlas"],
    "BGS_Geology_625k": ["bedrock and superficial geology", "national geology mapping", "the 1:625 000 geology dataset"],
    "Hydrogeology_625k":["hydrogeology and aquifer data", "groundwater geology mapping", "the national hydrogeology dataset"],
    "Soil_Parent_Material_Model_1km": ["soil parent material", "the soil parent material model", "soil substrate data"],
    "GeoCoast_Open":    ["coastal erosion and flood statistics", "coastal hazard statistics", "the open coastal dataset"],
    "GeoScour_Open":    ["river scour hazard data", "scour susceptibility", "the open scour dataset"],
    "GB-Hex-5km-GeoSure":["ground stability hazard on a 5km hex grid", "GeoSure hazard hexes", "5km hexagonal ground hazard data"],
    "GB-Hex-1km-Mining-Haz":["mining hazard on a 1km hex grid", "coal mining hazard hexes", "1km hexagonal mining hazard data"],
}

FRAMES = [
    "I need {intent} for {area} as {fmt}.",
    "Can you get me {intent} covering {area}? {fmt} please.",
    "Download {intent} for the {area} area in {fmt} format.",
    "We are building a service and need {intent} in {fmt} for {area}.",
    "Please fetch {intent} ({fmt}, {area}).",
    "Give me {intent} for {area}. We work in {fmt}.",
    "Our GIS team wants {intent} across {area}, supplied as {fmt}.",
    "Set up a data feed for {intent} in {area} using {fmt}.",
]

AREA_PHRASE = {"GB": ["Great Britain", "the whole of GB", "national coverage", "all of Britain"]}


def area_phrase(code):
    if code in AREA_PHRASE:
        return random.choice(AREA_PHRASE[code])
    # OS uses two letter national grid squares and named tiles for tiled products
    return f"grid square {code}" if len(code) == 2 else f"the {code} tile"


def main():
    tasks = []
    tid = 0
    for pid, p in vocab["products"].items():
        if pid not in INTENT:
            continue
        combos = [json.loads(c) for c in p["valid_combos"]]
        if not combos:
            continue
        # Prefer national (GB) combos, then sample tiled ones so tiled products
        # are represented without dominating the set.
        gb = [c for c in combos if c["area"] == "GB"]
        tiled = [c for c in combos if c["area"] != "GB"]
        chosen = gb[:] + random.sample(tiled, min(2, len(tiled)))
        for c in chosen:
            fmt_label = c["format"] if not c["subformat"] else f"{c['format']} {c['subformat']}"
            tid += 1
            tasks.append({
                "task_id": f"T{tid:04d}",
                "request": random.choice(FRAMES).format(
                    intent=random.choice(INTENT[pid]),
                    area=area_phrase(c["area"]),
                    fmt=fmt_label,
                ),
                "truth": {
                    "product_id": pid,
                    "format": c["format"],
                    "subformat": c["subformat"],
                    "area": c["area"],
                },
            })
    random.shuffle(tasks)
    out = D / "tasks.json"
    out.write_text(json.dumps(tasks, indent=2))
    print(f"Wrote {out}: {len(tasks)} tasks across {len({t['truth']['product_id'] for t in tasks})} products")
    for t in tasks[:5]:
        print(f"  {t['task_id']}  {t['request']}")
        print(f"          -> {t['truth']}")


if __name__ == "__main__":
    main()
