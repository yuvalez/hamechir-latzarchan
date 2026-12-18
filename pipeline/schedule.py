"""Plan a year of puzzles in data/schedule.json: 365 days, 7 products each, no product twice.

Re-running never changes days that are already planned; it only adds days at the end.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import random
import sys

from catalog import DATA, ROOT, read

START = dt.date(2026, 12, 18)
DAYS, PER_DAY, SPARES, FAMILY_GAP = 365, 7, 250, 90
LIMITS = collections.defaultdict(lambda: 2, alcohol=1, pets=1, baby=1)
SEED = 613
KNOWN = 1400  # size of the best-known group; three of each day's seven come from it while it lasts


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


def plan_day(day: int, pool: list[dict], chain: str, last: dict, rng: random.Random) -> list[dict]:
    """Seven products of one chain, one from each price band, with mixed categories."""
    here = [p for p in pool if chain in p["chains"] and day - last.get(p["family"], -999) >= FAMILY_GAP]
    if len(here) < PER_DAY:
        raise RuntimeError(f"day {day}: only {len(here)} products left for {chain}")
    left = collections.Counter(p["cat"] for p in pool)
    here.sort(key=lambda p: p["mid"])
    chosen: list[dict] = []
    for band in range(PER_DAY):
        part = here[band * len(here) // PER_DAY:(band + 1) * len(here) // PER_DAY]
        used = collections.Counter(p["cat"] for p in chosen)
        fams = {p["family"] for p in chosen}
        ok = [p for p in part if used[p["cat"]] < LIMITS[p["cat"]] and p["family"] not in fams]
        if not ok:
            ok = [p for p in here if used[p["cat"]] < LIMITS[p["cat"]] and p["family"] not in fams]
        if not ok:
            raise RuntimeError(f"day {day}: cannot mix categories for {chain}")
        if (band - day) % PER_DAY in (0, 2, 4):  # rotate, so "familiar" never hints at the price
            ok = [p for p in ok if p.get("known")] or ok
        else:
            ok = [p for p in ok if not p.get("known")] or ok
        # Favour well-supplied categories and products that few other chains could use.
        weight = [left[p["cat"]] * (1 + (p.get("again") or 0)) / len(p["chains"]) ** 1.5 / (1 + 2 * used[p["cat"]]) for p in ok]
        chosen.append(rng.choices(ok, weight)[0])
    rng.shuffle(chosen)
    return chosen


def extend(days: list[dict], products: list[dict], chains: list[str], total: int, seed: int = SEED) -> tuple[list[dict], list[str]]:
    """(all days up to `total`, spare barcodes)."""
    used = {c for d in days for c in d["codes"]}
    family = {p["code"]: p["family"] for p in products}
    last = {family[c]: i for i, d in enumerate(days) for c in d["codes"] if c in family}
    missing = total - len(days)
    fresh = [p for p in products if p["code"] not in used]
    pool = pick_pool(fresh, missing * PER_DAY + SPARES)
    if len(pool) < missing * PER_DAY:
        raise RuntimeError(f"need {missing * PER_DAY} products, have {len(pool)}")
    # A family that appears twice must start early, or its second item cannot keep its distance.
    size = collections.Counter(p["family"] for p in pool)
    pool = [{**p, "again": 4 * (size[p["family"]] - 1), "known": i < KNOWN} for i, p in enumerate(pool)]
    days = list(days)
    for n in range(len(days), total):
        rng = random.Random(f"{seed}-{n}")
        chain = chains[n % len(chains)]
        picks = plan_day(n, pool, chain, last, rng)
        gone = {p["code"] for p in picks}
        pool = [p for p in pool if p["code"] not in gone]
        last.update({p["family"]: n for p in picks})
        days.append({"date": str(START + dt.timedelta(days=n)), "chain": chain, "codes": [p["code"] for p in picks]})
    return days, [p["code"] for p in pool]


def main() -> int:
    chains = [c["id"] for c in json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8"))]
    old = read("schedule.json", {"days": []})
    total = max(DAYS, int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    products = read("catalog.json", [])
    days, spares = extend(old["days"], products, chains, total)
    body = ",\n".join(json.dumps(d) for d in days)
    (DATA / "schedule.json").write_text(f'{{"spares": {json.dumps(spares)},\n"days": [\n{body}\n]}}\n', encoding="utf-8")
    fam = {p["code"]: p["family"] for p in products}
    codes = [c for d in days for c in d["codes"]]
    print(len(days), "days,", len(set(codes)), "different products,",
          len({fam.get(c, c) for c in codes}), "families,", len(spares), "spares")
    return 0


if __name__ == "__main__":
    sys.exit(main())
