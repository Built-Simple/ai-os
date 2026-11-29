import io, json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adapter, sync, fakes
from adapter import ConnectorError, NotImplementedConnector, load_adapter
from free_adapter import FreeAdapter
from hubspot_adapter import HubSpotAdapter
from airtable_adapter import AirtableAdapter

NOSLEEP = lambda s: None


def free():
    return FreeAdapter(home=tempfile.mkdtemp())


class Free(unittest.TestCase):
    def test_interface(self):
        f = free()
        co = f.upsert_company({"name": "Acme", "domain": "acme.example"})
        c = f.upsert_contact({"name": "Ann", "email": "ann@acme.example", "company_id": co["id"]})
        again = f.upsert_contact({"email": "ANN@acme.example", "title": "CEO"})
        self.assertEqual(again["id"], c["id"])
        self.assertEqual(len(f.list_contacts()), 1)
        self.assertEqual(f.find_company(domain="ACME.example")[0]["id"], co["id"])
        d = f.upsert_deal({"title": "Pilot", "stage": "proposal", "amount": "500"})
        self.assertEqual(f.find_deal(title="pilot")[0]["id"], d["id"])
        f.log_activity({"kind": "email", "contact_id": c["id"], "outcome": "replied"})
        self.assertEqual(f.crm.outcomes()["by_outcome"], {"replied": 1})


class HubSpot(unittest.TestCase):
    def setUp(self):
        self.srv = fakes.FakeHubSpot()
        self.addCleanup(self.srv.stop)
        self.h = HubSpotAdapter(token=fakes.TOKEN, base_url=self.srv.url, min_interval=0,
                                sleep=NOSLEEP)

    def test_upsert_find_list_paging(self):
        for i in range(5):
            self.h.upsert_contact({"name": "Pat %d" % i, "email": "P%d@x.example" % i})
        self.assertEqual(len(self.h.list_contacts()), 5)          # 3 pages
        again = self.h.upsert_contact({"email": "p3@X.example", "title": "VP"})
        self.assertEqual(len(self.h.list_contacts()), 5)
        got = self.h.find_contact(email="P3@x.example")[0]
        self.assertEqual((got["id"], got["title"], got["name"]), (again["id"], "VP", "Pat 3"))
        self.assertEqual(self.srv.objs["contacts"][got["id"]]["properties"]["email"], "p3@x.example")

    def test_deal_stage_mapping(self):
        d = self.h.upsert_deal({"title": "D", "stage": "won", "amount": "10"})
        self.assertEqual(self.srv.objs["deals"][d["id"]]["properties"]["dealstage"], "closedwon")
        self.assertEqual((d["stage"], d["status"]), ("won", "won"))

    def test_log_activity(self):
        r = self.h.log_activity({"kind": "email", "subject": "Hi", "body": "b",
                                 "outcome": "replied", "contact_id": "42"})
        o = self.srv.objs["emails"][r["id"]]
        self.assertEqual(o["properties"]["hs_email_subject"], "Hi")
        self.assertIn("[outcome: replied]", o["properties"]["hs_email_text"])
        self.assertEqual(o["associations"][0]["to"]["id"], "42")
        with self.assertRaises(ConnectorError):
            self.h.log_activity({"kind": "carrier-pigeon"})

    def test_retry_on_429(self):
        self.srv.fail_429 = 2
        self.assertEqual(self.h.list_contacts(), [])

    def test_bad_token_does_not_leak(self):
        h = HubSpotAdapter(token="wrong-secret-xyz", base_url=self.srv.url, min_interval=0)
        with self.assertRaises(ConnectorError) as cm:
            h.list_contacts()
        self.assertIn("401", str(cm.exception))
        self.assertNotIn("wrong-secret-xyz", str(cm.exception))

    def test_missing_token(self):
        os.environ.pop("HUBSPOT_TOKEN", None)
        with self.assertRaises(ConnectorError):
            HubSpotAdapter()


