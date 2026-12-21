from collections import Counter

URL = ("https://www.recreation.gov/api/camps/availability/campground/{id}/month"
       "?start_date={start}T00%3A00%3A00.000Z")
_UNKNOWN = {"types": "unknown", "electric_sites": 0, "site_ids_by_loop": {}}


def _is_electric(site_type):
    t = site_type.upper().replace(" ", "")
    return "ELECTRIC" in t and "NONELECTRIC" not in t


def index_campground(client, campground_id, month_start):
    try:
        data = client.get_json(URL.format(id=campground_id, start=month_start))
    except RuntimeError:
        return dict(_UNKNOWN, site_ids_by_loop={})
    sites = data.get("campsites")
    if not isinstance(sites, dict):
        return dict(_UNKNOWN, site_ids_by_loop={})
    types = Counter(s["campsite_type"] for s in sites.values())
    by_loop, electric = {}, 0
    for sid, s in sites.items():
        if _is_electric(s["campsite_type"]):
            electric += 1
            by_loop.setdefault(s.get("loop") or "", []).append(str(sid))
    return {"types": dict(types), "electric_sites": electric, "site_ids_by_loop": by_loop}
