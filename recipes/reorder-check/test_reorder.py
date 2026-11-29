import io, os, sys, tempfile, unittest, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reorder

HERE = os.path.dirname(os.path.abspath(__file__))
HDR = "name,qty,store,sku,url,price\n"


def R(name, qty, price=None, sku="", url="", store="S", line=2):
    r = {"name": name, "qty": float(qty), "store": store, "sku": sku, "url": url, "price": price, "line": line}
    r["key"] = reorder.item_key(r)
    return r


def hist(*orders):
    return [("o%d" % i, rows) for i, rows in enumerate(orders)]


class Checks(unittest.TestCase):
    def test_clean(self):
        h = hist(*[[R("a", 2, 5.0, sku="A")]] * 4)
        res = reorder.check([R("a", 2, 5.0, sku="A")], h)
        self.assertEqual(reorder.flag_count(res), 0)

    def test_price_over_threshold_only(self):
        h = hist([R("a", 1, 10.0, sku="A"), R("b", 1, 10.0, sku="B")])
        res = reorder.check([R("a", 1, 11.5, sku="A"), R("b", 1, 10.5, sku="B")], h, 10)
        self.assertEqual([p["name"] for p in res["price"]], ["a"])
        res = reorder.check([R("a", 1, 8.0, sku="A")], h, 10)  # drops flag too
        self.assertEqual(len(res["price"]), 1)

    def test_price_exactly_at_threshold_not_flagged(self):
        h = hist([R("a", 1, 10.0, sku="A")])
        self.assertEqual(reorder.check([R("a", 1, 11.0, sku="A")], h, 10)["price"], [])

    def test_qty_outlier_uses_last_four_only(self):
        old = [R("a", 50, sku="A")]
        usual = [R("a", 2, sku="A")]
        h = hist(old, usual, usual, usual, usual)  # the 50 is the 5th-last, ignored
        self.assertEqual(reorder.check([R("a", 2, sku="A")], h)["qty"], [])
        self.assertEqual(len(reorder.check([R("a", 5, sku="A")], h)["qty"]), 1)
        self.assertEqual(len(reorder.check([R("a", 1, sku="A")], h)["qty"]), 1)

    def test_missing_and_new(self):
        h = hist([R("a", 1, sku="A"), R("b", 1, sku="B")])
        res = reorder.check([R("a", 1, sku="A"), R("c", 1, sku="C")], h)
        self.assertEqual([m["name"] for m in res["missing"]], ["b"])
        self.assertEqual([m["name"] for m in res["new"]], ["c"])

    def test_duplicates_by_sku_ignoring_name_case(self):
        h = hist([R("a", 1, sku="A")])
        res = reorder.check([R("Soap", 1, sku="x1", line=2), R("soap ", 1, sku="X1", line=3)], h)
        self.assertEqual(res["duplicates"][0]["lines"], [2, 3])

    def test_name_store_key_without_sku(self):
        self.assertEqual(R("Foo  Bar", 1, store="X")["key"], R("foo bar", 1, store="x")["key"])
        self.assertNotEqual(R("foo", 1, store="X")["key"], R("foo", 1, store="Y")["key"])


class Files(unittest.TestCase):
    def write(self, d, name, text):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(reorder.InputError):
                reorder.read_list(self.write(d, "a.csv", "name,qty\nx,1\n"))
            with self.assertRaises(reorder.InputError):
                reorder.read_list(self.write(d, "b.csv", HDR + "x,abc,S,,,1\n"))
            with self.assertRaises(reorder.InputError):
                reorder.read_list(os.path.join(d, "nope.csv"))
            with self.assertRaises(reorder.InputError):
                reorder.load_history(d)

    def test_last_price_header_alias_and_dollar_sign(self):
        with tempfile.TemporaryDirectory() as d:
            rows = reorder.read_list(self.write(d, "a.csv", "name,qty,store,sku,url,last_price\nx,2,S,K,,\"$1,200.50\"\n"))
            self.assertEqual(rows[0]["price"], 1200.5)

    def test_cli_exit_codes_on_example(self):
        ex = os.path.join(HERE, "example")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = reorder.main(["check", os.path.join(ex, "this-week.csv"), os.path.join(ex, "history"), "--date", "2026-11-28"])
        self.assertEqual(code, 1)
        self.assertIn("Nitrile gloves", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(reorder.main(["check", "missing.csv", ex]), 2)

    def test_example_matches_clean_when_same_as_last(self):
        ex = os.path.join(HERE, "example", "history")
        last = sorted(os.listdir(ex))[-1]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(reorder.main(["check", os.path.join(ex, last), ex]), 0)

    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "order-1.csv")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(reorder.main(["import", os.path.join(HERE, "example", "usual-items.csv"), dest]), 0)
            self.assertEqual(len(reorder.read_list(dest)), 6)


if __name__ == "__main__":
    unittest.main()
