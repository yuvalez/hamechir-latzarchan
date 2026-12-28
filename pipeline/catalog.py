"""Build data/catalog.json: every product good enough to ask about, best known first."""
from __future__ import annotations

import collections
import datetime as dt
import json
import re
import statistics
from pathlib import Path

import names

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MIN_CHAINS, MAX_SPREAD, PRICE_RANGE = 3, 1.8, (2.0, 180.0)
SPOILER_GAP = 120  # days between showing a product in the basket game and asking about it, or one like it, in the main game
AHEAD = 14  # days of puzzles kept published
STALE = 3  # days a branch's prices may be older than those of the chain's first branch
MAX_PRICE = 200.0  # the end of the slider in the game


def load_fresh() -> list[dict]:
    """Hand-picked produce, fish, butchery and electricals. Each chain has its own code for goods sold by weight."""
    return json.loads((ROOT / "pipeline" / "fresh.json").read_text(encoding="utf-8"))


def config() -> list[dict]:
    return json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8"))


def raw_path(chain: dict, branch: dict) -> Path:
    """The chain's first branch, which stands for the chain in the catalog, is <chain>.json; others are <chain>-<store>.json."""
    return DATA / "raw" / (f"{chain['id']}.json" if branch == chain["branches"][0] else f"{chain['id']}-{branch['store']}.json")


def branch_for(days: list[dict], n: int, chain: dict) -> dict:
    """The branch of planned day `n`: a chain's branches take turns, one each time its day comes."""
    visit = sum(d["chain"] == chain["id"] for d in days[:n])
    return chain["branches"][visit % len(chain["branches"])]


def load_branch(chain: dict, branch: dict) -> dict | None:
    """{date, items: {barcode or fresh id: item}}, products sold in the last month only; None when not downloaded."""
    path = raw_path(chain, branch)
    if not path.exists():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    since = str(dt.date.fromisoformat(raw["date"]) - dt.timedelta(days=30))
    sold = {i["code"]: i for i in raw["items"] if i["price"] > 0 and (not i["sold"] or i["sold"] >= since)}
    items = {k: i for k, i in sold.items() if len(k) in (12, 13) and not i["weighted"]}
    for f in load_fresh():
        i = sold.get(f.get("codes", {}).get(chain["id"]))
        if i and i["weighted"]:  # the price of one kilo
            items[f["id"]] = i
    return {"date": raw["date"], "items": items}


def load_chains() -> dict[str, dict]:
    """chain id -> prices at its first branch."""
    return {c["id"]: x for c in config() if (x := load_branch(c, c["branches"][0]))}


def sane(code: str, chain: str, chains: dict) -> bool:
    """Stocked by the chain, at a price in line with the other chains."""
    if code not in chains[chain]["items"]:
        return False
    prices = [x["items"][code]["price"] for x in chains.values() if code in x["items"]]
    mid, here = statistics.median(prices), chains[chain]["items"][code]["price"]
    return here <= MAX_PRICE and max(here / mid, mid / here) <= MAX_SPREAD


def fresh_products(chains: dict[str, dict], images: dict[str, str]) -> list[dict]:
    """The hand-picked goods as catalog entries; `kind` sets them apart from packaged groceries.

    A photo of the very product is used when there is one, else our general photo.
    """
    out = []
    for f in load_fresh():
        at = [c for c in sorted(chains) if sane(f["id"], c, chains)]
        if at:
            mid = statistics.median(chains[c]["items"][f["id"]]["price"] for c in at)
            out.append({"code": f["id"], "name": f["name"], "size": f["size"], "cat": f["cat"], "kind": f["kind"],
                        "chains": at, "mid": round(mid, 2), "img": images.get(f["id"]) or f"products/fresh/{f['photo']}.jpg", "family": f["id"]})
    return out


