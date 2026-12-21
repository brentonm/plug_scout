---
title: Plug Camper design
status: draft, awaiting approval
created: 2026-12-21
---

# Plug Camper design

## Intent and why
An EV owner who camps needs to know which campsites can charge the car, because charging at camp changes trip range and capability. Today that information is scattered or missing. This app helps one person pick which campsite to book by showing power, plug and amperage, fees, live availability and nearby public chargers in one place.

Primary moment of use: choosing which campsite to book, weeks or months ahead. Secondary: checking range on the trip.

## Goals
- Find California and other Recreation.gov campgrounds that have electric sites, then compare them.
- Per site: electric or not, amperage, inferred plug type, water hookup, live availability for chosen dates.
- Honest "unknown" and a confidence label wherever data is missing or inferred. Never guess silently.
- Nearby public chargers (Open Charge Map, NREL) as a fallback or complement.
- Simple range check: does this trip work, and how much charging is needed at camp.
- Works well on a phone browser and on desktop.
- Credit and link Recreation.gov wherever its data appears ("data source: Recreation.gov", "data source: ridb.recreation.gov").

## Non-goals
- Booking or holding sites. The app links to Recreation.gov to book.
- Multi-user accounts, public sharing, or any commercial use (see constraints).
- Non-Recreation.gov booking systems in v1. California state systems come in phase 2.
- Turn-by-turn navigation.

## Anti-goals (a failure even if it works)
- Hammering Recreation.gov or getting blocked.
- Showing "has power" when the data does not say so.
- Looking like an official Recreation.gov product.

## Constraints
- Personal use only. Availability and per-site data come from Recreation.gov's unofficial website endpoints, which the Terms of Service likely do not permit for a shared or commercial service, and which can be blocked or change without notice (see `docs/plan/01-api-research.md`). The owner accepted this risk for personal use.
- Human-scale request rates: one request at a time, at least a few seconds apart, a daily cap, backoff on any error, and no parallel crawling. Cache aggressively.
- RIDB, Open Charge Map and NREL require free API keys, held as server-side secrets.
- Data shape is messy: amperage values vary (`30`, `30 /30`, `50 /30/50`, `N/A`, missing).

## Approaches considered
- **A. On-demand lookups with caching only.** Simple, low traffic, but cannot answer "which campgrounds have electric sites".
- **B. Slow background index plus on-demand lookups. Chosen.** A low-rate weekly pass builds a list of campgrounds and their site types so electric campgrounds can be filtered. Per-site amps, chargers and availability are fetched when a campground is opened.
- **C. Data first, interface later.** Good for checking data quality, but nothing usable early. Partly folded into B's build order.

## Design

### Data and flow
1. **Index job (weekly, slow).** Enumerate California Recreation.gov campgrounds (RIDB list, with the search endpoint as a fallback). For each, one availability call per month window reveals every site's type, for example `RV ELECTRIC`. Store campground, site counts by type, and whether any electric sites exist.
2. **Detail fetch (on open, cached about 30 days).** For a campground with electric sites, fetch per-site attributes for a sample per loop (not all sites): amps, water, coordinates. Normalise amperage into a number or "unknown". Infer plug (30 amp to TT-30, 50 amp to 14-50) and label it inferred.
3. **Availability (on open, never stored beyond a few minutes).** Fetch for the chosen dates, one campground at a time through the rate limiter.
4. **Chargers.** Query Open Charge Map and NREL near the campground, cached about 7 days, merged and de-duplicated.
5. **Range check.** User keeps one vehicle profile (battery kWh, efficiency, charge connector and adapters). Given start, camp and end locations, estimate energy for each leg and show the charge needed at camp. Routing from a hosted routing service, chosen later.

### Screens (mobile first)
- **Search:** map plus list, filters for electric, minimum amps, dates, area. Cards show confidence labels.
- **Campground:** site types and counts, amps, plug (inferred tag), availability calendar, nearby chargers, fee text, "Book on Recreation.gov" link, source credit.
- **Compare:** shortlist side by side.
- **Trip:** range check for a chosen campground.

### Record per campground and site
Fields for electric (yes, no, unknown), amps (number or unknown), plug (value plus inferred flag), source (RIDB, unofficial endpoint, charger API), last checked, and confidence.

### Errors
Any blocked, throttled or changed response stops that job, shows stale data labelled with its age, and never retries faster. A visible "data may be stale" state.

## Build calls (mine, not discussed with the owner)
- **Stack:** TypeScript. One web app (Next.js, React, responsive, installable as a PWA), SQLite database for the cache and index, a scheduled job for the weekly index.
- **Maps:** Leaflet with OpenStreetMap tiles. Tile and routing hosts will need to be allowed in the build environment.
- **Access:** single user, one shared password, since it is personal.
- **Hosting:** runs locally or on one small server; decided at build time.
- **Vehicle profile:** included in v1 as a simple form (the owner has not yet confirmed).
- **Out of scope for v1:** crowdsourced corrections, user accounts, California state booking systems.

## Left to the builder
Exact rate limits and cache lifetimes, UI details, the routing provider, how to sample sites per loop, and database schema.

## Open items for the owner
1. Approve this design, or change it.
2. Confirm the vehicle profile belongs in v1.
3. API keys (RIDB, Open Charge Map, NREL) added to the environment.
