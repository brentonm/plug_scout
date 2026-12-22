# Plug Camper Lean Phase Implementation Plan

> **Amended 2026-12-21:** Tasks 5 and 6 were replaced by one task using the official RIDB campsites endpoint (`plugcamper/campsites.py`, `fetch_campsites`), and the unofficial endpoints are no longer used. See the Source change section of the spec and the ledger rulings.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a slow, resumable data pass that lists California Recreation.gov campgrounds with electric sites (amps known, inferred or unknown, plus nearby public chargers) and a private static page to browse it.

**Architecture:** A small Python package fetches through one throttled, cached client. A resumable pipeline (enumerate, index, details, chargers) writes `data/campgrounds.json`. A static HTML page reads that file. No server or database.

**Tech Stack:** Python 3.13 standard library plus pytest, plain HTML and JavaScript, Leaflet with OpenStreetMap tiles.

**Spec:** `docs/superpowers/specs/2026-12-21-lean-phase-design.md` (research context in `docs/plan/01-api-research.md`)

## Global Constraints

- Personal use only. Unofficial `recreation.gov/api/camps/...` endpoints are used; the owner accepted the terms-of-service risk.
- One request at a time, at least 5 seconds apart, at most 300 requests per day, stop on the first 403 or 429, resume next day.
- Nothing is fetched twice: responses cached to disk under `data/cache/`.
- Credit and link on the page: "data source: Recreation.gov" linking to recreation.gov, and "data source: ridb.recreation.gov" where RIDB data shows.
- Every electric, amps and plug field carries a status of `known`, `inferred` or `unknown`. Never present a guess as fact.
- Keys are network secrets injected by the proxy: send `apikey: placeholder` (RIDB) and `X-Api-Key: placeholder` (NLR); never read, print or commit a real key.
- Unofficial endpoints need the header `User-Agent: Mozilla/5.0 (personal research)`; RIDB returned HTTP 200 with that setup.
- Python 3.13, standard library only for runtime code.

## Review Focus

1. A 403 or 429 mid-run: stop at once, keep progress, do not retry faster. (Task 2, Task 8)
2. Amp strings of every shape seen: `30`, `30 /30`, `50 /30/50`, `N/A`, empty, missing. (Task 3)
3. A campground whose availability call fails or has no `campsites`: record `types: unknown`, never "no electric". (Task 5)
4. Interrupted run: restart makes zero repeat requests and the daily count survives restart. (Task 2, Task 8)
5. Campground with missing or zero coordinates: appears in the list, not on the map. (Task 9)
6. Filter that matches nothing: page shows an empty-state message, not a blank screen. (Task 9)

## File Structure

- `plugcamper/limiter.py`: rate limit and daily cap, persisted.
- `plugcamper/client.py`: cached, throttled JSON GET; `Blocked` exception.
- `plugcamper/amps.py`: amp parsing and plug inference.
- `plugcamper/ridb.py`: enumerate California campgrounds.
- `plugcamper/index.py`: availability call to site-type summary.
- `plugcamper/details.py`: sampled per-site amps.
- `plugcamper/chargers.py`: nearby public chargers from NLR.
- `plugcamper/pipeline.py`: resumable orchestration and `python -m plugcamper.pipeline`.
- `site/index.html`, `site/app.js`, `site/style.css`: static page.
- `tests/`: one test file per module, fixtures in `tests/fixtures/`.
- `data/` holds output and cache; `data/cache/` is git-ignored, `data/campgrounds.json` is committed.

---

### Task 1: Rate limiter

**Files:** Create `plugcamper/__init__.py`, `plugcamper/limiter.py`, `tests/test_limiter.py`, `.gitignore` (add `data/cache/`, `data/state.json`, `__pycache__/`)

**Interfaces:**
- Produces: `class DailyCapReached(Exception)`; `class Limiter(state_path: str, min_interval: float = 5.0, daily_cap: int = 300, clock=time.time, sleep=time.sleep, today=lambda: date.today().isoformat())` with `wait() -> None`. `wait()` sleeps until `min_interval` has passed since the last call, raises `DailyCapReached` when the persisted count for today is already `daily_cap`, and otherwise increments and saves the count to `state_path` (JSON `{"date": ..., "count": ...}`).

