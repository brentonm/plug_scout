---
title: Plug Camper - Product and Development Plan
status: brainstorming
created: 2026-12-21
tags: [plug-camper, ev, camping, plan]
---

# Plug Camper: Product and Development Plan

Living document. Each chunk below gets worked through in its own session, and decisions get recorded here so no context is lost.

## 1. Problem
EV owners who camp can't easily tell whether a campsite has power, which plug it has (NEMA 14-50, 5-20, J1772, etc.), how fast it charges, or what it costs. Charging while camping changes trip range and capability, so it affects *which campsite to book*.

## 2. Primary use case (confirmed by user)
**Choosing which campsite to book.** The user compares candidate campsites by their charging situation, and that decides the booking. Live "I'm stuck in a parking lot" lookups are secondary.

Implication: design around search, compare and trip-range planning, not real-time navigation.

## 3. Working assumptions (not yet confirmed)
- Personal or community tool for EV owners who camp, not a commercial product yet.
- Public data is strong for charging stations, thin for campsite-level power. The gap is the core of the product.
- The missing campsite power data will need inference (text, reviews) and/or crowdsourcing.

## 4. Candidate data sources (to verify in the research chunk)
| Need | Candidate | Notes |
|---|---|---|
| Public chargers | Open Charge Map, NREL AFDC | plug types, power, network |
| Federal campgrounds | Recreation.gov RIDB, NPS API | amenities, sometimes electric hookups |
| State/private campgrounds | patchy, varies by state | may need scraping or OSM |
| Map/geo data | OpenStreetMap (Overpass) | tags like `power_supply`, `capacity:charging` |
| Routing | OSRM / OpenRouteService | range between stops |
| Weather/elevation | Open-Meteo | range impact |

Open question: licensing and rate limits for each.

## 5. Core product ideas
- Per-campsite "EV readiness" record: power available (y/n/unknown), outlet type, amps, fees, source, confidence.
- Confidence scoring, so unknown is shown honestly instead of guessed.
- Compare view for shortlisted campsites.
- Trip range planner: arrival state of charge, charge gained at camp, next leg.
- Crowdsourced corrections.

## 6. Open questions
1. ~~Region~~ Decided: phase 1 is Recreation.gov sites; phase 2 expands to California state-level booking systems.
2. Platform: web app, mobile, or both?
3. Is crowdsourcing in scope for v1?
4. Does the user's own vehicle profile (battery, efficiency, charge port, adapters) feed range math?
5. ~~Booking: link out only, or live availability?~~ Decided: live availability is in scope (see decision log). Open: which booking systems, and does the app book or link out to book?
6. Availability access: official RIDB data does not expose live availability as far as I know. Availability likely means unofficial endpoints or partner access, with terms-of-service and stability risk. Verify in the research chunk.

## 7. Work chunks (proposed order)
1. Data source research and verification (what each API really returns)
2. Data model for the campsite EV record and confidence
3. Approaches and architecture (to be laid out and chosen)
4. Ingestion and gap-filling strategy
5. Search and compare experience
6. Trip range planning
7. Crowdsourcing and corrections
8. Build plan and milestones

## 8. Decision log
- 2026-12-21: Primary use case is picking a campsite to book.
- 2026-12-21: Live site availability is in scope, alongside EV charging info.
- 2026-12-21: Phase 1 = Recreation.gov sites. Phase 2 = California state region.
- 2026-12-21: Availability and per-site power use the unofficial Recreation.gov endpoints, for personal use only, at human-scale request rates with caching. User chose this knowing the terms-of-service risk (see 01-api-research.md). Not for sharing or commercial use without written permission.
- 2026-12-21: Build approach B (slow background index plus on-demand lookups). Delivered as a web app that works well on mobile.
- 2026-12-21: Plan lives in Obsidian; copy kept in repo at `docs/plan/` until a vault connection exists.