class Airtable(unittest.TestCase):
    def setUp(self):
        self.srv = fakes.FakeAirtable()
        self.addCleanup(self.srv.stop)
        self.a = AirtableAdapter(base_id="appFAKE", token=fakes.TOKEN, base_url=self.srv.url,
                                 min_interval=0, sleep=NOSLEEP)

    def test_upsert_find_list(self):
        for i in range(5):
            self.a.upsert_company({"name": "Co %d" % i, "domain": "co%d.example" % i})
        self.assertEqual(len(self.a.list_companies()), 5)
        r = self.a.upsert_company({"domain": "CO2.example", "industry": "roofing"})
        self.assertEqual(len(self.a.list_companies()), 5)
        self.assertEqual(self.a.find_company(domain="co2.example")[0]["industry"], "roofing")
        self.assertTrue(r["updated_at"].startswith("20"))

    def test_quote_in_value(self):
        self.a.create("contacts", {"name": "O'Neil", "email": "o'neil@x.example"})
        self.assertEqual(len(self.a.find_contact(email="o'neil@x.example")), 1)

    def test_log_activity_and_setup_errors(self):
        r = self.a.log_activity({"kind": "email", "outcome": "bounced", "contact_email": "a@x.example"})
        self.assertEqual(self.srv.tables["activities"][r["id"]]["fields"]["outcome"], "bounced")
        with self.assertRaises(ConnectorError):
            AirtableAdapter(token="t")