def agreed_size(size: str, items: list[dict]) -> str | None:
    """Check the label size against the quantities chains report; drop a wrong pack multiplier."""
    label = names.grams(size)
    if label is None:
        return size
    reported = []
    for i in items:
        unit = names.UNIT.get(i["unit"], i["unit"])
        g = names.grams(f"{i['qty']} {unit}")
        if g and g > 1:
            reported.append(g)
    if not reported:
        return size
    near = lambda a, b: abs(a - b) <= 0.06 * b
    # Labels sometimes say ml for solids (or the reverse); believe the unit most chains report.
    units = collections.Counter(names.UNIT.get(i["unit"], i["unit"]) for i in items)
    for a, b in (('מ"ל', "גרם"), ("גרם", 'מ"ל')):
        if size.endswith(" " + a) and units[b] * 2 > len(items):
            size = size.removesuffix(a) + b
    if sum(near(label, g) for g in reported) * 2 >= len(reported):
        return size
    if " × " in size:
        n, one = size.split(" × ", 1)
        if any(near(names.grams(one), g) for g in reported):
            # Beverage packs are often reported per bottle; a "6 × 540 g" soap pack really is 540 g in all.
            return size if one.endswith(('מ"ל', "ליטר")) else one
    return None


def build(chains: dict[str, dict], images: dict[str, str], overrides: dict) -> list[dict]:
    count = collections.Counter(c for x in chains.values() for c in x["items"])
    out = []
    for code, n in count.items():
        fix = overrides.get(code, {})
        if n < MIN_CHAINS or fix.get("drop"):
            continue
        sold_at = {c: x["items"][code] for c, x in chains.items() if code in x["items"]}
        prices = [i["price"] for i in sold_at.values()]
        mid = statistics.median(prices)
        if max(prices) / min(prices) > MAX_SPREAD or not PRICE_RANGE[0] <= mid <= PRICE_RANGE[1]:
            continue
        raw = sold_at.get("tivtaam", {}).get("name", "")  # the only chain that does not cut names short
        if not raw and "name" not in fix:
            continue
        if names.EXCLUDE.search(raw):
            continue
        name, size = names.clean(raw)
        name, size = fix.get("name", name), fix.get("size") or agreed_size(size, list(sold_at.values())) if size or fix.get("size") else ""
        if not size or len(name) < 4 or (re.search(r"\d{2,}$", name) and "name" not in fix):
            continue
        cat = fix.get("cat") or names.category(name)
        if not cat:
            continue
        out.append({"code": code, "name": name, "size": size, "cat": cat, "chains": sorted(sold_at),
                    "mid": round(mid, 2), "img": images.get(code)})
    out.sort(key=lambda p: (-len(p["chains"]) - (1.5 if p["img"] else 0), len(p["name"]), p["code"]))
    return mark_families(out)


def mark_families(products: list[dict]) -> list[dict]:
    """Give near-identical products (other flavour or size) a shared family number."""
    families: list[frozenset[str]] = []
    by_word: dict[str, set[int]] = collections.defaultdict(set)
    for p in products:
        t = names.tokens(p["name"])
        hits = collections.Counter(i for w in t for i in by_word[w])
        fam = next((i for i, shared in hits.most_common()
                    if (shared >= 2 and shared / len(t | families[i]) >= 0.5) or t == families[i]), None)
        if fam is None:
            fam = len(families)
            families.append(t)
            for w in t:
                by_word[w].add(fam)
        p["family"] = fam
    return products


def read(name: str, default):
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def main() -> None:
    chains = load_chains()
    fresh = fresh_products(chains, read("images.json", {}))
    ids = {p["code"] for p in fresh}
    products = [p for p in build(chains, read("images.json", {}), read("overrides.json", {})) if p["code"] not in ids] + fresh
    (DATA / "catalog.json").write_text(
        "[\n" + ",\n".join(json.dumps(p, ensure_ascii=False) for p in products) + "\n]\n", encoding="utf-8")
    print(len(products), "products,", len({p["family"] for p in products}), "families,",
          sum(bool(p["img"]) for p in products), "with photos")
    print(collections.Counter(p["cat"] for p in products))


if __name__ == "__main__":
    main()
