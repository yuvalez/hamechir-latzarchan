"""Look up product photos on Open Food Facts and its sister sites (CC BY-SA) and record their URLs in data/images.json."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

from catalog import DATA, read

SITES = ["openfoodfacts", "openbeautyfacts", "openproductsfacts"]


def lookup(site: str, codes: list[str]) -> dict[str, str]:
    q = urllib.parse.urlencode({"code": ",".join(c.zfill(13) for c in codes), "fields": "code,image_front_url",
                                "page_size": len(codes)})
    for wait in (10, 20, 40, 60, 0):
        try:
            req = urllib.request.Request(f"https://world.{site}.org/api/v2/search?{q}", headers={"User-Agent": "SupermarketPriceGame/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                found = json.load(r)["products"]
            return {p["code"].lstrip("0"): p["image_front_url"] for p in found if p.get("image_front_url")}
        except OSError:
            time.sleep(wait)
    raise RuntimeError(f"{site} is not answering")


def main() -> None:
    known: dict[str, str | None] = read("images.json", {})
    todo = [p["code"] for p in read("catalog.json", []) if p["code"] not in known and p["code"].isdigit()]
    for i in range(0, len(todo), 100):
        batch = todo[i:i + 100]
        try:
            hits: dict[str, str] = {}
            for site in SITES:
                hits = {**lookup(site, batch), **hits}
        except RuntimeError as e:  # leave the batch unknown so the next run retries it
            print(i, e, flush=True)
            continue
        known.update({c: hits.get(c) for c in batch})
        (DATA / "images.json").write_text(json.dumps(known, indent=0), encoding="utf-8")
        print(f"{i + len(batch)}/{len(todo)}: {sum(map(bool, known.values()))} photos", flush=True)
        time.sleep(6.5)  # the search API allows 10 requests a minute


if __name__ == "__main__":
    main()