class Stubs(unittest.TestCase):
    def test_stubs_say_todo(self):
        for n in ("pipedrive", "zoho", "salesforce", "gohighlevel", "notion"):
            a = load_adapter(n)
            with self.assertRaises(NotImplementedConnector) as cm:
                a.list("contacts")
            self.assertIn("TODO", str(cm.exception))

    def test_unknown(self):
        with self.assertRaises(ConnectorError):
            load_adapter("nope")


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.srv = fakes.FakeHubSpot()
        self.addCleanup(self.srv.stop)
        self.f = free()
        self.h = HubSpotAdapter(token=fakes.TOKEN, base_url=self.srv.url, min_interval=0,
                                sleep=NOSLEEP)
        self.state = os.path.join(tempfile.mkdtemp(), "state.json")

    def run_sync(self, apply=True):
        return sync.sync(self.f, self.h, state_path=self.state, apply=apply)

    def test_dry_run_writes_nothing(self):
        self.f.create("contacts", {"name": "Ann", "email": "ann@x.example"})
        self.srv.clock = "2026-02-01T00:00:00Z"
        res = self.run_sync(apply=False)
        self.assertTrue(res["dry_run"])
        self.assertEqual(res["summary"]["create_b"], 1)
        self.assertEqual(self.srv.objs.get("contacts", {}), {})
        self.assertFalse(os.path.exists(self.state))

    def test_both_directions_and_idempotent(self):
        co = self.f.create("companies", {"name": "Acme", "domain": "acme.example"})
        self.f.create("contacts", {"name": "Ann Lee", "email": "ann@acme.example",
                                   "company_id": co["id"]})
        self.h.create("contacts", {"name": "Bob Ray", "email": "bob@x.example"})
        res = self.run_sync()
        self.assertEqual(res["errors"], [])
        self.assertEqual({r["email"] for r in self.f.list("contacts")},
                         {"ann@acme.example", "bob@x.example"})
        hs_co = self.h.find_company(domain="acme.example")[0]
        hs_ann = self.h.find_contact(email="ann@acme.example")[0]
        self.assertEqual(hs_ann["company_id"], hs_co["id"])         # reference translated
        again = self.run_sync()
        self.assertEqual(again["actions"], [])                      # nothing left to do

    def test_one_sided_change_wins_even_if_older_clock(self):
        self.f.create("contacts", {"name": "Ann", "email": "ann@x.example", "title": "A"})
        self.run_sync()
        pid = self.h.find_contact(email="ann@x.example")[0]["id"]
        self.srv.clock = "1999-01-01T00:00:00Z"                      # remote clock is "old"
        self.h.update("contacts", pid, {"title": "B"})
        res = self.run_sync()
        self.assertEqual([x["action"] for x in res["actions"]], ["update_a"])
        self.assertFalse(res["actions"][0]["conflict"])
        self.assertEqual(self.f.find("contacts", email="ann@x.example")[0]["title"], "B")

    def test_conflict_last_write_wins(self):
        self.f.create("contacts", {"name": "Ann", "email": "ann@x.example", "title": "A"})
        self.run_sync()
        fid = self.f.find("contacts", email="ann@x.example")[0]["id"]
        pid = self.h.find_contact(email="ann@x.example")[0]["id"]
        # both change; remote is newer
        self.f.update("contacts", fid, {"title": "local", "updated_at": "2026-03-01T00:00:00+00:00"})
        self.srv.clock = "2026-03-02T00:00:00Z"
        self.h.update("contacts", pid, {"title": "remote"})
        res = self.run_sync()
        self.assertTrue(res["actions"][0]["conflict"])
        self.assertEqual(res["actions"][0]["winner"], "b")
        self.assertEqual(self.f.find("contacts", email="ann@x.example")[0]["title"], "remote")
        # both change again; local is newer
        self.f.update("contacts", fid, {"title": "local2", "updated_at": "2030-01-01T00:00:00+00:00"})
        self.srv.clock = "2026-04-01T00:00:00Z"
        self.h.update("contacts", pid, {"title": "remote2"})
        res = self.run_sync()
        self.assertEqual(res["actions"][0]["winner"], "a")
        self.assertEqual(self.h.find_contact(email="ann@x.example")[0]["title"], "local2")

    def test_deals_stage_amount_roundtrip_and_no_deletes(self):
        self.f.create("deals", {"title": "Pilot", "stage": "proposal", "amount": "500"})
        self.run_sync()
        d = self.h.find_deal(title="Pilot")[0]
        self.assertEqual((d["stage"], str(d["amount"])), ("proposal", "500"))
        self.assertEqual(self.run_sync()["actions"], [])
        # delete locally: it comes back, the remote is never deleted
        self.f.crm.store.delete("deals", self.f.list("deals")[0]["id"])
        res = self.run_sync()
        self.assertEqual([x["action"] for x in res["actions"]], ["create_a"])
        self.assertEqual(len(self.f.list("deals")), 1)

    def test_error_in_one_record_does_not_stop_others(self):
        self.h.create("deals", {"title": "Weird", "stage": "stage-not-in-free-pipeline"})
        self.h.create("deals", {"title": "Fine", "stage": "proposal"})
        res = self.run_sync()
        self.assertEqual(len(res["errors"]), 1)
        self.assertEqual([d["title"] for d in self.f.list("deals")], ["Fine"])

    def test_cli(self):
        self.f.create("contacts", {"name": "Ann", "email": "ann@x.example"})
        cfgdir = tempfile.mkdtemp()
        cfg = os.path.join(cfgdir, "connectors.json")
        os.environ["HUBSPOT_TOKEN"] = fakes.TOKEN
        self.addCleanup(os.environ.pop, "HUBSPOT_TOKEN", None)
        with open(cfg, "w") as fh:
            json.dump({"hubspot": {"base_url": self.srv.url, "min_interval": 0}}, fh)
        out = io.StringIO()
        code = sync.main(["--b", "hubspot", "--home", str(self.f.home), "--connectors", cfg, "--json"], out)
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out.getvalue())["dry_run"])
        self.assertEqual(self.srv.objs.get("contacts", {}), {})
        out = io.StringIO()
        sync.main(["--b", "hubspot", "--home", str(self.f.home), "--connectors", cfg, "--apply"], out)
        self.assertIn("APPLIED", out.getvalue())
        self.assertEqual(len(self.srv.objs["contacts"]), 1)


class SyncAirtable(unittest.TestCase):
    def test_free_airtable_roundtrip(self):
        srv = fakes.FakeAirtable()
        self.addCleanup(srv.stop)
        at = AirtableAdapter(base_id="appFAKE", token=fakes.TOKEN, base_url=srv.url,
                             min_interval=0, sleep=NOSLEEP)
        f = free()
        co = f.create("companies", {"name": "Acme", "domain": "acme.example"})
        f.create("contacts", {"name": "Ann", "email": "ann@x.example", "company_id": co["id"]})
        at.create("contacts", {"name": "Zed", "email": "zed@x.example"})
        st = os.path.join(tempfile.mkdtemp(), "s.json")
        self.assertEqual(sync.sync(f, at, state_path=st, apply=True)["errors"], [])
        self.assertEqual(len(f.list("contacts")), 2)
        self.assertEqual(len(at.list("contacts")), 2)
        self.assertEqual(sync.sync(f, at, state_path=st, apply=False)["actions"], [])


if __name__ == "__main__":
    unittest.main()
