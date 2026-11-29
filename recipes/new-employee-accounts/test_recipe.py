import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import name_check as n


class Lint(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(n.lint({"a1": "STRIPE_KEY", "b2": {"name": "MAIL_PASS", "fields": ["TOTP_HINT"]}}), [])

    def test_bad_name(self):
        self.assertTrue(n.lint({"a1": "my key"}))

    def test_denylist(self):
        self.assertTrue(n.lint({"a1": "LD_PRELOAD"}))
        self.assertTrue(n.lint({"a1": "NODE_OPTIONS"}))

    def test_duplicate(self):
        p = n.lint({"a1": "MAIL_PASS", "b2": "MAIL_PASS"})
        self.assertTrue(any("2 items" in x for x in p))

    def test_value_pasted(self):
        p = n.lint({"a1": "sk_live_" + "a" * 24})
        self.assertTrue(any("secret value" in x for x in p))
        self.assertNotIn("a" * 24, " ".join(p))  # finding does not echo it

    def test_collection_scope(self):
        d = {"a1": {"name": "MAIL_PASS", "collection": "owner-only"}}
        self.assertTrue(n.lint(d, {"agents-mail"}))
        self.assertFalse(n.lint(d, {"owner-only"}))

    def test_cli(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"a1": "MAIL_PASS"}, f)
        self.assertEqual(n.main([f.name]), 0)
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
