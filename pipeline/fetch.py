"""Download the newest full price file of each configured branch into data/raw/<chain>.json."""
from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sources import Portal, Shufersal, rows, unpack

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
NAME = re.compile(r"^PriceFull\d{13}-(?:\d{3}-)?0*(\d+)-(20\d{6})-?(\d{4,6})\.gz$")


def newest(files: list[dict], store: str) -> dict:
    """The latest file for a store, by the date and time in its name."""
    hits = [(m[2] + m[3].ljust(6, "0"), f) for f in files
            if (m := NAME.match(f["name"])) and m[1] == store.lstrip("0")]
    if not hits:
        raise LookupError(f"no PriceFull file for store {store}")
    stamp, f = max(hits, key=lambda h: h[0])
    return {**f, "date": f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"}


def normalise(r: dict) -> dict:
    return {
        "code": r.get("itemcode", "").lstrip("0"),
        "name": r.get("itemname") or r.get("itemnm", ""),
        "desc": r.get("manufactureitemdescription") or r.get("manufactureritemdescription", ""),
        "maker": r.get("manufacturename") or r.get("manufacturername", ""),
        "unit": r.get("unitqty", ""),
        "qty": r.get("quantity", ""),
        "weighted": r.get("bisweighted", "0") == "1",
        "sold": r.get("lastsaledatetime", "")[:10],
        "updated": r.get("priceupdatetime") or r.get("priceupdatedate", ""),
        "price": float(r.get("itemprice") or 0),
    }


def fetch(chain: dict) -> str:
    if chain["kind"] == "shufersal":
        src = Shufersal()
        f = newest(src.list("PriceFull", store=chain["store"]), chain["store"])
        blob = src.download_url(f["url"])
    else:
        src = Portal(chain["user"])
        f = newest(src.list("PriceFull"), chain["store"])
        blob = src.download(f["name"])
    xml = unpack(blob)
    items = rows(xml, "item") or rows(xml, "product")
    if len(items) < 1000:
        raise RuntimeError(f"only {len(items)} items in {f['name']}")
    out = {"chain": chain["id"], "file": f["name"], "date": f["date"], "items": [normalise(i) for i in items]}
    (RAW / f"{chain['id']}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return f"{chain['id']}: {len(items)} items from {f['date']}"


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    chains = json.loads((ROOT / "pipeline" / "chains.json").read_text(encoding="utf-8"))
    failed = 0
    with ThreadPoolExecutor(5) as ex:
        for c, job in [(c, ex.submit(fetch, c)) for c in chains]:
            try:
                print(job.result())
            except Exception as e:  # one chain failing must not lose the others
                failed += 1
                print(f"{c['id']}: FAILED {e!r}", file=sys.stderr)
    return 1 if failed == len(chains) else 0


if __name__ == "__main__":
    sys.exit(main())
