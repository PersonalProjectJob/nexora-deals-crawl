"""Build Nexora import files from raw worker output.

Usage: python -I build_deals.py <run_dir> <industries.json> <crawl_date YYYY-MM-DD>
Reads <run_dir>/raw/*.json, writes deals-<date>.xlsx/.csv/.json + audit-<date>.md in <run_dir>.
"""
import csv, json, re, sys, unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from openpyxl import Workbook, load_workbook

COLUMNS = [
    "deal_id", "profile_id", "business_name", "business_street", "business_city",
    "business_state", "business_zip", "title", "description", "availability",
    "discount_type", "discount_value", "discount_label", "code", "image_key",
    "industry", "starts_at", "ends_at", "source_url", "source_name", "external_id",
    "fetched_at", "logo_url",
]
GET_CODE_NOTE = "Get code on source page."
RECHECK_DAYS = 4
DOMAIN_RE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t) or "brand"


def s(v):
    return "" if v is None else str(v).strip()


def num(v):
    if v in (None, ""):
        return ""
    f = float(str(v).replace("$", "").replace("%", "").replace(",", ""))
    return int(f) if f.is_integer() else f


def build(run_dir, industries_path, crawl_date):
    run_dir = Path(run_dir)
    crawl_d = date.fromisoformat(crawl_date)
    valid_ind = {x["code"] for x in json.loads(Path(industries_path).read_text(encoding="utf-8"))}

    rows, skipped, recheck = [], [], []
    per_brand = {}
    for raw_file in sorted((run_dir / "raw").glob("*.json")):
        data = json.loads(raw_file.read_text(encoding="utf-8-sig"))
        src_name = s(data.get("source_name")) or raw_file.stem
        src_key = slug(s(data.get("source_key")) or raw_file.stem)
        fetched = s(data.get("crawled_at")) or datetime.now(timezone.utc).isoformat()
        for sk in data.get("skipped", []):
            skipped.append({"source": src_name, "brand": s(sk.get("brand")), "title": s(sk.get("title")),
                            "url": s(sk.get("url")), "reason": s(sk.get("reason"))})
        for d in data.get("kept", []):
            brand = s(d.get("brand"))
            title = s(d.get("title"))

            def skip(reason):
                skipped.append({"source": src_name, "brand": brand, "title": title,
                                "url": s(d.get("source_url")), "reason": reason})

            if not brand or not title:
                skip("missing brand or title"); continue
            ind = s(d.get("industry"))
            if ind not in valid_ind:
                skip(f"industry '{ind}' not in Admin list"); continue
            url = s(d.get("source_url"))
            if not url.startswith("http"):
                skip("no verifiable source_url"); continue
            ends = s(d.get("ends_at"))
            if ends:
                try:
                    ends_d = date.fromisoformat(ends[:10])
                except ValueError:
                    skip(f"unparseable ends_at '{ends}'"); continue
                if ends_d < crawl_d:
                    skip(f"expired {ends}"); continue
                ends = ends_d.isoformat()
            dtype = s(d.get("discount_type")).lower()
            if dtype not in ("percent", "amount", "text"):
                skip(f"bad discount_type '{dtype}'"); continue
            value, label = "", ""
            if dtype == "text":
                label = s(d.get("discount_label"))
                if not label:
                    skip("text deal without discount_label"); continue
            else:
                try:
                    value = num(d.get("discount_value"))
                except ValueError:
                    value = ""
                if value == "":
                    skip("percent/amount deal without discount_value"); continue

            key = (src_key, slug(brand))
            per_brand[key] = per_brand.get(key, 0) + 1
            if per_brand[key] > 3:
                skip("more than 3 deals for brand in this source"); continue

            code = s(d.get("code"))
            desc = s(d.get("description"))
            if not code and GET_CODE_NOTE.lower() not in desc.lower() and dtype != "text":
                desc = (desc + " " + GET_CODE_NOTE).strip()
            domain = s(d.get("brand_domain")).lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").strip("/")
            row = {
                "deal_id": "", "profile_id": "NULL", "business_name": brand,
                "business_street": s(d.get("business_street")), "business_city": s(d.get("business_city")),
                "business_state": s(d.get("business_state")), "business_zip": s(d.get("business_zip")),
                "title": title, "description": desc, "availability": s(d.get("availability")),
                "discount_type": dtype, "discount_value": value, "discount_label": label,
                "code": code, "image_key": "", "industry": ind, "starts_at": crawl_date,
                "ends_at": ends, "source_url": url, "source_name": src_name,
                "external_id": f"{src_key}-{slug(brand)}-{per_brand[key]:02d}",
                "fetched_at": fetched,
                "logo_url": f"https://logo.clearbit.com/{domain}" if DOMAIN_RE.match(domain) else "",
            }
            rows.append(row)
            if ends and (date.fromisoformat(ends) - crawl_d).days <= RECHECK_DAYS:
                recheck.append({"external_id": row["external_id"], "brand": brand, "title": title,
                                "ends_at": ends, "source_url": url})
            if s(d.get("no_detail_link_reason")):
                row["_no_detail_reason"] = s(d.get("no_detail_link_reason"))

    stem = f"deals-{crawl_date}"
    csv_p, json_p, xlsx_p = (run_dir / f"{stem}.{e}" for e in ("csv", "json", "xlsx"))

    with csv_p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for r in rows:
            w.writerow([r[c] for c in COLUMNS])

    out = []
    for r in rows:
        biz = {"name": r["business_name"]}
        for k in ("street", "city", "state", "zip"):
            if r[f"business_{k}"]:
                biz[k] = r[f"business_{k}"]
        o = {"business": biz}
        for c in COLUMNS:
            if c in ("deal_id", "profile_id") or c.startswith("business_"):
                continue
            if r[c] != "":
                o[c] = r[c]
        out.append(o)
    json_p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    wb = Workbook()
    ws = wb.active; ws.title = "Deals"; ws.append(COLUMNS)
    for r in rows:
        ws.append([r[c] for c in COLUMNS])
    ws2 = wb.create_sheet("Skipped"); ws2.append(["source", "brand", "title", "url", "reason"])
    for k in skipped:
        ws2.append([k[c] for c in ("source", "brand", "title", "url", "reason")])
    ws3 = wb.create_sheet("Recheck"); ws3.append(["external_id", "brand", "title", "ends_at", "source_url"])
    for k in recheck:
        ws3.append([k[c] for c in ("external_id", "brand", "title", "ends_at", "source_url")])
    ws4 = wb.create_sheet("NoDetailLink"); ws4.append(["external_id", "source_url", "reason"])
    for r in rows:
        if r.get("_no_detail_reason"):
            ws4.append([r["external_id"], r["source_url"], r["_no_detail_reason"]])
    wb.save(xlsx_p)

    audit(run_dir, crawl_date, csv_p, json_p, xlsx_p, rows, skipped, recheck)


