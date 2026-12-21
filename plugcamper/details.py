from plugcamper.amps import infer_plug, parse_amps

URL = "https://www.recreation.gov/api/camps/campsites/{id}"


def _coord(v):
    return float(v) if v else None


def sample_site_details(client, electric_site_ids_by_loop, per_loop=3):
    out = []
    for loop, ids in electric_site_ids_by_loop.items():
        for sid in ids[:per_loop]:
            try:
                site = client.get_json(URL.format(id=sid)).get("campsite", {})
            except RuntimeError:
                continue
            m = site.get("site_details_map") or {}
            raw = (m.get("electric_hookup") or {}).get("attribute_value")
            water = (m.get("water_hookup") or {}).get("attribute_value")
            amps = parse_amps(raw)
            plug = infer_plug(amps["amps"])
            out.append({
                "site_id": sid, "loop": loop,
                "amps": amps["amps"], "amps_status": amps["status"], "amps_raw": raw,
                "plug": plug["plug"], "plug_status": plug["status"],
                "water": None if water is None else water == "Yes",
                "lat": _coord(site.get("campsite_latitude")),
                "lng": _coord(site.get("campsite_longitude")),
            })
    return out
