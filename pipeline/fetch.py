"""Download the newest full price files into data/raw/: each chain's first branch, and the branches of the coming days.

    fetch.py [--all]      --all downloads every configured branch, to check chains.json
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

from catalog import AHEAD, DATA, branch_for, config, raw_path, read
from sources import Portal, Shufersal, rows, unpack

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


def needed(chain: dict, days: list[dict], today: dt.date) -> list[dict]:
    """The first branch, then those of the days about to be published."""
    end = today + dt.timedelta(days=AHEAD)
    out = [chain["branches"][0]]
    for n, d in enumerate(days):
        if d["chain"] == chain["id"] and str(today) <= d["date"] < str(end) and (b := branch_for(days, n, chain)) not in out:
            out.append(b)
    return out


def fetch(chain: dict, branches: list[dict]) -> int:
    """Download these branches one after the other; returns how many worked."""
    portal = Portal(chain["user"]) if chain["kind"] == "portal" else None
    files = portal.list("PriceFull") if portal else []
    done = 0
    for b in branches:
        try:
            if portal:
                f = newest(files, b["store"])
                blob = portal.download(f["name"])
            else:
                src = Shufersal()
                f = newest(src.list("PriceFull", store=b["store"]), b["store"])
                blob = src.download_url(f["url"])
            xml = unpack(blob)
            items = rows(xml, "item") or rows(xml, "product")
            if len(items) < 1000:
                raise RuntimeError(f"only {len(items)} items in {f['name']}")
            out = {"chain": chain["id"], "file": f["name"], "date": f["date"], "items": [normalise(i) for i in items]}
            raw_path(chain, b).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
            print(f"{chain['id']} {b['store']} {b['name']}: {len(items)} items from {f['date']}")
            done += 1
        except Exception as e:  # one branch failing must not lose the others
            print(f"{chain['id']} {b['store']}: FAILED {e!r}", file=sys.stderr)
    return done


def main() -> int:
    (DATA / "raw").mkdir(parents=True, exist_ok=True)
    today = dt.datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    days = read("schedule.json", {"days": []})["days"]
    done = 0
    with ThreadPoolExecutor(5) as ex:
        jobs = [(c, ex.submit(fetch, c, c["branches"] if "--all" in sys.argv else needed(c, days, today))) for c in config()]
        for c, job in jobs:
            try:
                done += job.result()
            except Exception as e:  # one chain failing must not lose the others
                print(f"{c['id']}: FAILED {e!r}", file=sys.stderr)
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