- [ ] **Step 1: Write failing tests** in `tests/test_limiter.py`: `test_sleeps_to_enforce_interval` (fake clock and sleep, two calls 1s apart sleep 4.0s), `test_raises_at_daily_cap` (cap 2, third `wait()` raises `DailyCapReached`), `test_count_survives_new_instance` (second `Limiter` on same file sees count 1), `test_count_resets_on_new_day` (change `today`, count restarts at 1).
- [ ] **Step 2: Run** `python3 -m pytest tests/test_limiter.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement `Limiter`** in `plugcamper/limiter.py` as specified; missing or corrupt state file means a fresh count.
- [ ] **Step 4: Run** the same command. Expected: 4 passed.
- [ ] **Step 5: Commit** `git add plugcamper tests .gitignore && git commit -m "Add rate limiter with persisted daily cap"`

### Task 2: Cached client

**Files:** Create `plugcamper/client.py`, `tests/test_client.py`

**Interfaces:**
- Consumes: `Limiter` from Task 1.
- Produces: `class Blocked(Exception)`; `class Client(cache_dir: str, limiter: Limiter, opener=urllib.request.urlopen)` with `get_json(url: str, headers: dict | None = None) -> dict`. A cached URL returns from disk without calling the limiter or opener. A live fetch calls `limiter.wait()` first, saves the body under a filename derived from a SHA-256 of the URL, and returns parsed JSON. HTTP 403 or 429 raises `Blocked`; other HTTP errors raise `RuntimeError` with the status and URL and are not cached.

- [ ] **Step 1: Write failing tests**: `test_second_get_uses_cache` (opener called once, limiter once), `test_403_raises_blocked_and_is_not_cached`, `test_429_raises_blocked`, `test_500_raises_runtimeerror_not_cached`, `test_default_user_agent_header_sent` (fake opener captures the request).
- [ ] **Step 2: Run** `python3 -m pytest tests/test_client.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `Client`** in `plugcamper/client.py`. Default header `User-Agent: Mozilla/5.0 (personal research)`, merged with passed headers. Timeout 30 seconds.
- [ ] **Step 4: Run** the tests. Expected: 5 passed.
- [ ] **Step 5: Commit** `git add plugcamper/client.py tests/test_client.py && git commit -m "Add cached throttled client"`

### Task 3: Amps and plug inference

**Files:** Create `plugcamper/amps.py`, `tests/test_amps.py`

**Interfaces:**
- Produces: `parse_amps(raw: str | None) -> dict` returning `{"amps": int | None, "status": "known" | "unknown", "raw": str | None}`; `infer_plug(amps: int | None) -> dict` returning `{"plug": str | None, "status": "inferred" | "unknown"}`.

- [ ] **Step 1: Write failing tests** as a parametrised table: `"30"` gives 30 known; `"30 /30"` gives 30; `"50 /30/50"` gives 50 (highest value wins); `"50"` gives 50; `"N/A"`, `""`, `None`, `"yes"` give amps `None`, status `unknown`. `infer_plug`: 30 gives `{"plug": "TT-30", "status": "inferred"}`, 50 gives `"14-50"` inferred, 20 gives `"5-20"` inferred, 15, 25 and `None` give plug `None`, status `unknown`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_amps.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** both functions: extract integers with a regex and take the maximum; only 20, 30 and 50 map to plugs.
- [ ] **Step 4: Run** the tests. Expected: all pass.
- [ ] **Step 5: Commit** `git add plugcamper/amps.py tests/test_amps.py && git commit -m "Add amp parsing and plug inference"`

### Task 4: Enumerate California campgrounds (RIDB)

**Files:** Create `plugcamper/ridb.py`, `tests/test_ridb.py`, `tests/fixtures/ridb_page.json` (copy the shape: `METADATA.RESULTS.TOTAL_COUNT`, `RECDATA` list with `FacilityID`, `FacilityName`, `FacilityTypeDescription`, `FacilityLatitude`, `FacilityLongitude`, `Reservable`, `Enabled`)

**Interfaces:**
- Consumes: `Client.get_json`.
- Produces: `list_campgrounds(client: Client) -> list[dict]`, each `{"id": str, "name": str, "lat": float | None, "lng": float | None}`. Pages `https://ridb.recreation.gov/api/v1/facilities?state=CA&activity=CAMPING&limit=50&offset=N` with header `apikey: placeholder` until `offset >= TOTAL_COUNT`. Keeps only entries with `Reservable` true and `Enabled` true. Latitude or longitude of 0 or missing becomes `None`.

- [ ] **Step 1: Write failing tests** with a fake client serving two fixture pages: `test_pages_until_total_count`, `test_filters_unreservable_and_disabled`, `test_zero_coordinates_become_none`, `test_sends_apikey_header`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_ridb.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `list_campgrounds`** as specified.
- [ ] **Step 4: Run** the tests. Expected: 4 passed.
- [ ] **Step 5: Commit** `git add plugcamper/ridb.py tests/test_ridb.py tests/fixtures && git commit -m "Add RIDB campground enumeration"`

