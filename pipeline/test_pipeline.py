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
            "mid": mid, "img": None, "family": n if family is None else family}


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


class Publishing(unittest.TestCase):
    def test_missing_or_odd_price_uses_a_spare(self):
        products = {str(n): product(n) for n in range(4)}
        stock = lambda **p: {"items": {k[1:]: {"price": v} for k, v in p.items()}}
        chains = {"a": stock(_0=10, _1=99, _3=11), "b": stock(_1=10, _2=10, _3=11), "c": stock(_1=10)}
        spares = ["3", "2"]
        self.assertEqual(build.fill({"date": "d", "chain": "a", "codes": ["0", "1"]}, chains, products, spares), ["0", "3"])
        self.assertEqual(spares, ["2"])


class Committed(unittest.TestCase):
    """The real schedule, as checked in."""

    def test_a_full_year_without_repeats(self):
        plan = catalog.read("schedule.json", None)
        if plan is None:
            self.skipTest("no schedule yet")
        codes = [c for d in plan["days"] for c in d["codes"]]
        self.assertGreaterEqual(len(plan["days"]), 365)
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(all(len(d["codes"]) == 7 for d in plan["days"]))
        dates = [dt.date.fromisoformat(d["date"]) for d in plan["days"]]
        self.assertTrue(all((b - a).days == 1 for a, b in zip(dates, dates[1:])))


if __name__ == "__main__":
    unittest.main()
