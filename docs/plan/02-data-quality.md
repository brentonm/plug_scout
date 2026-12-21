---
title: Plug Camper - First run and data quality
status: switched to RIDB campsites endpoint, rerun in progress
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
