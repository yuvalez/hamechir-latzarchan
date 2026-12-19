"""Plan a year of puzzles in data/schedule.json: 365 days, 7 products each.

Every day has one fruit or vegetable, and most days one item from the butcher, the fish counter or the electrical shelf.
Those come back after a while; a packaged product rests at least five months. Only products with a photo are planned.

    schedule.py [DAYS] [--from YYYY-MM-DD]

Re-running never changes days that are already planned; it only adds days at the end. With --from, that day and
all later ones are planned again.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import random
import sys

from catalog import DATA, ROOT, SPOILER_GAP, read

START = dt.date(2026, 12, 18)
DAYS, PER_DAY, SPARES, FAMILY_GAP = 365, 7, 150, 90
PACKAGED_GAP = 150  # there are not enough photographed products for a whole year without any return
PER_CATEGORY = 1
REST = 4  # how much less likely a category is the day after it appeared
PRODUCE = "produce"
EXTRAS = {"butcher": 30, "fish": 25, "electric": 25, None: 20}  # how often each joins the day, in percent
GAPS = {PRODUCE: 30, "butcher": 30, "fish": 30, "electric": 90}  # days before the same one may return
SEED = 613
KNOWN = 700  # size of the best-known group; three of each day's seven come from it while it lasts


def unique(products: list[dict]) -> list[dict]:
    """Drop products a player could not tell apart: same name and size."""
    seen, out = set(), []
    for p in products:
        key = (" ".join(sorted(p["name"].split())), p["size"])
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def pick_pool(products: list[dict], need: int) -> list[dict]:
    """Best-ranked products, one per family first, then a second of a family, and so on."""
    nth: collections.Counter = collections.Counter()
    ranked = []
    for i, p in enumerate(unique(products)):
        ranked.append((nth[p["family"]], i, p))
        nth[p["family"]] += 1
    ranked.sort(key=lambda r: r[:2])
    return [p for _, _, p in ranked[:need]]


def pick_fresh(day: int, kind: str, fresh: list[dict], chain: str, last: dict, rng: random.Random) -> dict | None:
    """One product of this kind, from the half of the chain's range that has rested longest."""
    rested = [p for p in fresh if p["kind"] == kind and chain in p["chains"]
              and day - last.get(p["family"], -999) >= GAPS[kind]]
    rng.shuffle(rested)
    rested.sort(key=lambda p: last.get(p["family"], -999))
    return rng.choice(rested[:math.ceil(len(rested) / 2)]) if rested else None


def plan_fresh(day: int, fresh: list[dict], chain: str, last: dict, before: set, rng: random.Random) -> list[dict]:
    """A fruit or vegetable, and usually one extra of a different kind than the day before."""
    picks = [pick_fresh(day, PRODUCE, fresh, chain, last, rng)]
    kinds = [k for k in EXTRAS if k is None or k not in before]
    kind = rng.choices(kinds, [EXTRAS[k] for k in kinds])[0]
    if kind:
        picks.append(pick_fresh(day, kind, fresh, chain, last, rng))
    return [p for p in picks if p]


