# Runbook — hourly Nexora US deals crawl (cloud)

You run with no prior context. Follow this file exactly. `SKILL.md` is the full rule set; this file is how to apply it in one run.

## 0. Setup
- `CRAWL_DATE` = today's UTC date (`date -u +%F`). `RUN_DIR` = `runs/$CRAWL_DATE`.
- `pip install -r requirements.txt` (openpyxl).
- Read `SKILL.md`, `WORKER-BRIEF.md`, `inputs/imported-deals-sample.csv`, `inputs/imported-deals-sample.json`, `inputs/industry-codes.txt` in full.
- If any file in `inputs/` changed since the previous commit that touched it (`git log -p -- inputs/`), apply the change (removed field, new required key, etc.) to this run and note it in the run report.

## 1. Crawl (one subagent per source, in parallel)
Sources and keys — each worker gets one source, target 20 kept rows, max 3 deals per brand, and `WORKER-BRIEF.md` with `{CRAWL_DATE}` replaced:
| source_name | source_key | start URL | notes |
|---|---|---|---|
| DealNews | dealnews | https://www.dealnews.com/coupons/ | per-deal URLs exist, use them |
| TickedCodes | tickedcodes | https://tickedcodes.com/ (brand list on homepage; /coupons/ is 404) | no per-deal URL |
| Slickdeals | slickdeals | https://daily.slickdeals.net/stores/ | store subpages; no per-deal URL; keep only "verified/active as of" or running-expiry deals |
| Coupons.com | couponscom | https://www.coupons.com/coupon-codes/ | codes behind a click → blank code; voucher anchors need a live browser — if none is available, use the brand page URL with reason "no live browser in cloud run" |
| Groupon Coupons | groupon | https://www.groupon.com/coupons/ | returned HTTP 403 to fetch tools on 2026-12-09; if still 403, record the whole source as skipped. Never try to bypass bot protection |

Tier 1 brand pages = verification only. RetailMeNot/DontPayFull = never a code source. HotCoupon = never.

## 2. Build + audit
```
python -I build_deals.py "$RUN_DIR" inputs/imported-deals-industries.json "$CRAWL_DATE"
```
This writes `deals-$CRAWL_DATE.xlsx/.csv/.json` and `audit-$CRAWL_DATE.md` in `$RUN_DIR` and exits 1 if any check FAILs. On FAIL: fix the raw data (never edit the checks), rebuild, and report what you fixed.

## 3. Hand over
- Each hourly run overwrites today's `$RUN_DIR` (git history keeps every hourly snapshot).
- Commit only `runs/$CRAWL_DATE/` with message `data: deals $CRAWL_DATE <HH:MM>Z (<total> rows)`. Push to `main`; if pushing to `main` is refused, push to branch `claude/deals-$CRAWL_DATE`.
- Final message: the audit counts, rows per source, recheck list, blocked sources.

## Never
- Import into Nexora Admin, post anywhere, or call any Nexora API. Delivery is the data files only.
- Invent codes, links, expiry dates or addresses. Unverifiable → skip with reason.
- Touch `inputs/`, `SKILL.md`, `build_deals.py` or this file.
