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

## Recreation.gov Terms of Service (read 2026-12-21)
Sources: Terms of Service (help.recreation.gov, KB0012294, updated about 9 months before reading) and the Data Access page (recreation.gov/use-our-data). Plain-language reading, not legal advice.

**Permissive (RIDB / data reuse):** federal recreation data is free to use, no need to contact them, and they ask for a link and credit.

**Restrictive (the website's own endpoints):**
- Code of Conduct bars accessing "the Sites by any means other than through the Sites' interface". The unofficial `/api/camps/...` endpoints are not a documented public interface.
- Bars automated means (bots, scripts) that send more requests than a human could reasonably make in the same time, and any "unreasonable or disproportionately large load".
- The Bot Policy lets them block or rate-limit automated access at any time without notice, and names "unauthorized data scraping" and "collection of information without explicit permission" as prohibited.
- Bars using the Sites' software commercially, or combining or integrating the Sites in a service of your own, without written consent from Recreation One Stop and its contractor.
- The terms can change at any time.

**Research disclosure:** this research made roughly 150 to 200 requests to the unofficial endpoints, throttled to about one per second. That is likely more than a human would send. No more testing of these endpoints until a decision is made.

### Consequence for live availability
Calling the unofficial availability endpoints from the app is a real terms-of-service risk, and probably not allowed for a service others use. The app could be blocked at any time. The per-site `electric_hookup` data comes from the same unofficial endpoints, so it carries the same risk. Static campground data from RIDB does not.

Options (decision pending):
1. RIDB for static data, plus deep links into Recreation.gov for availability (prefilled campground and dates). Safe, but no in-app availability.
2. Ask Recreation One Stop for written permission or partner access to availability and per-site data, and build on RIDB meanwhile.
3. Build availability on the unofficial endpoints for personal use only, at human-scale request rates, accepting that it may break or be blocked.

## Official RIDB (ridb.recreation.gov)
**Terms (quoted by the user, 2026-12-21):** no need to contact Recreation.gov before incorporating RIDB data. In exchange, they encourage a link to Recreation.gov and credit, such as "data source: ridb.recreation.gov". Product requirement: show that credit and link wherever RIDB data appears.
This covers RIDB only. Terms for the unofficial `/api/camps/...` endpoints (availability and per-site attributes) are still unchecked.

Requires a free API key. Not tested. Provides facility metadata, not live availability as far as I know.

## Open Charge Map and NREL AFDC
Both returned auth errors without a key (OCM HTTP 403, NREL connection failed). Free keys needed before testing plug types, power levels, and networks.

## OpenStreetMap Overpass
Connection failed in this session (no response), so untested. Retry. Worth checking `power_supply` and `capacity:charging` tags on `tourism=camp_site`.

## California sample (2026-12-21, July 2027 availability month)
Small sample, so treat as indicative only.

**Pass 1: generic search.** 197 California campgrounds found across 12 search points. 32 chosen at random. 1 of 32 had any electric sites: Fallen Leaf (6 cabins, amp attribute reads `N/A`). The rest were non-electric (mostly USFS and NPS tent and standard sites, plus group and boat-in sites).

**Pass 2: searches aimed at RV and hookup campgrounds.** Only 12 California campgrounds came back. 5 of those had electric sites.

| Campground | Sites | Electric sites | Amp attribute on sampled sites |
|---|---|---|---|
| Serrano | 109 | 27 | `30 /30` |
| Dogwood | 87 | 18 | `30`, `50`, `50 /30/50` |
| North Fork (Plumas) | 21 | 4 | missing |
| Meeks Bay Resort | 94 | 44 | missing |
| RV Village, Camp Richardson | 98 | 98 | `30` |

Across the 20 electric sites checked, 12 had an amp value and 8 had none.

### What this means
- Electric sites are rare among Recreation.gov campgrounds in California. They cluster in RV-oriented and concessionaire-run campgrounds (resorts, lake and national park lodging areas). Most federal campgrounds have none.
- Amp data is inconsistent: values come as `30`, `30 /30`, `50`, `50 /30/50`, `N/A`, or are missing. Needs normalising, and a "site is electric but amps unknown" state.
- Even a site marked electric tells you nothing about whether EV charging is allowed or how it is billed.
- The search endpoint is not a reliable way to list all electric campgrounds. A full ingest needs a different enumeration method (for example RIDB facility lists, or walking the search by area).
- Because power sites are rare, the app's value is in finding the few that exist, and in showing honest "unknown" for the rest.

## Overpass (OpenStreetMap)
Retried twice. The TLS connection is reset before any response, and the proxy reports no refusal. Untested. Next step is to retry later or use the official RIDB and an OSM extract instead.

## Impact on the approaches
The unofficial Recreation.gov data answers most of the core campsite power question directly for phase 1, so the inference-heavy part of approach B shrinks. The main risks become access stability and terms of service for the unofficial endpoints, plus parsing fees.

## Next
1. Find a complete way to enumerate California campgrounds with electric sites (RIDB needs a key).
2. Get free keys: RIDB, Open Charge Map, NREL.
3. Retry Overpass later.
4. Decide the availability approach (see Recreation.gov Terms of Service above).
5. Check what RIDB exposes for campsites (it may include electric hookup details), since that is the safe source.
