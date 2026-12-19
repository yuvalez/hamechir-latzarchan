"""Publish the next two weeks of puzzles to public/puzzles/ with current shelf prices.

Today's puzzle and older ones are frozen once written, so a refresh never changes a game in progress.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from catalog import DATA, ROOT, load_chains, read, sane

OUT = ROOT / "public" / "puzzles"
PHOTOS = ROOT / "public" / "products"
AHEAD = 14


def swap(code: str, day: dict, chains: dict, products: dict, days: list[dict]) -> list[str]:
    """Other products of the same kind (fruit and vegetables for a fruit), those used furthest from this day first."""
    here = dt.date.fromisoformat(day["date"])
    near: dict[str, int] = {}
    for d in days:
        gap = abs((dt.date.fromisoformat(d["date"]) - here).days)
        for c in d["codes"]:
            near[c] = min(gap, near.get(c, gap))
    options = [p["code"] for p in products.values() if p.get("kind") == products[code]["kind"]
               and p["code"] not in day["codes"] and sane(p["code"], day["chain"], chains)]
    return sorted(options, key=lambda c: -near.get(c, 9999))


def fill(day: dict, chains: dict, products: dict, spares: list[str], days: list[dict] = (), photo=lambda p: p["img"]) -> list[str]:
    """The day's barcodes, with those out of stock or without a photo replaced.

    Fresh goods are replaced by their own kind, others by the closest-priced spare, in a category the day lacks if possible.
    """
    codes = []
    for code in day["codes"]:
        if code in products and sane(code, day["chain"], chains) and photo(products[code]):
            codes.append(code)
            continue
        others = [products[c] for c in codes + day["codes"] if c in products and c != code]
        options = []
        if code in products and products[code].get("kind"):
            options = [c for c in swap(code, day, chains, products, days) if c not in codes]
        target = products[code]["mid"] if code in products else 15.0
        taken = {p["family"] for p in others} | ({products[code]["family"]} if code in products else set())
        cats = {p["cat"] for p in others}
        options += sorted((s for s in spares if s in products and sane(s, day["chain"], chains) and products[s]["family"] not in taken),
                          key=lambda s: (products[s]["cat"] in cats, abs(products[s]["mid"] - target)))
        best = next((c for c in options if photo(products[c])), None)
        if best is None:
            raise RuntimeError(f"{day['date']}: no spare for {code}")
        if best in spares:
            spares.remove(best)
        codes.append(best)
        print(f"{day['date']}: {code} replaced by {best} {products[best]['name']}")
    return codes


def picture(blob: bytes) -> bool:
    """A whole JPEG of a usable size; the photo site sometimes serves a single pixel."""
    if blob[:3] != b"\xff\xd8\xff" or b"\xff\xd9" not in blob[-64:]:
        return False
    i = 2
    while i + 9 < len(blob) and blob[i] == 0xFF:
        if blob[i + 1] in (0xC0, 0xC1, 0xC2):  # frame header: height, then width
            return min(int.from_bytes(blob[i + 5:i + 7], "big"), int.from_bytes(blob[i + 7:i + 9], "big")) >= 50
        i += 2 + int.from_bytes(blob[i + 2:i + 4], "big")
    return False


def photo(product: dict) -> str | None:
    """The product's photo, downloaded once; None when there is no usable one. Raises OSError if the site is down."""
    url = product["img"]
    if not url:
        return None
    if not url.startswith("http"):  # our own file
        return url if (ROOT / "public" / url).exists() else None
    path = PHOTOS / f"{product['code']}.jpg"
    if not path.exists() or not picture(path.read_bytes()):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SupermarketPriceGame/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                blob = r.read(5_000_000)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            raise
        if not picture(blob):
            return None
        PHOTOS.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    return f"products/{product['code']}.jpg"


def main() -> int:
    today = dt.datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    meta = {c["id"]: c for c in json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8"))}
    plan = read("schedule.json", None)
    if not plan:
        sys.exit("run pipeline/schedule.py first")
    chains = load_chains()
    products = {p["code"]: p for p in read("catalog.json", [])}
    OUT.mkdir(parents=True, exist_ok=True)
    written = 0
    for number, day in enumerate(plan["days"], 1):
        date = dt.date.fromisoformat(day["date"])
        path = OUT / f"{day['date']}.json"
        if not today <= date < today + dt.timedelta(days=AHEAD) or (date == today and path.exists()):
            continue
        if day["chain"] not in chains:
            print(f"{day['date']}: no price file for {day['chain']}, day left unpublished", file=sys.stderr)
            continue
        try:
            day["codes"] = fill(day, chains, products, plan["spares"], plan["days"], photo)
        except OSError as e:  # try again tomorrow; an already published puzzle stays as it is
            print(f"{day['date']}: photos cannot be fetched ({e}), day not updated", file=sys.stderr)
            continue
        chain, stock = meta[day["chain"]], chains[day["chain"]]
        puzzle = {
            "number": number, "date": day["date"], "chain": chain["name"], "branch": chain["branch"],
            "pricesFrom": stock["date"],
            "items": [{"id": c, "name": products[c]["name"], "size": products[c]["size"], "cat": products[c]["cat"],
                       "img": photo(products[c]), "price": stock["items"][c]["price"]} for c in day["codes"]],
        }
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(puzzle, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
        written += 1
    body = ",\n".join(json.dumps(d) for d in plan["days"])
    (DATA / "schedule.json").write_text(
        f'{{"spares": {json.dumps(plan["spares"])},\n"days": [\n{body}\n]}}\n', encoding="utf-8")
    print(f"{written} puzzles written")
    return 0 if written else 1


if __name__ == "__main__":
    sys.exit(main())
