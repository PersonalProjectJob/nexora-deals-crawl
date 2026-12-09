# Worker brief — Nexora US deals crawl, crawl date = {CRAWL_DATE} (the run date, UTC)

You crawl ONE source and write raw rows. Another step builds the final files; you only collect verified facts.

## Hard rules
- Target: 20 kept rows. Max 3 deals per brand. Prefer brands that map well to the industry list (beauty, food, auto, pets, health, travel, retail, home services...).
- Keep a deal only if: serves the US market; active on {CRAWL_DATE} with a checked/verified/active-as-of date shown by the source (or a still-running expiry); the page states brand, discount and conditions.
- industry: exactly one code from `inputs/industry-codes.txt`. No good match -> skip the deal.
- code: copy ONLY when the page shows the full code in plain text, exactly as shown. If it is behind a "Get Code"/"Show Code" click or masked -> code = "" and put "Get code on source page." in description.
- No-code deals (sale, free shipping, BOGO) are kept: discount_type "text" + discount_label.
- discount_type: "percent" | "amount" | "text". discount_value only for percent/amount (number). discount_label only for text.
- ends_at (YYYY-MM-DD): only if the source states it, or a relative label ("ends in 3 days", "expires today") derives it from {CRAWL_DATE}. Otherwise "". Skip a deal whose expiry is before {CRAWL_DATE}.
- source_url: the deal's own detail link if the source exposes one; else the brand page URL and fill `no_detail_link_reason`.
- Never invent a link, code, date or address. Unverifiable -> skip, with reason.
- Do NOT use RetailMeNot/DontPayFull as code sources. Ignore HotCoupon entirely.

## Polite crawling (mandatory)
- One request at a time on your domain. Wait 3–6 seconds (random) between requests. Do it inside one script (Python `time.sleep`) — the harness blocks chained shell `sleep`.
- At most 25 page fetches per run. Pick the brand pages most likely to map to the industry list instead of fetching every link.
- Never fetch the same URL twice in a run: save each page under `/tmp/<source_key>/` and reread from there.
- Send a plain, honest User-Agent; do not imitate or rotate browsers.
- HTTP 429: honour `Retry-After` if present, else wait 60 s, then 120 s; at most 2 retries for the whole run, then treat the source as blocked. With curl you can use `curl --retry 2 --retry-delay 60 --retry-max-time 300`.
- HTTP 403, a Cloudflare/DataDome challenge page or a CAPTCHA: stop at once, no retry, treat the source as blocked.

## Blocked source
- Do NOT overwrite `runs/{CRAWL_DATE}/raw/<source_key>.json` if it already exists with kept rows — leave it untouched.
- If it does not exist, write it with `kept: []` and one `skipped` entry for the whole source (reason = status + URL).
- Append `<UTC time> <source_key> <HTTP status> <url>` to `runs/{CRAWL_DATE}/blocked.log`.
- Never work around the block (proxy, IP change, fake fingerprint, session warming, CAPTCHA solving).

## Brand facts (only if firmly known; else leave blank)
- brand_domain: the brand's official site domain (e.g. "ulta.com").
- business_street/city/state/zip: brand US headquarters. Fill city/state/zip only if street is not certain. Unknown -> all blank.

## Output
Write a JSON file to `runs/{CRAWL_DATE}/raw/<source_key>.json`:
```json
{
  "source_name": "DealNews",
  "source_key": "dealnews",
  "crawled_at": "<UTC ISO timestamp>",
  "kept": [
    {
      "brand": "Ulta Beauty", "brand_domain": "ulta.com",
      "business_street": "", "business_city": "Bolingbrook", "business_state": "IL", "business_zip": "60440",
      "title": "20% off any one item", "description": "conditions...", "availability": "Online",
      "discount_type": "percent", "discount_value": 20, "discount_label": "",
      "code": "", "industry": "cosmetic", "ends_at": "2026-12-14",
      "source_url": "https://...", "no_detail_link_reason": "",
      "source_checked_label": "Verified 12/09/2026"
    }
  ],
  "skipped": [ { "brand": "...", "title": "...", "url": "...", "reason": "..." } ]
}
```
Write UTF-8 JSON. Report back in 3-5 lines: kept count, skipped count, pages fetched, anything blocked (status, URL) and whether an existing file was kept.
