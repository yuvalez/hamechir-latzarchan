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


class Basket(unittest.TestCase):
    """The extra products of the basket game."""

    def setUp(self):
        prices = [4.9, 7.9, 9.9, 12.9, 14.9, 19.9, 24.9]
        self.products = {str(n): product(n, mid=prices[n % 7]) for n in range(60)}
        self.chains = {"a": {"items": {c: {"price": p["mid"]} for c, p in self.products.items()}}}
        self.days = [{"date": str(schedule.START + dt.timedelta(days=i)), "chain": "a", "codes": []} for i in range(200)]
        self.days[0]["codes"] = [str(n) for n in range(7)]

    def pick(self, day=0, spares=(), **kw):
        return build.pick_extras(self.days[day], self.days, self.chains, self.products, list(spares), **kw)

    def test_five_categories_enough_wins_and_repeatable(self):
        got = self.pick()
        self.assertEqual(len({self.products[c]["cat"] for c in got}), 5)
        self.assertGreaterEqual(build.wins([self.products[c]["mid"] for c in self.days[0]["codes"] + got]), build.MIN_WINS)
        self.assertEqual(got, self.pick())

    def test_small_shelf_may_give_two_of_a_category(self):
        for p in self.products.values():
            p["cat"] = f"c{int(p['code']) % 3}"
        per_cat = collections.Counter(self.products[c]["cat"] for c in self.pick())
        self.assertEqual((sum(per_cat.values()), max(per_cat.values())), (5, 2))

    def test_never_what_is_coming_up_nor_anything_like_it(self):
        first = self.pick()
        self.days[1]["codes"], self.days[120]["codes"], self.days[121]["codes"] = [first[0]], ["50"], ["51"]
        self.products["50"]["family"] = self.products[first[1]]["family"]  # another flavour of it
        self.days[0]["extras"] = first  # chosen on an earlier night, before the plan changed
        got = self.pick()
        self.assertEqual(len(got), 5)
        self.assertFalse({first[0], first[1], "50"} & set(got))
        for c in self.products:  # far enough away is fine
            if c not in first[2:] + ["51"] and c not in self.days[0]["codes"]:
                self.products[c]["img"] = None
        self.products.update({str(n): product(n, mid=9.9, cat="z") for n in (90,)})
        self.chains["a"]["items"]["90"] = {"price": 9.9}
        self.assertIn("51", self.pick())

    def test_spares_and_recent_extras_stay_out(self):
        first = self.pick()
        self.days[1]["codes"], self.days[1]["extras"] = [str(n) for n in range(7, 14)], []
        self.assertFalse(set(first) & set(self.pick(spares=first)))
        self.days[0]["extras"] = first
        self.assertFalse(set(first) & set(self.pick(day=1)))

    def test_keeps_a_choice_that_still_fits(self):
        other = next(p for n in range(99) if (p := self.shuffled(n)) != self.pick())
        self.days[0]["extras"] = other
        self.assertEqual(self.pick(), other)

    def shuffled(self, n):
        day = {**self.days[0], "date": str(schedule.START - dt.timedelta(days=500 + n))}
        return build.pick_extras(day, self.days[:1], self.chains, {c: p for c, p in self.products.items() if int(c) > 6 or c in day["codes"]}, list(day["codes"]))

    def test_no_photo_or_no_solution_means_no_basket(self):
        self.assertEqual(self.pick(photo=lambda p: None), [])
        for i in self.chains["a"]["items"].values():
            i["price"] = 1
        for p in self.products.values():
            p["mid"] = 1
        self.assertEqual(self.pick(), [])

    def test_replacements_do_not_repeat_what_the_basket_showed(self):
        self.days[0]["extras"], self.days[5]["codes"] = ["20"], ["gone"]
        self.assertEqual(build.fill(self.days[5], self.chains, self.products, ["20", "21"], self.days), ["21"])

    def test_new_days_keep_away_from_shown_extras(self):
        products = [product(n, mid=2 + n % 50) for n in range(2000)]
        start, _ = schedule.extend([], products, ["a"], 3)
        plain, _ = schedule.extend(start, products, ["a"], 130)
        start[2] = {**start[2], "extras": plain[3]["codes"][:5]}
        longer, _ = schedule.extend(start, products, ["a"], 130)
        soon = {c for d in longer[3:2 + catalog.SPOILER_GAP + 1] for c in d["codes"]}
        self.assertFalse(soon & set(start[2]["extras"]))


class Branches(unittest.TestCase):
    chain = {"id": "a", "branches": [{"store": str(n), "name": f"סניף {n}"} for n in range(3)]}

    def test_branches_take_turns(self):
        days = [{"chain": c} for c in "abababab"]
        self.assertEqual([catalog.branch_for(days, n, self.chain)["store"] for n in (0, 2, 4, 6)], ["0", "1", "2", "0"])

    def test_only_the_coming_branches_are_downloaded(self):
        start = dt.date(2027, 1, 1)
        days = [{"date": str(start + dt.timedelta(days=i * 10)), "chain": "a"} for i in range(9)]
        got = fetch.needed(self.chain, days, start + dt.timedelta(days=10))
        self.assertEqual([b["store"] for b in got], ["0", "1", "2"])
        self.assertEqual([b["store"] for b in fetch.needed(self.chain, days, start + dt.timedelta(days=15))], ["0", "2"])

    def test_first_branch_stands_in_for_missing_or_old_prices(self):
        first, second = self.chain["branches"][:2]
        chains, real = {"a": {"date": "2027-01-10", "items": {}}}, build.load_branch
        self.addCleanup(setattr, build, "load_branch", real)
        for date, want in (("2027-01-09", second), ("2026-12-01", first), (None, first)):
            build.load_branch = lambda c, b: date and {"date": date, "items": {}}
            got, stock = build.prices_for(self.chain, second, chains)
            self.assertEqual((got, stock["date"]), (want, date if want == second else "2027-01-10"))

    def test_configured_branches_are_different(self):
        for c in catalog.config():
            self.assertEqual((len({b["store"] for b in c["branches"]}), len({b["name"] for b in c["branches"]})), (10, 10), c["id"])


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
        family = {p["code"]: p["family"] for p in catalog.read("catalog.json", [])}
        kin = lambda codes: {c for c in codes} | {family[c] for c in codes if c in family}
        for i, d in enumerate(plan["days"]):  # the basket game never gives away what the main game asks next
            if d.get("extras"):
                soon = {k for e in plan["days"][i:i + catalog.SPOILER_GAP + 1] for k in kin(e["codes"])}
                self.assertFalse(kin(d["extras"]) & soon, d["date"])
                puzzle = catalog.json.loads((public / "puzzles" / f"{d['date']}.json").read_text(encoding="utf-8"))
                self.assertEqual([x["id"] for x in puzzle["extras"]], d["extras"])
                self.assertTrue(all(x["img"] and build.picture((public / x["img"]).read_bytes()) for x in puzzle["extras"]), d["date"])
                self.assertGreaterEqual(build.wins([x["price"] for x in puzzle["items"] + puzzle["extras"]]), build.MIN_WINS, d["date"])
        mixed = [d for d in plan["days"] if d["date"] >= "2026-12-20"]
        self.assertTrue(all(sum(fresh.get(c) == "produce" for c in d["codes"]) == 1 for d in mixed))
        self.assertTrue(all(len(d["codes"]) == 7 for d in plan["days"]))
        dates = [dt.date.fromisoformat(d["date"]) for d in plan["days"]]
        self.assertTrue(all((b - a).days == 1 for a, b in zip(dates, dates[1:])))


if __name__ == "__main__":
    unittest.main()
