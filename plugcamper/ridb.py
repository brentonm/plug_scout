BASE = "https://ridb.recreation.gov/api/v1/facilities?state=CA&activity=CAMPING&limit=50&offset={offset}"
HEADERS = {"apikey": "placeholder"}


def _coord(v):
    return float(v) if v else None


def list_campgrounds(client):
    out, offset = [], 0
    while True:
        page = client.get_json(BASE.format(offset=offset), headers=HEADERS)
        items = page.get("RECDATA", [])
        total = page["METADATA"]["RESULTS"]["TOTAL_COUNT"]
        for f in items:
            if f.get("Reservable") and f.get("Enabled"):
                lat, lng = _coord(f.get("FacilityLatitude")), _coord(f.get("FacilityLongitude"))
                if lat is None or lng is None:
                    lat = lng = None
                out.append({"id": str(f["FacilityID"]), "name": f["FacilityName"], "lat": lat, "lng": lng})
        offset += len(items)
        if not items or offset >= total:
            return out