### Task 5: Site-type index

**Files:** Create `plugcamper/index.py`, `tests/test_index.py`, `tests/fixtures/availability_electric.json` (a campground with `RV ELECTRIC` and `STANDARD NONELECTRIC` sites), `tests/fixtures/availability_none.json`

**Interfaces:**
- Consumes: `Client.get_json`.
- Produces: `index_campground(client: Client, campground_id: str, month_start: str) -> dict` returning `{"types": dict[str, int] | "unknown", "electric_sites": int, "site_ids_by_loop": dict[str, list[str]]}`. URL `https://www.recreation.gov/api/camps/availability/campground/{id}/month?start_date={month_start}T00%3A00%3A00.000Z`. A type counts as electric when it contains `ELECTRIC` and does not contain `NONELECTRIC`. A `Blocked` exception propagates; a `RuntimeError` or a response without `campsites` yields `types: "unknown"`, `electric_sites: 0`. `month_start` is the first day of a month at least 2 months ahead, chosen by the pipeline.

- [ ] **Step 1: Write failing tests**: `test_counts_types_and_electric_sites`, `test_nonelectric_not_counted_as_electric`, `test_groups_site_ids_by_loop`, `test_missing_campsites_key_is_unknown`, `test_runtime_error_is_unknown_not_zero`, `test_blocked_propagates`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_index.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `index_campground`** as specified.
- [ ] **Step 4: Run** the tests. Expected: 6 passed.
- [ ] **Step 5: Commit** `git add plugcamper/index.py tests/test_index.py tests/fixtures && git commit -m "Add campground site-type index"`

### Task 6: Sampled site details

**Files:** Create `plugcamper/details.py`, `tests/test_details.py`, `tests/fixtures/campsite_30amp.json`, `tests/fixtures/campsite_noamp.json`

**Interfaces:**
- Consumes: `Client.get_json`, `parse_amps`, `infer_plug`, `index_campground` output.
- Produces: `sample_site_details(client: Client, electric_site_ids_by_loop: dict[str, list[str]], per_loop: int = 3) -> list[dict]`, each `{"site_id", "loop", "amps": int | None, "amps_status", "amps_raw", "plug", "plug_status", "water": bool | None, "lat": float | None, "lng": float | None}`. URL `https://www.recreation.gov/api/camps/campsites/{site_id}`. Reads `campsite.site_details_map.electric_hookup.attribute_value` and `water_hookup.attribute_value == "Yes"`. Takes the first `per_loop` site ids of each loop. A `RuntimeError` on one site skips that site; `Blocked` propagates. Note: the caller passes only electric site ids, so `index_campground` must also expose electric ids; extend its `site_ids_by_loop` to include only electric sites.

- [ ] **Step 1: Write failing tests**: `test_reads_amps_and_water`, `test_missing_amp_attribute_is_unknown`, `test_samples_at_most_per_loop`, `test_runtime_error_skips_site`, `test_blocked_propagates`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_details.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `sample_site_details`** as specified.
- [ ] **Step 4: Run** the tests and `tests/test_index.py`. Expected: all pass (confirm Task 5 still passes with electric-only `site_ids_by_loop`).
- [ ] **Step 5: Commit** `git add plugcamper tests && git commit -m "Add sampled per-site details"`

### Task 7: Nearby chargers (NLR)

**Files:** Create `plugcamper/chargers.py`, `tests/test_chargers.py`, `tests/fixtures/nlr_nearest.json`

**Interfaces:**
- Consumes: `Client.get_json`.
- Produces: `nearby_chargers(client: Client, lat: float, lng: float, radius_miles: float = 10, limit: int = 10) -> list[dict]`, each `{"name", "lat", "lng", "miles", "network", "connectors": list[str], "dc_fast_ports": int, "level2_ports": int, "access": str}`. URL `https://developer.nlr.gov/api/alt-fuel-stations/v1/nearest.json?latitude={lat}&longitude={lng}&radius={r}&fuel_type=ELEC&limit={limit}` with header `X-Api-Key: placeholder`. Null port counts become 0. Only `access_code == "public"` stations are kept.

- [ ] **Step 1: Write failing tests**: `test_maps_fields`, `test_null_ports_become_zero`, `test_non_public_filtered`, `test_sends_api_key_header_and_params`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_chargers.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `nearby_chargers`** as specified.
- [ ] **Step 4: Run** the tests. Expected: 4 passed.
- [ ] **Step 5: Commit** `git add plugcamper/chargers.py tests/test_chargers.py tests/fixtures && git commit -m "Add NLR nearby chargers"`

### Task 8: Resumable pipeline

