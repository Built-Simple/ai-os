import csv, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crm


def make(storage, custom=None):
    home = tempfile.mkdtemp()
    cfg = {"storage": storage, "custom_fields": custom or {}}
    with open(os.path.join(home, "crm.config.json"), "w") as f:
        json.dump(cfg, f)
    return home


def cli(home, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = crm.main(["--home", home, "--json"] + list(argv), out, err)
    text = out.getvalue() or err.getvalue()
    return code, (json.loads(text) if text.strip().startswith(("{", "[")) else text)


class Both:
    storage = None

    def setUp(self):
        self.home = make(self.storage, {"contacts": {"lead_score": "integer"}})

    def ok(self, *argv):
        code, data = cli(self.home, *argv)
        self.assertEqual(code, 0, data)
        return data

    def test_add_find_update_custom_field(self):
        c = self.ok("add", "contact", "--set", "name=Ann Example", "--set",
                    "email=ann@example.com", "--set", "lead_score=7")
        self.assertEqual(c["status"], "new")
        self.assertEqual(len(self.ok("find", "contacts", "ann")), 1)
        self.ok("update", "contacts", "ann@example.com", "--set", "title=CEO")
        got = self.ok("find", "contacts", "--where", "title=ceo")
        self.assertEqual(got[0]["id"], c["id"])
        self.assertEqual(str(got[0]["lead_score"]), "7")

    def test_unknown_field_then_field_add(self):
        code, msg = cli(self.home, "add", "contact", "--set", "name=A", "--set", "region=west")
        self.assertEqual(code, 2)
        self.assertIn("field-add", msg["error"])
        self.ok("field-add", "contacts", "region")
        c = self.ok("add", "contact", "--set", "name=A", "--set", "region=west")
        self.assertEqual(c["region"], "west")

    def test_duplicate_refused_and_upsert(self):
        self.ok("add", "contact", "--set", "email=a@example.com")
        code, _ = cli(self.home, "add", "contact", "--set", "email=A@example.com")
        self.assertEqual(code, 3)
        c = self.ok("add", "contact", "--set", "email=a@example.com", "--set", "name=Z", "--upsert")
        self.assertEqual(c["name"], "Z")
        self.assertEqual(len(self.ok("find", "contacts")), 1)

    def test_pipeline_stages_configurable(self):
        d = self.ok("add", "deal", "--set", "title=D1", "--set", "amount=100")
        self.assertEqual((d["stage"], d["status"]), ("lead", "open"))
        self.ok("add", "deal", "--set", "title=D2", "--set", "amount=50.5", "--set", "stage=proposal")
        self.ok("update", "deals", d["id"], "--set", "stage=won")
        pipe = {r["stage"]: r for r in self.ok("pipeline")}
        self.assertEqual(pipe["won"]["count"], 1)
        self.assertEqual(pipe["proposal"]["amount"], 50.5)
        self.assertEqual(self.ok("find", "deals", "--where", "status=won")[0]["title"], "D1")
        code, _ = cli(self.home, "update", "deals", d["id"], "--set", "stage=nonsense")
        self.assertEqual(code, 2)

    def test_outcomes_feedback_and_do_not_contact(self):
        self.ok("add", "contact", "--set", "email=b@example.com")
        self.ok("add", "contact", "--set", "email=r@example.com")
        a1 = self.ok("log-activity", "--kind", "email", "--contact", "b@example.com",
                     "--outcome", "sent", "--campaign", "c1")
        self.ok("log-activity", "--kind", "email", "--contact", "r@example.com",
                "--outcome", "replied", "--campaign", "c1")
        self.ok("log-activity", "--kind", "email", "--contact", "r@example.com", "--campaign", "c1")
        self.ok("outcome", a1["id"], "bounced")
        self.assertEqual(self.ok("find", "contacts", "--where", "email=b@example.com")[0]["status"],
                         "do_not_contact")
        rep = self.ok("outcomes", "--campaign", "c1")
        self.assertEqual(rep["by_outcome"], {"bounced": 1, "replied": 1})
        self.assertEqual(rep["pending_outcome"], 1)
        self.assertEqual(rep["rates"]["replied"], 0.5)
        self.assertIn("c1", self.ok("outcomes")["campaigns"])
        code, _ = cli(self.home, "log-activity", "--kind", "email", "--outcome", "bogus")
        self.assertEqual(code, 2)

    def test_won_outcome_closes_deal(self):
        self.ok("add", "contact", "--set", "email=w@example.com")
        d = self.ok("add", "deal", "--set", "title=Big", "--set", "contact_id=" +
                    self.ok("find", "contacts")[0]["id"])
        self.ok("log-activity", "--kind", "meeting", "--deal", "Big", "--outcome", "won")
        self.assertEqual(self.ok("find", "deals")[0]["status"], "won")

    def test_list_due(self):
        self.ok("add", "task", "--set", "title=old", "--set", "due_date=2000-01-01")
        self.ok("add", "task", "--set", "title=far", "--set", "due_date=2999-01-01")
        t = self.ok("add", "task", "--set", "title=done", "--set", "due_date=2000-01-01")
        self.ok("update", "tasks", t["id"], "--set", "done=1")
        due = self.ok("list-due")
        self.assertEqual([x["title"] for x in due["tasks"]], ["old"])

    def test_csv_roundtrip_and_import_mapping(self):
        src = os.path.join(self.home, "in.csv")
        with open(src, "w", newline="") as f:
            f.write("Full Name,Email,Lead Score,Weird Col\nAnn,ann@example.com,3,x\n"
                    "Bob,bob@example.com,4,y\n,,,\n")
        r = self.ok("import-csv", "contacts", src, "--map", "Full Name=name")
        self.assertEqual((r["created"], r["skipped"]), (2, 1))
        self.assertEqual(r["ignored_columns"], ["Weird Col"])
        r = self.ok("import-csv", "contacts", src, "--map", "Full Name=name", "--add-unknown")
        self.assertEqual((r["created"], r["updated"]), (0, 2))
        self.assertEqual(self.ok("find", "contacts", "--where", "weird_col=x")[0]["name"], "Ann")
        out = os.path.join(self.home, "out.csv")
        self.ok("export-csv", "contacts", out)
        with open(out, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r["email"] for r in rows}, {"ann@example.com", "bob@example.com"})
        self.assertIn("weird_col", rows[0])

    def test_dedupe_merge_repoints(self):
        c1 = self.ok("add", "contact", "--set", "email=d@example.com")
        # sneak a duplicate in via import-style insert (different case, bypassing add's guard)
        k = crm.Crm(self.home, crm.load_config(self.home))
        row = {c: "" for c in k.cols("contacts")}
        row.update(id="dupe00000001", email="D@example.com", name="Dee", created_at="9999",
                   updated_at="9999")
        k.store.insert("contacts", row)
        k.close()
        self.ok("log-activity", "--kind", "note", "--contact", "dupe00000001", "--subject", "hi")
        self.assertEqual(self.ok("dedupe", "contacts")["groups"][0][0], c1["id"])
        self.assertEqual(self.ok("dedupe", "contacts", "--merge")["merged"], 1)
        cs = self.ok("find", "contacts")
        self.assertEqual((len(cs), cs[0]["name"]), (1, "Dee"))
        self.assertEqual(self.ok("find", "activities")[0]["contact_id"], c1["id"])

    def test_tags_and_backup(self):
        c = self.ok("add", "contact", "--set", "email=t@example.com")
        self.ok("tag", "contacts", c["id"], "founding")
        self.ok("tag", "contacts", c["id"], "founding")
        self.assertEqual(len(self.ok("find", "tags")), 1)
        self.assertEqual(len(self.ok("find", "contacts", "--tag", "Founding")), 1)
        b = self.ok("backup", os.path.join(self.home, "bk"))
        self.assertTrue(os.path.exists(b["data"]))


