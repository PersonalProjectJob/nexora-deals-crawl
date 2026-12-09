# Nexora US Deals and Coupons Crawl

## Read the Admin documents before crawling

- Read every file the user sends for the run before crawling, especially the industries list and the sample import files in CSV and JSON form.

- Diff an updated sample or industries file against the previous version and apply every change in the same run, such as a removed field, a newly required business object or shifted sample dates.

- Ask the user only about a point the documents and verified system state leave open, and name the document and section you already checked.

- Treat the reference model as magiamgiashopee.chanhtuoi.com, a voucher aggregator that lists code, discount, maximum discount, minimum spend, expiry, conditions and verified status for each deal.

## Crawl from tiered sources

- Crawl in parallel with one worker per source, and give each worker one source, a fixed row target, a maximum of 3 deals per brand and the full output column list.

- Use Tier 1 brand official promotion pages, such as CVS Photo coupons, Walgreens offer details and Jiffy Lube coupon pages, as verification references rather than discovery sources, because they are fully reliable but narrow.

- Use Tier 2 editor verified aggregators as the Top 5 discovery sources, namely Coupons.com, DealNews, TickedCodes, Slickdeals store pages and Groupon Coupons.

- Use Tier 3 masked code sites, such as RetailMeNot and DontPayFull, only as Get Code redirect hubs, and never take a primary code from them.

- Drop low trust sources with unverified user submitted codes, such as HotCoupon, from the source list entirely.

## Filter every deal before keeping it

- Keep a deal only when it serves the US market, is active on the crawl date with a checked or active date shown by the source, and states the brand, the discount and the conditions.

- Map each deal to exactly one industry code from the Admin industries file, and drop a deal that maps to no valid code.

- Take an expiry date only when the source states it or a relative label on the crawl date derives it, and leave ends_at blank rather than guessing when the source states none.

- Copy a code only when the source page shows it in full, and record it exactly as shown.

- Leave the code blank and write Get code on source page in the description when a code sits behind a Get Code click or shows masked, because the Nexora Get Code button redirects to the source page itself under the user rule from 2026-12-08.

- Keep no-code deals, such as direct sales, free shipping and buy one get one offers, with discount_type text and a clear discount_label.

- Drop a deal whose source link is stale or unverifiable, and never substitute a guessed replacement link.

- Flag deals expiring within about 4 days as recheck before posting, and drop a deal once its expiry date has passed rather than reposting a dead code.

## Build each row to the Admin schema

- Emit exactly the 22 sample columns in order, namely deal_id, profile_id, business_name, business_street, business_city, business_state, business_zip, title, description, availability, discount_type, discount_value, discount_label, code, image_key, industry, starts_at, ends_at, source_url, source_name, external_id and fetched_at, plus logo_url appended as a final extra column.

- Leave deal_id blank so the system generates it on import.

- Set profile_id to NULL in sheet and CSV output and omit the profile_id key entirely in JSON output, and never use the zero UUID, under the user rule from 2026-12-09.

- Fill business_name on every row, and express it as a nested business object with name, street, city, state and zip keys in JSON output, omitting any address key that has no value.

- Fill the address with the brand headquarters address for nationwide online deals, fill city, state and zip alone when the street address is not firmly verified, and leave the address blank for a brand whose headquarters cannot be verified rather than inventing one.

- Set discount_type to percent, amount or text, set discount_value only for percent and amount rows, and set discount_label only for text rows.

- Set starts_at to the crawl date and fetched_at to the crawl timestamp in UTC, and give every row a unique external_id in the form sourcename-brand-nn because Admin uses it as the dedup key.

- Keep a duplicate deal that appears in several sources as separate rows with distinct external_id and source_name values, and let Admin decide the merge at import.

## Add the brand logo and the per-deal source link

- Build logo_url from the brand official domain with the Clearbit logo pattern https://logo.clearbit.com/<domain>, and leave logo_url blank when the brand domain is not firmly verified.

- Set source_url to the deal own detail link wherever the source exposes one, such as a DealNews deal page URL.

- Extract Coupons.com detail links by opening the brand page in a live browser through `browser.browse` and clicking each offer card, because each card carries an anchored URL in the form https://www.coupons.com/coupon-codes/<brand>#voucher-<uuid> and fetched page text never shows these anchors.

- Keep the brand page URL and record the reason when a source exposes no per-deal link, as with TickedCodes, Slickdeals store pages and Groupon brand pages, and when a Coupons.com offer exists only as FAQ text with no voucher card of its own.

- Switch the extraction to the cloud browser and continue the same task when an extension on the user device interferes with the device browser, and report only the outcome to the user.

## Export, audit and hand over

- Export the same rows to XLSX, CSV with UTF-8 BOM and JSON, and name the files with the crawl date under ~/workspace/nexora-deals/.

- Audit the finished files before delivery and report the counts for total rows, rows per source, rows with a full code, rows without a code, logo_url coverage and detail link coverage.

- Check in the audit that profile_id is empty on every row, external_id values are unique, business_name is present on every row, discount_label appears only on text rows, no ends_at falls before the crawl date and the three formats hold identical rows.

- Report skipped deals with their reasons in a separate sheet or list, and keep unverifiable deals out of the import file.

- Stop at delivery and wait for the user decision before importing into Admin or posting anywhere, and run posting tests only on staging.

- Remember that the production and staging deal forms accept only the Page own services with no code or external link field, and that staging coupons are created only through POS promotions, so present external brand deals as data files or staging feed post samples and never claim they can be created through the deal form.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [Coupons.com](https://www.coupons.com/coupon-codes/) for editor tested codes with a 14 day verified window and daily updates across more than 1500 stores. Codes sit behind a click, so plan on blank codes with Get Code redirects and on live browser extraction for voucher anchors.

- [DealNews](https://www.dealnews.com/) for editor curated deals whose pages show code, expiry and conditions in plain text and already use per-deal URLs.

- [TickedCodes](https://tickedcodes.com/coupons/) for clean per-brand tables with full code, expiry, exclusions and a checked date, the easiest aggregator pages to crawl.

- [Slickdeals](https://daily.slickdeals.net/stores/) for the freshest store promo code pages with active-as-of dates, where codes live on store subpages rather than the frontpage.

- [Groupon Coupons](https://www.groupon.com/coupons/) for first party coupons with ending labels, strongest for entertainment, spa and local services, with codes behind a click.

## Alternatives for better results

- Verify a high value or near expiry deal against the brand official page before including it, because aggregator expiry labels drift.

- Recheck the flagged recheck group on the morning of import instead of at crawl time, because flash sales change daily.

- Ask the user for the Admin profile list when deals must link to real Nexora business profiles, and map profile_id per brand from that list instead of leaving it null.
