import collections
import datetime as dt
import unittest

import build
import catalog
import fetch
import names
import schedule
import sources


def item(name="במבה 80 גרם", price=4.0, qty="80.00", unit="גרם"):
    return {"code": "7290000066318", "name": name, "price": price, "qty": qty, "unit": unit}


def product(n, family=None, chains=("a", "b"), mid=10.0, cat=None):
    return {"code": str(n), "name": f"מוצר {n}", "size": "1 ליטר", "cat": cat or f"c{n % 9}", "chains": list(chains),
            "mid": mid, "img": "x.jpg", "family": n if family is None else family}


class Parsing(unittest.TestCase):
    def test_rows_lowercases_tags(self):
        xml = "<Root><Items><Item><ItemCode>1</ItemCode><ItemPrice>2.5</ItemPrice></Item></Items></Root>".encode()
        self.assertEqual(sources.rows(xml, "item"), [{"itemcode": "1", "itemprice": "2.5"}])

    def test_dtd_is_refused(self):
        with self.assertRaises(ValueError):
            sources.unpack(b"<!DOCTYPE x><Root/>")

    def test_newest_file_of_the_right_store(self):
        files = [{"name": n} for n in (
            "PriceFull7290058140886-001-005-20261218-001013.gz", "PriceFull7290058140886-001-005-20261218-062843.gz",
            "PriceFull7290058140886-001-050-20261219-062843.gz", "PriceFull7290803800003-005-202405221225.gz")]
        got = fetch.newest(files, "005")
        self.assertEqual((got["name"], got["date"]), (files[1]["name"], "2026-12-18"))


class Names(unittest.TestCase):
    def test_clean(self):
        for raw, want in {
            "במבה ביסלי ברביקיו מיקס 70 גרם": ("במבה ביסלי ברביקיו מיקס", "70 גרם"),
            "תפוגן קריספי ציפס פוטטוס 1.25 קג": ("תפוגן קריספי צ'יפס פוטטוס", '1.25 ק"ג'),
            'שישיית בירה מכבי 7.9% 330 מ"ל': ("שישיית בירה מכבי 7.9%", '6 × 330 מ"ל'),
            "נסקפה קפוצינו וניל 8*17 גרם": ("נסקפה קפוצינו וניל", "8 × 17 גרם"),
            "סנו אנטי קאלק מרסס": ("סנו אנטי קאלק מרסס", ""),
        }.items():
            self.assertEqual(names.clean(raw), want)

    def test_size_must_agree_with_other_chains(self):
        self.assertEqual(catalog.agreed_size("80 גרם", [item()]), "80 גרם")
        self.assertIsNone(catalog.agreed_size("200 גרם", [item()]))
        self.assertEqual(catalog.agreed_size('80 מ"ל', [item()]), "80 גרם")
        self.assertEqual(catalog.agreed_size("6 × 540 גרם", [item(qty="540")]), "540 גרם")


class Year(unittest.TestCase):
    def setUp(self):
        self.products = [product(n, mid=2 + n % 50) for n in range(2000)]

    def test_no_repeats_and_right_chain(self):
        days, spares = schedule.extend([], self.products, ["a", "b"], 100)
        codes = [c for d in days for c in d["codes"]]
        self.assertEqual((len(codes), len(set(codes))), (700, 700))
        self.assertFalse(set(codes) & set(spares))
        self.assertEqual([d["chain"] for d in days[:3]], ["a", "b", "a"])

    def test_repeatable_and_extending_keeps_old_days(self):
        a, _ = schedule.extend([], self.products, ["a", "b"], 60)
        b, _ = schedule.extend([], self.products, ["a", "b"], 60)
        self.assertEqual(a, b)
        longer, _ = schedule.extend(a, self.products, ["a", "b"], 80)
        self.assertEqual(longer[:60], a)
        self.assertEqual(len({c for d in longer for c in d["codes"]}), 560)

    def test_flavours_keep_their_distance(self):
        twins = [product(n, family=n % 1000, mid=2 + n % 50) for n in range(2000)]
        days, _ = schedule.extend([], twins, ["a"], 150)
        seen = collections.defaultdict(list)
        for i, d in enumerate(days):
            for c in d["codes"]:
                seen[int(c) % 1000].append(i)
        self.assertTrue(all(b - a >= schedule.FAMILY_GAP for v in seen.values() for a, b in zip(v, v[1:])))