def audit(run_dir, crawl_date, csv_p, json_p, xlsx_p, rows, skipped, recheck):
    with csv_p.open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    js = json.loads(json_p.read_text(encoding="utf-8"))
    ws = load_workbook(xlsx_p)["Deals"]
    vals = list(ws.iter_rows(values_only=True))
    hdr = list(vals[0])
    x_rows = [{h: ("" if v is None else str(v)) for h, v in zip(hdr, r)} for r in vals[1:]]

    def json_to_flat(o):
        b = o.get("business", {})
        flat = {c: "" for c in COLUMNS}
        flat["profile_id"] = "NULL"
        flat.update({"business_name": b.get("name", ""), "business_street": b.get("street", ""),
                     "business_city": b.get("city", ""), "business_state": b.get("state", ""),
                     "business_zip": b.get("zip", "")})
        for k, v in o.items():
            if k != "business":
                flat[k] = str(v)
        return flat

    norm = lambda rs: [tuple(str(r.get(c, "")) for c in COLUMNS) for r in rs]
    j_flat = [json_to_flat(o) for o in js]
    n = len(csv_rows)
    by_src = {}
    for r in csv_rows:
        by_src[r["source_name"]] = by_src.get(r["source_name"], 0) + 1
    ids = [r["external_id"] for r in csv_rows]
    detail = sum(1 for r in rows if not r.get("_no_detail_reason"))
    checks = {
        "header is the 22 sample columns + logo_url": list(csv_rows[0].keys()) == COLUMNS if csv_rows else True,
        "profile_id empty (NULL / absent in JSON) on every row": all(r["profile_id"] == "NULL" for r in csv_rows) and all("profile_id" not in o for o in js),
        "deal_id blank on every row": all(r["deal_id"] == "" for r in csv_rows),
        "external_id unique": len(ids) == len(set(ids)),
        "business_name on every row": all(r["business_name"] for r in csv_rows),
        "discount_label only on text rows": all((r["discount_label"] != "") == (r["discount_type"] == "text") for r in csv_rows),
        "discount_value only on percent/amount rows": all((r["discount_value"] != "") == (r["discount_type"] != "text") for r in csv_rows),
        "no ends_at before crawl date": all(not r["ends_at"] or r["ends_at"] >= crawl_date for r in csv_rows),
        "CSV == XLSX rows": norm(csv_rows) == norm(x_rows),
        "CSV == JSON rows": norm(csv_rows) == norm(j_flat),
    }
    pct = lambda k: f"{k}/{n} ({(100 * k / n if n else 0):.0f}%)"
    lines = [f"# Audit {crawl_date}", "", f"- Total rows: {n}"]
    lines += [f"- {k}: {v}" for k, v in sorted(by_src.items())]
    lines += [
        f"- With full code: {sum(1 for r in csv_rows if r['code'])}",
        f"- Without code: {sum(1 for r in csv_rows if not r['code'])}",
        f"- logo_url coverage: {pct(sum(1 for r in csv_rows if r['logo_url']))}",
        f"- Per-deal detail link coverage: {pct(detail)}",
        f"- Recheck (ends within {RECHECK_DAYS} days): {len(recheck)}",
        f"- Skipped: {len(skipped)}", "", "## Checks",
    ]
    lines += [f"- [{'PASS' if ok else 'FAIL'}] {k}" for k, ok in checks.items()]
    text = "\n".join(lines) + "\n"
    (run_dir / f"audit-{crawl_date}.md").write_text(text, encoding="utf-8")
    print(text)
    if not all(checks.values()):
        sys.exit(1)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])
