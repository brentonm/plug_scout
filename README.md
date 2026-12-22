# Plug Scout

Arrive charged. A field guide to California campgrounds with electric hookups, built from Recreation.gov (RIDB) and public EV charger data.

- Live page: https://apps.brentonm.com/plugscout/ (built from `site/` plus `data/campgrounds.json` by `scripts/build_bundle.py`; a cron job on the web host pulls `main` and redeploys, see `docs/DEPLOY.md`)
- Plans and data quality report: `docs/plan/`
- Rebuild the data: `python3 -m plugcamper.pipeline` (needs RIDB and NLR keys, resumable, rate limited)
- Tests: `python3 -m pytest` and `node --test tests/site.test.cjs`

Data source: ridb.recreation.gov. Not affiliated with Recreation.gov, Rivian, Tesla or the Boy Scouts of America.
