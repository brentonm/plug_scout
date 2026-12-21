---
title: Plug Camper lean phase (phase 0) design
status: draft, awaiting approval
created: 2026-12-21
supersedes_for_now: 2026-12-21-plug-camper-design.md (kept as the later full version)
---

# Lean phase: build the data first

## Why
The owner wants to know which campsites can charge a car. The cheapest way to find out whether that data is good enough is to build the dataset and a plain page to read it, before building an app. Availability stays on Recreation.gov (link out), which removes the biggest terms-of-service and upkeep risk.

## Existing tools check (web search, 2026-12-21)
- Campflare provides free Recreation.gov availability and cancellation alerts. Hipcamp offers them too. Recreation.gov has its own bell alerts. So alerts are already covered.
- Hipcamp can filter for electric hookups and shows an EV charger layer. PlugShare filters by outlet type with driver reviews (a source says it lists the most chargers; whether it lists campsite hookups specifically is unconfirmed).
- Not found: a tool that shows per-site amperage on federal Recreation.gov campgrounds together with nearby public chargers. That is the gap this project fills. Not exhaustively verified; try PlugShare and Hipcamp by hand for a California trip.

## Goals
- A list of California Recreation.gov campgrounds that have electric sites, with site counts by type and amperage where known, each field labelled known, inferred or unknown.
- Nearby public chargers for those campgrounds (once keys exist).
- A private static page: filter by electric and amps, list and map, each row linking to the campground on Recreation.gov, with credit ("data source: Recreation.gov").
- A measure of data quality: how many campgrounds have electric sites, and for what share the amperage is known.

## Non-goals
Live availability in the app, vehicle and range math, accounts, sharing, other booking systems, any server or database.

## Source change (2026-12-21, owner decision)
The unofficial recreation.gov endpoints blocked the first run, so the index and details steps now use the official RIDB campsites endpoint (`/api/v1/facilities/{id}/campsites`). It returns site type, loop, coordinates and the Electricity and Water Hookup attributes for every site, so one paged fetch per campground replaces both steps (stage name `campsites`). No unofficial endpoint is used any more. Amps are counted over all electric sites (`amps_counts`), with up to 3 sample sites per loop kept for display. Live availability stays a link out to Recreation.gov.

## How it runs
1. **Enumerate** California campgrounds: RIDB list if the key is added, otherwise a grid of the Recreation.gov search endpoint (this found 197 in an earlier test and is likely incomplete).
2. **Index:** one availability request per campground, for one future month, reveals every site's type (for example `RV ELECTRIC`).
3. **Details:** for campgrounds with electric sites, fetch up to 3 sites per loop and normalise amps to a number or unknown. Infer plug type (30 amp to TT-30, 50 amp to 14-50) and mark it inferred.
4. **Chargers:** Open Charge Map and NREL within about 10 miles of each electric campground, once keys are added.
5. **Output:** `data/campgrounds.json` and a generated static page.

## Request limits (personal use, terms of service risk accepted by owner)
One request at a time, at least 5 seconds apart, at most 300 requests a day, stop immediately on any 403 or 429 and resume the next day, results cached to disk so nothing is fetched twice. Roughly 300 campgrounds takes about 25 minutes.

## Success
After using the page to plan one real trip, the owner finds it more useful than checking Hipcamp or PlugShare alone. If amperage is known for only a small share of electric campgrounds, reconsider before building the app.

## My calls
- Python scripts for the data pass and a plain HTML and JavaScript page for viewing, since no server is needed. Maps via Leaflet and OpenStreetMap tiles (hosts need allowing).
- Data files kept in the repo under `data/`.

## Left to the builder
Exact file layout, normalisation rules for the amp strings (`30`, `30 /30`, `50 /30/50`, `N/A`), page styling.
