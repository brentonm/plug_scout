URL = ("https://developer.nlr.gov/api/alt-fuel-stations/v1/nearest.json"
       "?latitude={lat}&longitude={lng}&radius={r}&fuel_type=ELEC&limit={limit}")
HEADERS = {"X-Api-Key": "placeholder"}


def nearby_chargers(client, lat, lng, radius_miles=10, limit=10):
    data = client.get_json(URL.format(lat=lat, lng=lng, r=radius_miles, limit=limit), headers=HEADERS)
    out = []
    for s in data.get("fuel_stations", []):
        if s.get("access_code") != "public":
            continue
        out.append({
            "name": s.get("station_name"), "lat": s.get("latitude"), "lng": s.get("longitude"),
            "miles": s.get("distance"), "network": s.get("ev_network"),
            "connectors": s.get("ev_connector_types") or [],
            "dc_fast_ports": s.get("ev_dc_fast_num") or 0,
            "level2_ports": s.get("ev_level2_evse_num") or 0,
            "access": s.get("access_code"),
        })
    return out
