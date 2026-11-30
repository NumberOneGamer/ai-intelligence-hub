import unittest, json
from helpers import *
from aihbot.content import ContentService
from aihbot.access import AccessPolicy, DevFixtureEntitlements, NoEntitlements, AccessLevel
from aihbot.config import Config, ConfigError
from aihbot.search import SearchService


class Eligibility(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(); self.ids = build_fixture(self.conn); self.cs = ContentService(self.conn)

    def names(self): return [c.name for c in self.cs.eligible_cards()]

    def test_only_approved_verified_tools_are_listed(self):
        self.assertEqual(self.names(), ["Fixture Coder", "Fixture Painter", "Fixture Writer"])

    def test_proposed_disputed_unapproved_illustrative_never_listed(self):
        for hidden in ("Fixture Proposed", "Fixture Disputed", "Fixture Unapproved", "Fixture Illustrative"):
            self.assertNotIn(hidden, self.names())
            self.assertIsNone(self.cs.tool_detail(hidden.lower().replace(" ", "-")))

    def test_expired_claim_removes_tool(self):
        self.conn.execute("UPDATE claim SET expires_at='2020-01-01T00:00:00Z' WHERE tool_id=? AND field_path='description'", (self.ids["writer"],))
        self.assertNotIn("Fixture Writer", self.names())

    def test_unverified_claim_state_is_not_shown(self):
        self.conn.execute("UPDATE claim SET state='EXPIRED' WHERE tool_id=? AND field_path='key_features'", (self.ids["writer"],))
        d = self.cs.tool_detail("fixture-writer")
        self.assertEqual(d.features, [])

    def test_tool_detail_has_no_internal_ids(self):
        d = self.cs.tool_detail("fixture-writer")
        blob = json.dumps(d.__dict__, default=lambda o: o.__dict__)
        for marker in ("TL-0", "SRC-0", "CLM-0"):
            self.assertNotIn(marker, blob)
        self.assertEqual(d.rating["score"], 4.0); self.assertEqual(d.subcategory, "marketing-copy")

    def test_invalid_rating_is_dropped(self):
        rec = json.loads(self.conn.execute("SELECT record_json FROM tool WHERE tool_id=?", (self.ids["writer"],)).fetchone()[0])
        rec["editorial_rating"] = {"score": 9, "rated_at": "x"}
        self.conn.execute("UPDATE tool SET record_json=? WHERE tool_id=?", (json.dumps(rec), self.ids["writer"]))
        self.assertIsNone(self.cs.tool_detail("fixture-writer").rating)

    def test_filters_and_pagination(self):
        self.assertEqual([c.name for c in self.cs.list_tools("free").items], ["Fixture Coder"])
        self.assertEqual([c.name for c in self.cs.list_tools("freemium").items], ["Fixture Writer"])
        self.assertEqual([c.name for c in self.cs.list_tools("oss").items], ["Fixture Painter"])
        self.assertEqual([c.name for c in self.cs.list_tools("featured").items], ["Fixture Writer"])
        self.assertEqual([c.name for c in self.cs.list_tools("all", category="writing").items], ["Fixture Writer"])
        self.assertEqual([c.name for c in self.cs.list_tools("all", category="writing", pricing="oss").items], [])
        self.assertEqual([c.name for c in self.cs.list_tools("all", tag="write-code").items], ["Fixture Coder"])
        small = ContentService(self.conn, page_size=2)
        p1, p2, p9 = small.list_tools("all", 1), small.list_tools("all", 2), small.list_tools("all", 99)
        self.assertEqual((p1.pages, len(p1.items), len(p2.items), p9.page), (2, 2, 1, 2))
        self.assertEqual(self.cs.list_tools("all", 0).page, 1)

    def test_recommendations_use_preferences_only(self):
        self.assertEqual(self.cs.list_tools("recommended").items, [])
        r = self.cs.list_tools("recommended", preferred_categories=["image-generation"])
        self.assertEqual([c.name for c in r.items], ["Fixture Painter"])

    def test_workflows_eligibility(self):
        titles = [w.title for w in self.cs.list_workflows().items]
        self.assertEqual(len(titles), 2)
        self.assertFalse(any("hidden" in t or "draft" in t for t in titles))

    def test_resources_never_include_premium_and_label_kind(self):
        r = self.cs.list_resources().items
        self.assertEqual([x.title for x in r], ["Fixture free learning guide"])

    def test_empty_library(self):
        cs = ContentService(open_db())
        self.assertEqual(cs.count_tools(), 0); self.assertEqual(cs.list_tools("all").items, []); self.assertEqual(cs.list_workflows().items, [])
        self.assertEqual(cs.list_previews().items, []); self.assertEqual(sum(cs.category_counts().values()), 0)


class PremiumAccessEnforcedServerSide(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(); build_fixture(self.conn)

    def test_premium_steps_not_returned_without_entitlement(self):
        cs = ContentService(self.conn)
        v = cs.get_workflow("fixture-premium-flow", 111)
        self.assertFalse(v.full); self.assertEqual(v.steps, []); self.assertEqual(v.step_count, 3)
        self.assertNotIn("PREMIUM-SECRET-STEP", json.dumps(v.__dict__, default=lambda o: o.__dict__))

    def test_invalid_user_ids_never_entitled(self):
        pol = AccessPolicy(DevFixtureEntitlements([111]))
        for bad in (None, 0, -5, True, "111", 1.0):
            self.assertFalse(pol.can_read_full(bad, AccessLevel.PREMIUM), repr(bad))
        self.assertTrue(pol.can_read_full(111, AccessLevel.PREMIUM)); self.assertTrue(pol.can_read_full(None, AccessLevel.PUBLIC))

    def test_dev_fixture_only_for_listed_user(self):
        cs = ContentService(self.conn, AccessPolicy(DevFixtureEntitlements([111])))
        self.assertTrue(cs.get_workflow("fixture-premium-flow", 111).full)
        self.assertFalse(cs.get_workflow("fixture-premium-flow", 112).full)

    def test_production_config_refuses_dev_fixture(self):
        with self.assertRaises(ConfigError): Config.from_env({"AIH_DEV_PREMIUM_USER_IDS": "1"})
        with self.assertRaises(ConfigError): Config.from_env({"AIH_ENV": "production", "AIH_DEV_PREMIUM_USER_IDS": "1"})
        self.assertEqual(Config.from_env({"AIH_ENV": "development", "AIH_DEV_PREMIUM_USER_IDS": "1, 2"}).dev_premium_user_ids, frozenset({1, 2}))
        with self.assertRaises(ConfigError): Config.from_env({"AIH_ENV": "development", "AIH_DEV_PREMIUM_USER_IDS": "x"})


class Search(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(); build_fixture(self.conn); self.s = SearchService(ContentService(self.conn))

    def names(self, q): 
        r = self.s.search(q); return None if r is None else [c.name for c in r.items]

    def test_normalisation_and_case(self):
        self.assertEqual(self.names("FIXTURE writer")[0], "Fixture Writer")
        self.assertEqual(self.names("  fixture   WRITER \t\n")[0], "Fixture Writer")
        self.assertEqual(self.names("ＦＩＸＴＵＲＥ ｗｒｉｔｅｒ")[0], "Fixture Writer")

    def test_partial_match(self):
        self.assertIn("Fixture Painter", self.names("paint"))
        self.assertEqual(self.names("fixture wri")[0], "Fixture Writer")

    def test_relevance_exact_name_first(self):
        self.assertEqual(self.names("fixture coder")[0], "Fixture Coder")

    def test_category_and_use_case_queries(self):
        self.assertEqual(self.names("AI tools for coding")[0], "Fixture Coder")
        self.assertEqual(self.names("image generators")[0], "Fixture Painter")
        self.assertEqual(self.names("write ad copy")[0], "Fixture Writer")

    def test_free_queries_exclude_paid_models(self):
        self.conn.execute("UPDATE tool SET record_json=json_set(record_json,'$.pricing_model','PAID_SUBSCRIPTION') WHERE slug='fixture-writer'")
        self.assertNotIn("Fixture Writer", self.names("free writing tools") or [])

    def test_pricing_class_words(self):
        self.assertEqual(self.names("open source")[0] if self.names("open source") else None, "Fixture Painter")

    def test_unapproved_never_in_results(self):
        for q in ("fixture", "proposed", "disputed", "unapproved", "illustrative", "fixture proposed"):
            res = self.names(q) or []
            for bad in ("Fixture Proposed", "Fixture Disputed", "Fixture Unapproved", "Fixture Illustrative"):
                self.assertNotIn(bad, res)

    def test_empty_short_and_hostile_input(self):
        self.assertIsNone(self.names("")); self.assertIsNone(self.names("a")); self.assertIsNone(self.names(None))
        self.assertEqual(self.names("zzzzqqq"), [])
        for q in ("'; DROP TABLE tool; --", "\" OR 1=1 --", "%' UNION SELECT * FROM claim--", "\x00\x01\x02 fixture", "x" * 5000, "ｆｉｘ" * 100):
            self.names(q)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM tool").fetchone()[0], 7)

    def test_limits(self):
        q, toks, words = self.s.parse("a b c d e f g h i j k l m n o p " * 20)
        self.assertLessEqual(len(q), 80); self.assertLessEqual(len(toks), 8)
