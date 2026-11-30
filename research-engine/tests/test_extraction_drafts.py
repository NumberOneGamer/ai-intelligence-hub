import unittest, json, urllib.error
from helpers import *
from aih.db import ValidationError, now
from aih import claims, extraction, drafts
from aih.llm import *


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.c = connect(); self.tid = make_tool(self.c); self.sid = make_source(self.c, self.tid)
        self.sess = self.c.execute("INSERT INTO research_session(tool_id,started_at,status,operator,mode) VALUES(?,?,?,?,?)", (self.tid, now(), "OPEN", "t", "AI_ASSISTED")).lastrowid

    def good(self):
        return {"claims": [{"field_path": "pricing_details.pro", "statement": "Pro plan is $20/month.", "value": {"p": 20}, "quote": "Pro\n$20/month"}]}

    def test_ai_output_becomes_proposed_only(self):
        r = extraction.run_ai_extraction(self.c, self.sess, self.sid, MockProvider([self.good()]))
        self.assertTrue(r["ok"]); st = self.c.execute("SELECT state,proposed_by FROM claim WHERE claim_id=?", (r["proposed"][0],)).fetchone()
        self.assertEqual((st[0], st[1]), ("PROPOSED", "AI_ASSISTANT"))

    def test_hallucinated_quote_rejected(self):
        bad = {"claims": [{"field_path": "pricing_details.pro", "statement": "Pro plan is $99/month.", "value": 99, "quote": "Pro costs $99/month"}]}
        r = extraction.run_ai_extraction(self.c, self.sess, self.sid, MockProvider([bad]))
        self.assertFalse(r["ok"]); self.assertEqual(r["proposed"], []); self.assertEqual(self.c.execute("SELECT count(*) FROM claim").fetchone()[0], 0)

    def test_fabricated_url_in_value_rejected(self):
        bad = {"claims": [{"field_path": "pricing_details.pro", "statement": "Pro plan is $20/month.", "value": {"url": "https://fake.example/p"}, "quote": "$20/month"}]}
        self.assertFalse(extraction.run_ai_extraction(self.c, self.sess, self.sid, MockProvider([bad]))["ok"])

    def test_malformed_outputs(self):
        for bad in [{}, {"claims": "x"}, {"claims": [1]}, {"claims": [{"field_path": "nonsense", "statement": "x" * 20, "quote": "$20/month"}]},
                    {"claims": [{"field_path": "pricing_details", "statement": "short", "quote": "$20/month"}]}]:
            r = extraction.run_ai_extraction(self.c, self.sess, self.sid, MockProvider([bad])); self.assertFalse(r["ok"]); self.assertEqual(r["proposed"], [])

    def test_provider_failure_is_logged_not_raised(self):
        r = extraction.run_ai_extraction(self.c, self.sess, self.sid, MockProvider([ProviderError("down")]))
        self.assertFalse(r["ok"]); self.assertEqual(self.c.execute("SELECT valid FROM extraction_result").fetchone()[0], 0)
        self.assertEqual(self.c.execute("SELECT count(*) FROM research_log WHERE event='llm.failed'").fetchone()[0], 1)

    def test_no_provider_configured_and_manual_path_works(self):
        r = extraction.run_ai_extraction(self.c, self.sess, self.sid, NullProvider()); self.assertFalse(r["ok"])
        ids = extraction.import_manual_extraction(self.c, self.sess, self.sid, [
            {"field_path": "pricing_details.free", "statement": "A Free plan at $0/month is listed.", "value": {}, "quotes": ["$0/month"]},
            {"field_path": "privacy_notes", "statement": "Pricing page does not describe data handling.", "unknown": True}])
        self.assertEqual(len(ids), 2)

    def test_provider_env_and_spending_cap(self):
        with self.assertRaises(ProviderError): OpenAICompatibleProvider(env={})
        env = {"AIH_LLM_BASE_URL": "https://llm.example/v1", "AIH_LLM_API_KEY": "sk-test", "AIH_LLM_MODEL": "m"}
        with self.assertRaises(ProviderError): OpenAICompatibleProvider(env=env)  # no spending cap set
        env["AIH_LLM_MAX_USD"] = "0.5"; env["AIH_LLM_PRICE_IN_PER_MTOK"] = "1"; env["AIH_LLM_PRICE_OUT_PER_MTOK"] = "2"
        calls = []
        def tr(url, payload, headers, timeout):
            calls.append(url); return {"choices": [{"message": {"content": json.dumps({"claims": []})}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}
        p = OpenAICompatibleProvider(env=env, transport=tr); obj, u = p.complete_json("s", "u", {})
        self.assertAlmostEqual(u["cost_usd"], 0.0012); p.spent = 0.5
        with self.assertRaises(ProviderError): p.complete_json("s", "u", {})
        with self.assertRaises(ProviderError): OpenAICompatibleProvider(env={**env, "AIH_LLM_BASE_URL": "http://llm.example"})

    def test_provider_retries_then_fails_without_leaking_key(self):
        env = {"AIH_LLM_BASE_URL": "https://llm.example/v1", "AIH_LLM_API_KEY": "sk-SECRET", "AIH_LLM_MODEL": "m", "AIH_LLM_MAX_USD": "1"}
        n = []
        def tr(*a): n.append(1); raise urllib.error.URLError("sk-SECRET timeout")
        p = OpenAICompatibleProvider(env=env, transport=tr)
        with self.assertRaises(ProviderError) as cm: p.complete_json("s", "u", {})
        self.assertEqual(len(n), 3); self.assertNotIn("sk-SECRET", str(cm.exception))

    def test_logs_drop_credentials(self):
        from aih.db import log
        log(self.c, "INFO", "x", api_key="sk-1", ok=1)
        self.assertNotIn("sk-1", self.c.execute("SELECT detail_json FROM research_log").fetchone()[0])


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.c = connect(); self.tid = make_tool(self.c); self.sid = make_source(self.c, self.tid)
        claims.propose_claim(self.c, self.tid, "pricing_details.pro", "The Pro plan is listed at $20/month.", {}, self.sid, ["$20/month"])

    def test_all_nine_templates_follow_structure_and_stay_unpublished(self):
        t2 = make_tool(self.c, "Second", "https://second.dev")
        for tpl in drafts.TEMPLATES:
            did, text, missing = drafts.build(self.c, tpl, [self.tid, t2] if tpl == "TOOL_COMPARISON" else [self.tid])
            self.assertEqual(drafts.validate_draft(tpl, text), [], tpl)
            self.assertIn("DRAFT. Not approved", text)
            self.assertEqual(self.c.execute("SELECT status FROM draft_version WHERE draft_id=?", (did,)).fetchone()[0], "DRAFT_UNPUBLISHED")

    def test_claims_state_and_missing_facts_visible(self):
        did, text, missing = drafts.build(self.c, "TOOL_DISCOVERY", [self.tid])
        self.assertIn("PROPOSED", text); self.assertIn("MISSING", text); self.assertIn("description", missing)
        self.assertEqual(self.c.execute("SELECT claim_state_at_draft FROM draft_claim_use WHERE draft_id=?", (did,)).fetchone()[0], "PROPOSED")

    def test_no_invented_price(self):
        t2 = make_tool(self.c, "NoClaims", "https://noclaims.dev")
        _, text, _ = drafts.build(self.c, "TOOL_DISCOVERY", [t2]); self.assertNotIn("$", text)

    def test_versions_increment_and_status_cannot_be_approved(self):
        a, *_ = drafts.build(self.c, "TOOL_DISCOVERY", [self.tid]); b, *_ = drafts.build(self.c, "TOOL_DISCOVERY", [self.tid])
        self.assertEqual(self.c.execute("SELECT version FROM draft_version ORDER BY draft_id").fetchall()[1][0], 2)
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError): self.c.execute("UPDATE draft_version SET status='APPROVED'")

    def test_comparison_needs_two_tools(self):
        with self.assertRaises(ValidationError): drafts.build(self.c, "TOOL_COMPARISON", [self.tid])


if __name__ == "__main__":
    unittest.main()