class Sqlite(Both, unittest.TestCase):
    storage = "sqlite"

    def test_data_file_location(self):
        self.ok("add", "contact", "--set", "email=x@example.com")
        self.assertTrue(os.path.exists(os.path.join(self.home, "crm.sqlite")))


class Csv(Both, unittest.TestCase):
    storage = "csv"

    def test_spreadsheet_edits_survive(self):
        self.ok("add", "contact", "--set", "email=x@example.com")
        p = os.path.join(self.home, "sheets", "contacts.csv")
        with open(p, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        rows[0].append("my_column")
        rows[1].append("kept")
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rows)
        self.ok("update", "contacts", "x@example.com", "--set", "name=X")
        got = self.ok("find", "contacts")[0]
        self.assertEqual((got["name"], got["my_column"]), ("X", "kept"))


class Misc(unittest.TestCase):
    def test_init_and_human_output(self):
        home = tempfile.mkdtemp()
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(crm.main(["--home", home, "init"], out, err), 0)
        self.assertTrue(os.path.exists(os.path.join(home, "crm.config.json")))
        crm.main(["--home", home, "add", "contact", "--set", "name=Q"], out, err)
        out2 = io.StringIO()
        crm.main(["--home", home, "find", "contacts"], out2, err)
        self.assertIn("name=Q", out2.getvalue())

    def test_bad_custom_field_name(self):
        with self.assertRaises(crm.CrmError):
            crm.norm_custom({"contacts": ["Bad Name"]})
        with self.assertRaises(crm.CrmError):
            crm.norm_custom({"contacts": ["email"]})


if __name__ == "__main__":
    unittest.main()