def plan_day(day: int, pool: list[dict], chain: str, last: dict, rng: random.Random,
             fixed: list[dict] = (), before: set = frozenset()) -> list[dict]:
    """Seven products of one chain: the fixed ones, and one from each price band, all of different categories.

    `before` holds the categories of the previous day, which are picked less often.
    """
    here = [p for p in pool if chain in p["chains"] and day - last.get(p["family"], -999) >= FAMILY_GAP]
    if len(here) < PER_DAY:
        raise RuntimeError(f"day {day}: only {len(here)} products left for {chain}")
    left = collections.Counter(p["cat"] for p in pool)
    here_of = collections.Counter(p["cat"] for p in here)
    here.sort(key=lambda p: p["mid"])
    chosen = list(fixed)
    bands = PER_DAY - len(chosen)
    for band in range(bands):
        part = here[band * len(here) // bands:(band + 1) * len(here) // bands]
        used = collections.Counter(p["cat"] for p in chosen)
        fams = {p["family"] for p in chosen}
        ok = [p for p in part if used[p["cat"]] < PER_CATEGORY and p["family"] not in fams]
        if not ok:
            ok = [p for p in here if used[p["cat"]] < PER_CATEGORY and p["family"] not in fams]
        if not ok:
            raise RuntimeError(f"day {day}: cannot mix categories for {chain}")
        if (band - day) % bands in (0, 2, 4):  # rotate, so "familiar" never hints at the price
            ok = [p for p in ok if p.get("known")] or ok
        else:
            ok = [p for p in ok if not p.get("known")] or ok
        # Favour well-supplied categories (gently, or dairy would come every day) and products few other chains could use.
        weight = [left[p["cat"]] ** 0.5 / (REST if p["cat"] in before else 1) / here_of[p["cat"]] * (1 + (p.get("again") or 0)) / len(p["chains"]) ** 1.5 / (4 if p.get("seen") else 1) for p in ok]
        chosen.append(rng.choices(ok, weight)[0])
    rng.shuffle(chosen)
    return chosen


def extend(days: list[dict], products: list[dict], chains: list[str], total: int, seed: int = SEED) -> tuple[list[dict], list[str]]:
    """(all days up to `total`, spare barcodes)."""
    fresh = [p for p in products if p.get("kind")]
    kinds = {p["code"]: p["kind"] for p in fresh}
    cats = {p["code"]: p["cat"] for p in products}
    used = {c for d in days for c in d["codes"]}
    family = {p["code"]: p["family"] for p in products}
    last = {family[c]: i for i, d in enumerate(days) for c in d["codes"] if c in family}
    for i, d in enumerate(days):  # the basket game has shown the prices of these, so they wait longer
        for c in d.get("extras", ()):
            if c in family:
                last[family[c]] = max(last.get(family[c], -999), i + SPOILER_GAP + 1 - FAMILY_GAP)
    missing = total - len(days)
    packaged = {p["code"]: p for p in products if not p.get("kind")}
    ranked = pick_pool([p for p in packaged.values() if p["code"] not in used], len(packaged))
    spares: list[str] = []
    if len(ranked) < missing * PER_DAY + SPARES:  # scarce: set spares aside from the whole range first
        spares = [p["code"] for p in ranked[::max(1, len(ranked) // SPARES)][:SPARES]]
    pool = [p for p in ranked if p["code"] not in set(spares)][:missing * PER_DAY + SPARES]
    # A family that appears twice must start early, or its second item cannot keep its distance.
    size = collections.Counter(p["family"] for p in pool)
    pool = [{**p, "again": 4 * (size[p["family"]] - 1), "known": i < KNOWN} for i, p in enumerate(pool)]
    days = list(days)
    for n in range(len(days), total):
        rng = random.Random(f"{seed}-{n}")
        if n >= PACKAGED_GAP:  # what was shown five months ago may return
            pool += [{**packaged[c], "seen": True} for c in days[n - PACKAGED_GAP]["codes"] if c in packaged]
        chain = chains[n % len(chains)]
        before = {kinds.get(c) for c in days[-1]["codes"]} if days else set()
        fixed = plan_fresh(n, fresh, chain, last, before, rng)
        picks = plan_day(n, pool, chain, last, rng, fixed, {cats.get(c) for c in days[-1]["codes"]} if days else set())
        gone = {p["code"] for p in picks}
        pool = [p for p in pool if p["code"] not in gone]
        last.update({p["family"]: n for p in picks})
        days.append({"date": str(START + dt.timedelta(days=n)), "chain": chain, "codes": [p["code"] for p in picks]})
    return days, spares + [p["code"] for p in pool if not p.get("seen")]


def main() -> int:
    chains = [c["id"] for c in json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8"))]
    old = read("schedule.json", {"days": []})
    args = argparse.ArgumentParser()
    args.add_argument("days", nargs="?", type=int, default=0)
    args.add_argument("--from", dest="start", type=dt.date.fromisoformat, default=dt.date.max)
    opt = args.parse_args()
    total = max(DAYS, opt.days, len(old["days"]))
    kept = [d for d in old["days"] if d["date"] < str(opt.start)]
    products = [p for p in read("catalog.json", []) if p["img"]]
    days, spares = extend(kept, products, chains, total)
    body = ",\n".join(json.dumps(d) for d in days)
    (DATA / "schedule.json").write_text(f'{{"spares": {json.dumps(spares)},\n"days": [\n{body}\n]}}\n', encoding="utf-8")
    fam = {p["code"]: p["family"] for p in products}
    codes = [c for d in days for c in d["codes"]]
    print(len(days), "days,", len(set(codes)), "different products,",
          len({fam.get(c, c) for c in codes}), "families,", len(spares), "spares")
    return 0


if __name__ == "__main__":
    sys.exit(main())