**Files:** Create `plugcamper/pipeline.py`, `tests/test_pipeline.py`

**Interfaces:**
- Consumes: Tasks 1 to 7.
- Produces: `run(data_dir: str, client: Client, today: date, stages: tuple[str, ...] = ("enumerate", "index", "details", "chargers")) -> dict` and a CLI `python3 -m plugcamper.pipeline --data data` that builds a real `Limiter` (`data/state.json`) and `Client` (`data/cache`). Output file `data/campgrounds.json`: `{"generated": iso date, "campgrounds": [{"id","name","lat","lng","types","electric_sites","sites":[detail dicts],"chargers":[...],"stages_done":[...]}]}`. The pipeline writes the file after each campground so interruption loses nothing, skips any campground and stage already marked in `stages_done`, and on `Blocked` or `DailyCapReached` saves and returns `{"stopped": "blocked" | "daily_cap", ...}`. Details and chargers run only for campgrounds with `electric_sites > 0`. `month_start` is the first day of the month two months after `today`.

- [ ] **Step 1: Write failing tests** with a fake client: `test_full_run_writes_expected_record`, `test_rerun_makes_no_new_requests`, `test_blocked_midrun_saves_progress_and_stops`, `test_daily_cap_stops_and_resumes_next_run`, `test_chargers_only_for_electric_campgrounds`, `test_unknown_types_campground_kept_with_unknown`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_pipeline.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `run` and the CLI**; print a one-line progress message per campground.
- [ ] **Step 4: Run** `python3 -m pytest -v`. Expected: all tests pass.
- [ ] **Step 5: Commit** `git add plugcamper/pipeline.py tests/test_pipeline.py && git commit -m "Add resumable pipeline"`

### Task 9: Static page

**Files:** Create `site/index.html`, `site/app.js`, `site/style.css`, `tests/test_site.py`

**Interfaces:**
- Consumes: `data/campgrounds.json` shape from Task 8, loaded via `fetch("../data/campgrounds.json")`.
- Produces: a page with a list and map (Leaflet), filters (electric only; minimum amps 0, 30, 50), each row showing name, electric site count, amps with status label (known, inferred, unknown), inferred plug, nearest charger miles, and a link `https://www.recreation.gov/camping/campgrounds/{id}`. Footer credit lines per Global Constraints. Responsive for a phone width of 390px. Pure logic lives in `site/filter.js` exporting `applyFilters(campgrounds, {electricOnly, minAmps}) -> campgrounds[]` and `bestAmps(campground) -> number | null`.

- [ ] **Step 1: Write failing tests** in `tests/test_site.py` using Playwright against a fixture `tests/fixtures/campgrounds_small.json`: `test_lists_rows_with_recreation_links`, `test_min_amps_filter`, `test_unknown_amps_labelled_unknown`, `test_missing_coordinates_in_list_not_on_map`, `test_empty_filter_shows_message`, `test_credit_footer_present`, `test_no_horizontal_scroll_at_390px`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_site.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement the page**; map markers only for campgrounds with coordinates; empty-state text "No campgrounds match these filters."
- [ ] **Step 4: Run** the tests. Expected: 7 passed.
- [ ] **Step 5: Commit** `git add site tests && git commit -m "Add static browsing page"`

### Task 10: First real run and data quality report

**Files:** Create `docs/plan/02-data-quality.md`; commit `data/campgrounds.json`

- [ ] **Step 1: Run** `python3 -m plugcamper.pipeline --data data`. Budget: about 14 RIDB pages plus an estimated 250 index calls plus detail and charger calls exceeds 300 requests, so expect the run to stop at the daily cap and need 2 to 3 daily runs. Expected: exits with `daily_cap` until complete, with no repeated requests on re-run.
- [ ] **Step 2: Write the report**: number of campgrounds, how many have electric sites, how many `types: unknown`, and for electric campgrounds the share with amps known. Include the success test from the spec: if amps are known for only a small share, say so and stop for the owner's decision.
- [ ] **Step 3: Commit** `git add data/campgrounds.json docs/plan/02-data-quality.md && git commit -m "Add first dataset and quality report"`

## Self-Review

- **Spec coverage:** enumerate (4), index (5), details with sampling and amps normalising (3, 6), chargers via NLR (7), output file (8), static page with filters, links and credit (9), limits (1, 2), success test (10). Open Charge Map is out of this phase: NLR covers chargers and no OCM key has been added.
- **Types:** `site_ids_by_loop` is electric-only in Task 5 and consumed that way in Task 6; `Blocked` and `DailyCapReached` are handled in Task 8.
- **Proportion:** each task is signature, tests and one-line approach.
