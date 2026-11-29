import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_dns as d
import unsub as u

GOOD = {"example.com": ["v=spf1 include:_spf.mailhost.example ~all"],
        "mail._domainkey.example.com": ["v=DKIM1; k=rsa; p=ABCDEF"],
        "_dmarc.example.com": ["v=DMARC1; p=none; rua=mailto:r@example.com"]}


class Dns(unittest.TestCase):
    def levels(self, recs, sel="mail"):
        return [r[1] for r in d.run("example.com", sel, lambda n: recs.get(n, []))]

    def test_good(self):
        self.assertNotIn("FAIL", self.levels(GOOD))

    def test_missing_all(self):
        self.assertEqual(self.levels({}).count("FAIL"), 3)

    def test_two_spf(self):
        r = d.check_spf(["v=spf1 -all", "v=spf1 ~all"])
        self.assertEqual(r[0][0], "FAIL")

    def test_plus_all(self):
        self.assertEqual(d.check_spf(["v=spf1 +all"])[0][0], "FAIL")

    def test_revoked_dkim(self):
        self.assertEqual(d.check_dkim(["v=DKIM1; p="])[0][0], "FAIL")

    def test_dmarc_no_policy(self):
        self.assertEqual(d.check_dmarc(["v=DMARC1; rua=mailto:x@example.com"])[0][0], "FAIL")

    def test_cli_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(GOOD, f)
        self.assertEqual(d.main(["example.com", "--selector", "mail", "--from-file", f.name]), 0)
        os.unlink(f.name)


H = {"From": "News <n@shop.example>", "List-Unsubscribe": "<mailto:u@x.example>, <https://bulk.example.net/u/1>",
     "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


class Unsub(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(u.one_click_target(H, ["bulk.example.net"]), "https://bulk.example.net/u/1")

    def test_unknown_host(self):
        self.assertIsNone(u.one_click_target(H, ["other.example"]))

    def test_mailto_only(self):
        h = dict(H, **{"List-Unsubscribe": "<mailto:u@x.example>"})
        self.assertIsNone(u.one_click_target(h, ["x.example"]))

    def test_no_post_header(self):
        h = {k: v for k, v in H.items() if k != "List-Unsubscribe-Post"}
        self.assertIsNone(u.one_click_target(h, ["bulk.example.net"]))

    def test_http_refused(self):
        h = dict(H, **{"List-Unsubscribe": "<http://bulk.example.net/u/1>"})
        self.assertIsNone(u.one_click_target(h, ["bulk.example.net"]))

    def test_vendor_never(self):
        h = dict(H, From="Billing <b@pay.vendor.example>")
        self.assertIsNone(u.one_click_target(h, ["bulk.example.net"], ["vendor.example"]))


if __name__ == "__main__":
    unittest.main()