class Fresh(unittest.TestCase):
    def setUp(self):
        shelf = lambda kind, n: [{**product(f"{kind}{i}", cat=kind), "kind": kind, "family": f"{kind}{i}"} for i in range(n)]
        self.products = [product(n, mid=2 + n % 50) for n in range(2000)]
        self.fresh = shelf("produce", 40) + shelf("fish", 15) + shelf("butcher", 15) + shelf("electric", 40)

    def test_one_produce_a_day_and_changing_extras(self):
        days, spares = schedule.extend([], self.products + self.fresh, ["a", "b"], 150)
        kind = {p["code"]: p["kind"] for p in self.fresh}
        kinds = [[kind[c] for c in d["codes"] if c in kind] for d in days]
        self.assertTrue(all(k.count("produce") == 1 and len(k) <= 2 and len(d["codes"]) == 7 for k, d in zip(kinds, days)))
        extras = [next((k for k in day if k != "produce"), None) for day in kinds]
        self.assertEqual(set(extras), {"fish", "butcher", "electric", None})
        self.assertFalse(any(a and a == b for a, b in zip(extras, extras[1:])))
        self.assertFalse(set(spares) & set(kind))
        cat = {p["code"]: p["cat"] for p in self.products + self.fresh}
        self.assertTrue(all(len({cat[c] for c in d["codes"]}) == 7 for d in days))
        seen = collections.defaultdict(list)
        for i, d in enumerate(days):
            for c in d["codes"]:
                seen[c].append(i)
        self.assertTrue(all(b - a >= schedule.GAPS[kind[c]] for c, v in seen.items() for a, b in zip(v, v[1:])))

    def test_out_of_season_is_replaced_by_its_own_kind(self):
        products = {p["code"]: p for p in self.products[:3] + self.fresh[:3]}
        chains = {"a": {"items": {c: {"price": 10} for c in ("0", "1", "2", "produce1", "produce2")}}}
        days = [{"date": "2027-01-01", "chain": "a", "codes": ["produce1"]},
                {"date": "2027-01-02", "chain": "a", "codes": ["0", "produce0"]}]
        self.assertEqual(build.fill(days[1], chains, products, ["1"], days), ["0", "produce2"])


class Publishing(unittest.TestCase):
    def test_missing_or_odd_price_uses_a_spare(self):
        products = {str(n): product(n) for n in range(4)}
        stock = lambda **p: {"items": {k[1:]: {"price": v} for k, v in p.items()}}
        chains = {"a": stock(_0=10, _1=99, _3=11), "b": stock(_1=10, _2=10, _3=11), "c": stock(_1=10)}
        spares = ["3", "2"]
        self.assertEqual(build.fill({"date": "d", "chain": "a", "codes": ["0", "1"]}, chains, products, spares), ["0", "3"])
        self.assertEqual(spares, ["2"])

    def test_product_without_a_photo_is_replaced(self):
        products = {str(n): product(n) for n in range(4)}
        products["0"]["img"] = products["1"]["img"] = None
        chains = {"a": {"items": {str(n): {"price": 10} for n in range(4)}}}
        self.assertEqual(build.fill({"date": "d", "chain": "a", "codes": ["0", "2"]}, chains, products, ["1", "3"]), ["3", "2"])

    def test_single_pixel_and_cut_off_photos_are_refused(self):
        def jpeg(h, w):
            return b"\xff\xd8\xff\xc0\x00\x0b\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x01\x01\x11\x00\xff\xd9"
        self.assertTrue(build.picture(jpeg(400, 300)))
        self.assertFalse(build.picture(jpeg(1, 1)))
        self.assertFalse(build.picture(jpeg(400, 300)[:-2]))
        self.assertFalse(build.picture(b"<html>"))


class Committed(unittest.TestCase):
    """The real schedule, as checked in."""

    def test_a_full_year_with_rested_products_and_photos(self):
        plan = catalog.read("schedule.json", None)
        if plan is None:
            self.skipTest("no schedule yet")
        codes = [c for d in plan["days"] for c in d["codes"]]
        self.assertGreaterEqual(len(plan["days"]), 365)
        fresh = {f["id"]: f["kind"] for f in catalog.load_fresh()}
        seen = collections.defaultdict(list)
        for i, d in enumerate(plan["days"]):
            for c in d["codes"]:
                seen[c].append(i)
        self.assertTrue(all(b - a >= schedule.PACKAGED_GAP for c, v in seen.items() if c not in fresh for a, b in zip(v, v[1:])))
        public = catalog.ROOT / "public"
        for path in sorted((public / "puzzles").glob("*.json")):
            if path.stem >= "2026-12-19":
                for item in catalog.json.loads(path.read_text(encoding="utf-8"))["items"]:
                    self.assertTrue(item["img"] and build.picture((public / item["img"]).read_bytes()), (path.stem, item["name"]))
        mixed = [d for d in plan["days"] if d["date"] >= "2026-12-20"]
        self.assertTrue(all(sum(fresh.get(c) == "produce" for c in d["codes"]) == 1 for d in mixed))
        self.assertTrue(all(len(d["codes"]) == 7 for d in plan["days"]))
        dates = [dt.date.fromisoformat(d["date"]) for d in plan["days"]]
        self.assertTrue(all((b - a).days == 1 for a, b in zip(dates, dates[1:])))


if __name__ == "__main__":
    unittest.main()
