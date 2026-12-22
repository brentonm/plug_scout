---
title: Plug Camper - First run and data quality
status: run complete, enumeration gap found
created: 2026-12-21
tags: [plug-camper, research, data]
---

# First run (2026-12-21)

## What happened
- RIDB enumeration worked: **391 reservable California campgrounds**.
- The index stage (unofficial `www.recreation.gov/api/camps/availability/...`) was **blocked (HTTP 403 or 429) after 22 of 391 campgrounds**, 37 requests total at 5 seconds apart. The pipeline stopped itself as designed. Nothing was retried or worked around.
- Block recorded for 2026-12-21 in `data/state.json`. Nothing more is sent to that host today.
- Possible causes (not confirmed): the earlier 150 to 200 research requests from the same address, the client identity, or bot detection at any rate. This is the risk the Terms of Service warned about.

## Data so far
22 campgrounds indexed, 1 with electric sites. Too small to judge data quality. The success test (is amperage known for enough electric campgrounds) is not yet answerable.

## Important finding: the official API has the same data
`GET https://ridb.recreation.gov/api/v1/facilities/{id}/campsites` (key required, header `apikey`) returned, for two test campgrounds:
- `CampsiteType`, for example `RV NONELECTRIC` and `RV ELECTRIC`
- `Loop`
- An `ATTRIBUTES` list including `Electricity Hookup` with an amp value (`30` at RV Village, Camp Richardson)
- Paged (`TOTAL_COUNT` 240 for Upper Pines, 98 for RV Village)

This is the official, documented API whose data reuse is explicitly allowed (credit and link requested), so it avoids the Terms of Service problem for site type and amperage. What it does not give: live availability (still a link out to Recreation.gov).

## Options
1. Switch the index and detail stages to the RIDB campsites endpoint (recommended). More requests overall because of paging, but all official and rate-limit friendly.
2. Wait and resume the unofficial endpoint tomorrow at a much slower rate. Risk of being blocked again.
3. Stop the data project.

## Decision (2026-12-21)
Owner chose option 1. The pipeline now uses the RIDB campsites endpoint only. The unofficial endpoints are not called. A fresh run is in progress at the spec limits (5 seconds apart, 300 requests a day), so it needs several days; results will be added here.

## Interim result, official RIDB run, day 1 (2026-12-21)
The run reached the 300-request daily cap with **195 of 391 campgrounds** done (about 1.5 requests per campground). No blocks, no errors, no unknown site types.

| Measure | Result |
|---|---|
| Campgrounds with electric sites | 11 of 195 (about 6 percent) |
| Electric campgrounds with at least one known amp value | 5 of 11 |
| Electric sites by amps | 50 A: 17, 30 A: 12, 100 A: 1, 15 A: 1, unknown: 12 |
| Chargers | not run yet (runs after all campsites are done) |

Largest so far: Dogwood (18 electric sites, 12 at 30 A and 6 at 50 A), Sycamore Grove (10 at 50 A), Fallen Leaf (6 cabins, amps unknown).

Caveats: this is the first half of RIDB's list, so resort-style campgrounds such as RV Village at Camp Richardson (98 electric sites) are probably still to come, and the electric share will likely rise. Amperage is missing for a large share of electric sites (12 of 43, about 28 percent), mostly cabins and a few campgrounds. A hookup of 100 A or 15 A shows up, so plug inference only covers 20, 30 and 50 A.

Remaining at the default limits: about 1 more day for campsites, plus a few days' worth of chargers requests, so about 2 more days. With `--min-interval 2 --daily-cap 1000` it would finish in roughly 15 minutes.

## Final result, official RIDB run (finished 2026-12-22)
All 391 campgrounds fetched at 2 seconds apart (about 600 requests in total over two days). No blocks, no errors, no unknown site types.

| Measure | Result |
|---|---|
| Campgrounds in the list | 391 |
| Campgrounds with electric sites | 24 (6 percent), 169 electric sites |
| Electric sites by amps | 30 A: 86, 50 A: 60, unknown: 17, 20 A: 3, 15 A: 2, 100 A: 1 |
| Electric sites with a known amp value | 152 of 169 (90 percent) |
| Electric campgrounds where every electric site has amps | 13 of 24 |
| Electric campgrounds with no amp data at all | 11 of 24 (mostly cabins and small sites) |
| Electric campgrounds with a public charger within 10 miles | 12 of 24 (10 with DC fast), nearest one 0.4 to 8.6 miles, median 2.4 |
| Electric campgrounds missing coordinates | 0 |

Largest: Codorniz Recreation Area (33: 21 at 50 A, 12 at 30 A), Serrano (27 at 30 A), Island Park (21), Dogwood (18), Furnace Creek (17 at 50 A).

Success test from the design: amperage is known for 90 percent of electric sites, so the data is good enough to build on.

## Enumeration gap (important)
The list comes from RIDB with `state=CA&activity=CAMPING`. Two campgrounds found earlier through the website, RV Village at Camp Richardson (98 electric sites) and Meeks Bay Resort, are in RIDB as reservable, enabled campgrounds but have **no address and no activities recorded**, so that query never returns them. They are resort-style, concessionaire-run campgrounds, exactly the kind most likely to have hookups, so the electric count above is probably too low.

Likely fix: enumerate by location (latitude, longitude and radius across California, filtering to type `Campground` and reservable) instead of by state and activity. Needs a test-first change to `plugcamper/ridb.py`, a grid of search points, and a re-run for the newly found campgrounds only (the 391 are cached).
