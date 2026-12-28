"""Publish the next two weeks of puzzles to public/puzzles/ with current shelf prices.

Today's puzzle and older ones are frozen once written, so a refresh never changes a game in progress.
Each day also gets five extra products for the basket game (סל ב־100), never ones the main game is about to ask.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import random
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from catalog import AHEAD, DATA, ROOT, SPOILER_GAP, STALE, branch_for, config, load_branch, load_chains, read, sane

OUT = ROOT / "public" / "puzzles"
PHOTOS = ROOT / "public" / "products"
EXTRAS, EXTRA_MAX_PRICE, EXTRA_REST = 5, 40, 60  # products added for the basket game, and days before one like it returns there
BASKET = (9500, 10000)  # a winning basket, in agorot; the same numbers are in src/game.ts
MIN_WINS, MIN_PICKS = 40, 4  # how many different winning baskets of at least this many products a day must offer


def between(days: list[dict], date: str, start: int, end: int) -> list[dict]:
    """The planned days from `start` to `end` days after this date, both included."""
    if not days:
        return []
    here = dt.date.fromisoformat(date)
    first, last = str(here + dt.timedelta(days=start)), str(here + dt.timedelta(days=end))
    return [d for d in days if first <= d["date"] <= last]


def families(days: list[dict], key: str, products: dict) -> set:
    return {products[c]["family"] for d in days for c in d.get(key, ()) if c in products}


def wins(prices: list[float]) -> int:
    """How many different choices of these products make a winning basket."""
    sums = [(0, 0)]
    for p in prices:
        sums += [(total + round(p * 100), n + 1) for total, n in sums]
    return sum(BASKET[0] <= total <= BASKET[1] and n >= MIN_PICKS for total, n in sums)


def pick_extras(day: dict, days: list[dict], chains: dict, products: dict, spares: list[str], photo=lambda p: p["img"]) -> list[str]:
    """Five more products of the day's chain for the basket game, or none when no set works.

    Left out: anything the main game asks in the next months, or may as a spare, with everything similar; the basket
    game shows prices. Run it only when the codes of all upcoming days are final. Extras chosen before are kept if they still fit.
    """
    stock = chains[day["chain"]]["items"]
    barred = (families(between(days, day["date"], 0, SPOILER_GAP), "codes", products)
              | families(between(days, day["date"], -EXTRA_REST, -1), "extras", products)
              | {products[s]["family"] for s in spares if s in products})
    pool = sorted(c for c, p in products.items() if not p.get("kind") and p["img"] and p["family"] not in barred
                  and sane(c, day["chain"], chains) and stock[c]["price"] <= EXTRA_MAX_PRICE)
    base = [stock[c]["price"] for c in day["codes"]]
    rng = random.Random(f"basket-{day['date']}")
    old = day.get("extras", [])
    tries = [old] if len(old) == EXTRAS and set(old) <= set(pool) else []
    for n in range(600):
        if tries:
            picks = tries.pop()
        else:  # all of different categories; two of one only when that cannot work, as on a small chain's shelf
            per_cat, mixed = collections.Counter(), []
            for c in rng.sample(pool, len(pool)):
                if per_cat[products[c]["cat"]] < (1 if n < 300 else 2) and products[c]["family"] not in {products[m]["family"] for m in mixed}:
                    per_cat[products[c]["cat"]] += 1
                    mixed.append(c)
            if len(mixed) < EXTRAS:
                continue
            picks = rng.sample(mixed, EXTRAS)
        if wins(base + [stock[c]["price"] for c in picks]) < MIN_WINS:
            continue
        blind = {c for c in picks if not photo(products[c])}
        if not blind:
            return picks
        pool = [c for c in pool if c not in blind]
    return []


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
    Never by something like what the basket game showed lately.
    """
    codes = []
    shown = families(between(days, day["date"], -SPOILER_GAP, 0), "extras", products)
    for code in day["codes"]:
        if code in products and sane(code, day["chain"], chains) and photo(products[code]):
            codes.append(code)
            continue
        others = [products[c] for c in codes + day["codes"] if c in products and c != code]
        options = []
        if code in products and products[code].get("kind"):
            options = [c for c in swap(code, day, chains, products, days) if c not in codes]
        target = products[code]["mid"] if code in products else 15.0
        taken = {p["family"] for p in others} | ({products[code]["family"]} if code in products else set()) | shown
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


def prices_for(chain: dict, branch: dict, chains: dict) -> tuple[dict, dict | None]:
    """(branch, its prices); the chain's first branch when this one has no recent price file."""
    first = chains.get(chain["id"])
    if branch == chain["branches"][0]:
        return branch, first
    own = load_branch(chain, branch)
    if own and first and dt.date.fromisoformat(own["date"]) < dt.date.fromisoformat(first["date"]) - dt.timedelta(days=STALE):
        own = None
    return (branch, own) if own else (chain["branches"][0], first)


def main() -> int:
    today = dt.datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    meta = {c["id"]: c for c in config()}
    plan = read("schedule.json", None)
    if not plan:
        sys.exit("run pipeline/schedule.py first")
    chains = load_chains()
    products = {p["code"]: p for p in read("catalog.json", [])}
    OUT.mkdir(parents=True, exist_ok=True)
    ready = []
    for number, day in enumerate(plan["days"], 1):
        date = dt.date.fromisoformat(day["date"])
        path = OUT / f"{day['date']}.json"
        if not today <= date < today + dt.timedelta(days=AHEAD) or (date == today and path.exists()):
            continue
        planned = branch_for(plan["days"], number - 1, meta[day["chain"]])
        branch, stock = prices_for(meta[day["chain"]], planned, chains)
        if not stock:
            print(f"{day['date']}: no price file for {day['chain']}, day left unpublished", file=sys.stderr)
            continue
        if branch != planned:
            print(f"::warning::{day['date']}: no recent prices for {day['chain']} {planned['store']}")
            if path.exists() and json.loads(path.read_text(encoding="utf-8"))["branch"] != branch["name"]:
                continue  # keep what is published rather than move it to another branch
        shelf = {**chains, day["chain"]: stock}  # this branch stands for the chain today
        try:
            day["codes"] = fill(day, shelf, products, plan["spares"], plan["days"], photo)
        except OSError as e:  # try again tomorrow; an already published puzzle stays as it is
            print(f"{day['date']}: photos cannot be fetched ({e}), day not updated", file=sys.stderr)
            continue
        ready.append((number, day, path, branch, shelf))
    written = 0
    for number, day, path, branch, shelf in ready:  # only now are the products of all upcoming days known
        chain, stock = meta[day["chain"]], shelf[day["chain"]]
        try:
            extras = pick_extras(day, plan["days"], shelf, products, plan["spares"], photo)
        except OSError as e:
            print(f"{day['date']}: photos cannot be fetched ({e}), no basket game", file=sys.stderr)
            extras = []
        if extras:
            day["extras"] = extras
        else:
            day.pop("extras", None)
            print(f"::warning::{day['date']}: no basket game")
        item = lambda c: {"id": c, "name": products[c]["name"], "size": products[c]["size"], "cat": products[c]["cat"],
                          "img": photo(products[c]), "price": stock["items"][c]["price"]}
        puzzle = {
            "number": number, "date": day["date"], "chain": chain["name"], "branch": branch["name"],
            "pricesFrom": stock["date"],
            "items": [item(c) for c in day["codes"]],
        }
        if extras:
            puzzle["extras"] = [item(c) for c in extras]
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
