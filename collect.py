"""Record free car spaces near Big City (Hsinchu) into data/YYYY-MM-DD.csv (Taiwan time)."""
import csv, html, pathlib, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://www.opendata.vip/tdx/parking/Hsinchu/020"
MAIN = "020"
# Known totals: a number is only accepted when it comes with the right total.
TOTALS = {"020": 1715, "122": 941, "105": 133, "077": 191, "106": 140,
          "004": 287, "078": 131, "081": 94, "089": 62}
TW = timezone(timedelta(hours=8))


def text(fragment):
    fragment = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", fragment)))


def find(fragment, total):
    m = re.search(rf"(?<![\d.])(\d+)\s*/\s*{total}(?!\d)", text(fragment).replace(",", ""))
    return int(m[1]) if m and int(m[1]) <= total else None


def parse(page, now):
    m = re.search(r"(\d{2})-(\d{2})\s+(\d{2}):(\d{2})", text(page))
    if not m:
        raise ValueError("update time not found")
    mo, d, h, mi = map(int, m.groups())
    # The page gives no year: take the one that puts the time closest to now.
    when = min((datetime(y, mo, d, h, mi, tzinfo=TW) for y in (now.year - 1, now.year, now.year + 1)
                if not (mo == 2 and d == 29 and y % 4)), key=lambda t: abs(t - now))
    free = {MAIN: find(page, TOTALS[MAIN])}
    links = list(re.finditer(r'href="[^"]*/tdx/parking/Hsinchu/(\d{3})"', page))
    for i, a in enumerate(links):
        lot = a[1]
        if lot not in TOTALS or free.get(lot) is not None:
            continue
        end = links[i + 1].start() if i + 1 < len(links) else a.end() + 3000
        free[lot] = find("<a " + page[a.start():end], TOTALS[lot])
    return when, {k: v for k, v in free.items() if v is not None}


def main():
    now = datetime.now(TW)
    req = urllib.request.Request(URL, headers={"User-Agent": "parking-tracker/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        page = r.read().decode("utf-8")
        print("cache:", {k: v for k, v in r.headers.items() if k.lower() in
                         ("age", "cache-control", "cf-cache-status", "x-vercel-cache", "x-nextjs-cache", "x-cache", "last-modified", "date")})
    when, free = parse(page, now)
    print(when.isoformat(), free, "missing:", sorted(set(TOTALS) - set(free)))
    if not free:
        sys.exit("no lots found; the page layout may have changed")
    if abs(now - when) > timedelta(minutes=90):
        sys.exit("source has not updated for over 90 minutes")
    path = pathlib.Path("data") / f"{when:%Y-%m-%d}.csv"
    path.parent.mkdir(exist_ok=True)
    seen = set()
    if path.exists():
        with path.open() as f:
            seen = {row["time"] for row in csv.DictReader(f)}
    if f"{when:%H%M}" in seen:
        return print("already recorded")
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["time", *TOTALS])
        w.writerow([f"{when:%H%M}", *(free.get(k, "") for k in TOTALS)])


if __name__ == "__main__":
    main()
