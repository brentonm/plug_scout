---
title: Plug Camper - API Research Findings
status: in-progress
created: 2026-12-21
tags: [plug-camper, research, api]
---

# API research findings (2026-12-21)

Tested from a cloud container. Nothing below needs an account except where noted.

## Recreation.gov (unofficial `/api/camps/...` endpoints, no key needed)
Not the official RIDB API. These are the endpoints the website itself uses. They are undocumented and could change or be restricted. Terms of service need review before any real use.

| Endpoint | Returns |
|---|---|
| `/api/camps/availability/campground/{id}/month?start_date=` | Every site in a campground with a day-by-day status (`NYR` = not yet released, plus Available/Reserved/Closed), `campsite_type`, `loop`, people and capacity |
| `/api/camps/campsites/{site_id}` | Per-site latitude and longitude, equipment limits, and an `attributes` list |
| `/api/camps/campgrounds/{id}` | Campground description, directions, rules, phone, fee description (free text), coordinates |
| `/api/search?q=&lat=&lng=&radius=&entity_type=campground` | Campgrounds near a point |

### Key finding: per-site power data exists and is structured
- `campsite_type` is a clean category, for example `STANDARD NONELECTRIC` and `RV ELECTRIC`.
- Electric sites carry an `electric_hookup` attribute with amps, for example `30` with units `amp`. Water hookup is a separate attribute.
- Verified: Upper Pines (Yosemite, id 232447): 237 sites, all non-electric. RV Village at Camp Richardson (id 10305470): 98 sites, all `RV ELECTRIC`, the site checked was 30 amp.
- Not yet verified: how often 50 amp, 20 amp, or "EV allowed" appear, and whether the attribute is filled in consistently.

### Gaps
- Plug type (NEMA 14-50 vs TT-30 and so on) is not stated, only amperage. Likely inferable: 30 amp usually means TT-30, 50 amp usually means 14-50. Mark as inferred.
- Fees: only template names (`PeakWateronly`) per site. Dollar amounts and any electric surcharge appear to be in free text (`facility_use_fee_description`). Needs parsing.
- Whether EV charging is permitted at a given electric site is not a field. Policy is likely in rules text.
- Availability call is per campground per month, so searching many campgrounds means many calls. Needs caching and polite rate limiting.

## Official RIDB (ridb.recreation.gov)
Requires a free API key. Not tested. Provides facility metadata, not live availability as far as I know.

## Open Charge Map and NREL AFDC
Both returned auth errors without a key (OCM HTTP 403, NREL connection failed). Free keys needed before testing plug types, power levels, and networks.

## OpenStreetMap Overpass
Connection failed in this session (no response), so untested. Retry. Worth checking `power_supply` and `capacity:charging` tags on `tourism=camp_site`.

## Impact on the approaches
The unofficial Recreation.gov data answers most of the core campsite power question directly for phase 1, so the inference-heavy part of approach B shrinks. The main risks become access stability and terms of service for the unofficial endpoints, plus parsing fees.

## Next
1. Get free keys: RIDB, Open Charge Map, NREL.
2. Sample 20 to 30 California campgrounds and measure how many sites have `electric_hookup` and what amps.
3. Retry Overpass.
4. Review Recreation.gov terms of service.
