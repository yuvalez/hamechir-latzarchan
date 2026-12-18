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


def load_chains() -> dict[str, dict]:
    """chain id -> {date, items: {barcode: item}}, packaged products sold in the last month only."""
    out = {}
    for c in json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8")):
        path = DATA / "raw" / f"{c['id']}.json"
        if not path.exists():
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        since = str(dt.date.fromisoformat(raw["date"]) - dt.timedelta(days=30))
        items = {i["code"]: i for i in raw["items"]
                 if len(i["code"]) in (12, 13) and not i["weighted"] and i["price"] > 0
                 and (not i["sold"] or i["sold"] >= since)}
        out[c["id"]] = {"date": raw["date"], "items": items}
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
    products = build(chains, read("images.json", {}), read("overrides.json", {}))
    (DATA / "catalog.json").write_text(
        "[\n" + ",\n".join(json.dumps(p, ensure_ascii=False) for p in products) + "\n]\n", encoding="utf-8")
    print(len(products), "products,", len({p["family"] for p in products}), "families,",
          sum(bool(p["img"]) for p in products), "with photos")
    print(collections.Counter(p["cat"] for p in products))


if __name__ == "__main__":
    main()
