# nexora-deals-crawl

Hourly crawl of US deals/coupons into Nexora Admin import files (XLSX, CSV UTF-8 BOM, JSON).

- `CRAWL.md` — runbook the scheduled cloud agent follows each run.
- `SKILL.md` — full crawl rules.
- `WORKER-BRIEF.md` — per-source worker instructions (`{CRAWL_DATE}` placeholder).
- `build_deals.py` — builds the 22 sample columns + `logo_url`, exports 3 formats, audits them.
- `inputs/` — Admin industries list and import samples. Replace these files to change the schema; the next run picks them up.
- `runs/<date>/` — output of the latest run that day; git history keeps every hourly snapshot.

Files here are data for review. Nothing is imported into Admin automatically.
