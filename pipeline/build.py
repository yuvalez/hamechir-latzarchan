"""Publish the next two weeks of puzzles to public/puzzles/ with current shelf prices.

Today's puzzle and older ones are frozen once written, so a refresh never changes a game in progress.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import statistics
import sys
import urllib.request
from zoneinfo import ZoneInfo

from catalog import DATA, MAX_SPREAD, ROOT, load_chains, read

OUT = ROOT / "public" / "puzzles"
PHOTOS = ROOT / "public" / "products"
AHEAD = 14


def sane(code: str, chain: str, chains: dict) -> bool:
    """Stocked by the chain, at a price in line with the other chains."""
    if code not in chains[chain]["items"]:
        return False
    prices = [x["items"][code]["price"] for x in chains.values() if code in x["items"]]
    mid, here = statistics.median(prices), chains[chain]["items"][code]["price"]
    return max(here / mid, mid / here) <= MAX_SPREAD


def fill(day: dict, chains: dict, products: dict, spares: list[str]) -> list[str]:
    """The day's barcodes, with unavailable ones replaced by the closest-priced spare."""
    codes = []
    for code in day["codes"]:
        if code in products and sane(code, day["chain"], chains):
            codes.append(code)
            continue
        target = products[code]["mid"] if code in products else 15.0
        taken = {products[c]["family"] for c in codes + day["codes"] if c in products}
        options = [s for s in spares if s in products and sane(s, day["chain"], chains)
                   and products[s]["family"] not in taken]
        if not options:
            raise RuntimeError(f"{day['date']}: no spare for {code}")
        best = min(options, key=lambda s: abs(products[s]["mid"] - target))
        spares.remove(best)
        codes.append(best)
        print(f"{day['date']}: {code} replaced by {best} {products[best]['name']}")
    return codes


def photo(code: str, url: str | None) -> str | None:
    """Download the photo once; None when there is none or it cannot be fetched."""
    if not url:
        return None
    path = PHOTOS / f"{code}.jpg"
    if not path.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SupermarketPriceGame/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                blob = r.read(5_000_000)
        except OSError as e:
            print(f"photo {code}: {e}", file=sys.stderr)
            return None
        if blob[:3] != b"\xff\xd8\xff":
            return None
        PHOTOS.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    return f"products/{code}.jpg"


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
        day["codes"] = fill(day, chains, products, plan["spares"])
        chain, stock = meta[day["chain"]], chains[day["chain"]]
        puzzle = {
            "number": number, "date": day["date"], "chain": chain["name"], "branch": chain["branch"],
            "pricesFrom": stock["date"],
            "items": [{"id": c, "name": products[c]["name"], "size": products[c]["size"], "cat": products[c]["cat"],
                       "img": photo(c, products[c]["img"]), "price": stock["items"][c]["price"]} for c in day["codes"]],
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
