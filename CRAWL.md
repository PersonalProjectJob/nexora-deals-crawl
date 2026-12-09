# Runbook — hourly Nexora US deals crawl (cloud)

You run with no prior context. Follow this file exactly. `SKILL.md` is the full rule set; this file is how to apply it in one run.

## 0. Setup
- `CRAWL_DATE` = today's UTC date (`date -u +%F`). `RUN_DIR` = `runs/$CRAWL_DATE`.
- `pip install -r requirements.txt` (openpyxl).
- Read `SKILL.md`, `WORKER-BRIEF.md`, `inputs/imported-deals-sample.csv`, `inputs/imported-deals-sample.json`, `inputs/industry-codes.txt` in full.
- If any file in `inputs/` changed since the previous commit that touched it (`git log -p -- inputs/`), apply the change (removed field, new required key, etc.) to this run and note it in the run report.

## 1. Crawl (one subagent per source, in parallel — one worker per domain, never two on the same domain)
**Due check first.** A source is *due* only if `$RUN_DIR/raw/<source_key>.json` does not exist, or its `crawled_at` is 4 hours old or more. Sources that are not due are left exactly as they are (no worker, no fetch). If no source is due, stop here: no build, no commit, report "nothing due".

Sources and keys — each due worker gets one source, target 20 kept rows, max 3 deals per brand, and `WORKER-BRIEF.md` with `{CRAWL_DATE}` replaced (its "Polite crawling" and "Blocked source" sections are mandatory):
| source_name | source_key | start URL | notes |
|---|---|---|---|
| DealNews | dealnews | https://www.dealnews.com/coupons/ | per-deal URLs exist, use them |
| TickedCodes | tickedcodes | https://tickedcodes.com/ (brand list on homepage; /coupons/ is 404) | no per-deal URL |
| Slickdeals | slickdeals | https://daily.slickdeals.net/stores/ | store subpages; no per-deal URL; keep only "verified/active as of" or running-expiry deals |
| Coupons.com | couponscom | https://www.coupons.com/coupon-codes/ | codes behind a click → blank code; voucher anchors need a live browser — if none is available, use the brand page URL with reason "no live browser in cloud run" |
| Groupon Coupons | groupon | https://www.groupon.com/coupons/ | returned HTTP 403 to fetch tools on 2026-12-09; if still 403, record the whole source as skipped. Never try to bypass bot protection |

Tier 1 brand pages = verification only. RetailMeNot/DontPayFull = never a code source. HotCoupon = never.

**Blocked source (403 / bot wall / 429 after retries).** The worker must NOT overwrite an existing `$RUN_DIR/raw/<source_key>.json` that has kept rows: the earlier verified rows of the same day stay (the build drops any that expired). Only when no file exists for today does it write `kept: []` with the whole source in `skipped`. Either way it appends one line `<UTC time> <source_key> <HTTP status> <url>` to `$RUN_DIR/blocked.log`. Rows are never carried over from an earlier day.

## 2. Build + audit
```
python -I build_deals.py "$RUN_DIR" inputs/imported-deals-industries.json "$CRAWL_DATE"
```
This writes `deals-$CRAWL_DATE.xlsx/.csv/.json` and `audit-$CRAWL_DATE.md` in `$RUN_DIR` and exits 1 if any check FAILs. On FAIL: fix the raw data (never edit the checks), rebuild, and report what you fixed.

## 3. Hand over
- Each run rebuilds today's `$RUN_DIR` from its `raw/` files (git history keeps every snapshot). Raw files of sources that were not due or were blocked are kept as they were.
- If `git status --short runs/$CRAWL_DATE/raw/` shows no change, do not commit (nothing new was crawled; the xlsx always differs byte-wise on rebuild, so do not judge by it). Restore the rebuilt files with `git checkout -- runs/$CRAWL_DATE/` and report "no new data".
- Commit only `runs/$CRAWL_DATE/` with message `data: deals $CRAWL_DATE <HH:MM>Z (<total> rows)`. Push to `main`; if pushing to `main` is refused, push to branch `claude/deals-$CRAWL_DATE`.
- Final message: the audit counts, rows per source, recheck list, blocked sources.

## Never
- Import into Nexora Admin, post anywhere, or call any Nexora API. Delivery is the data files only.
- Invent codes, links, expiry dates or addresses. Unverifiable → skip with reason.
- Touch `inputs/`, `SKILL.md`, `build_deals.py` or this file.
- Work around a block: no proxies or IP rotation, no spoofed or rotated User-Agent / browser fingerprint, no "session warming" to look human, no CAPTCHA solving, no retry storms. A blocked source stays blocked for this run.
