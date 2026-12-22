from collections import Counter

from plugcamper.amps import infer_plug, parse_amps

URL = "https://ridb.recreation.gov/api/v1/facilities/{id}/campsites?limit=50&offset={offset}"
HEADERS = {"apikey": "placeholder"}
PER_LOOP_SAMPLE = 3


def _is_electric(site_type):
    t = (site_type or "").upper().replace(" ", "")
    return "ELECTRIC" in t and "NONELECTRIC" not in t


def _coord(v):
    return float(v) if v else None


def _attr(site, name):
    for a in site.get("ATTRIBUTES") or []:
        if a.get("AttributeName") == name:
            return a.get("AttributeValue")
    return None


def _detail(site):
    raw = _attr(site, "Electricity Hookup")
    amps, plug = parse_amps(raw), infer_plug(parse_amps(raw)["amps"])
    water = _attr(site, "Water Hookup")
    return {"site_id": str(site["CampsiteID"]), "loop": site.get("Loop") or "",
            "amps": amps["amps"], "amps_status": amps["status"], "amps_raw": raw,
            "plug": plug["plug"], "plug_status": plug["status"],
            "water": None if water is None else water == "Yes",
            "lat": _coord(site.get("CampsiteLatitude")), "lng": _coord(site.get("CampsiteLongitude"))}


def fetch_campsites(client, campground_id):
    sites, offset = [], 0
    try:
        while True:
            page = client.get_json(URL.format(id=campground_id, offset=offset), headers=HEADERS)
            items = page.get("RECDATA", [])
            total = page["METADATA"]["RESULTS"]["TOTAL_COUNT"]
            sites.extend(items)
            offset += len(items)
            if not items or offset >= total:
                break
    except RuntimeError:
        return {"types": "unknown", "electric_sites": 0, "amps_counts": {}, "sites": []}
    types = Counter(s.get("CampsiteType") or "UNKNOWN" for s in sites)
    electric = [_detail(s) for s in sites if _is_electric(s.get("CampsiteType"))]
    amps_counts = Counter(str(d["amps"]) if d["amps"] is not None else "unknown" for d in electric)
    per_loop, sample = Counter(), []
    for d in electric:
        if per_loop[d["loop"]] < PER_LOOP_SAMPLE:
            per_loop[d["loop"]] += 1
            sample.append(d)
    return {"types": dict(types), "electric_sites": len(electric), "amps_counts": dict(amps_counts), "sites": sample}
