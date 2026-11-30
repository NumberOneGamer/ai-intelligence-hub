import unittest, sqlite3, json
from helpers import *
from aih.db import ValidationError
from aih import claims, sources


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.c = connect(); self.tid = make_tool(self.c); self.sid = make_source(self.c, self.tid)

    def propose(self, **kw):
        a = dict(tool_id=self.tid, field_path="pricing_details.pro", statement="The Pro plan is listed at $20/month.", value={"price": "20", "currency": "USD", "period": "MONTH"},
                 source_id=self.sid, quotes=["Pro\n$20/month"])
        a.update(kw); return claims.propose_claim(self.c, **a)

    def test_propose_requires_verbatim_quote(self):
        with self.assertRaises(ValidationError): self.propose(quotes=["Pro is $25/month"])
        cid = self.propose(); self.assertEqual(self.c.execute("SELECT state FROM claim WHERE claim_id=?", (cid,)).fetchone()[0], "PROPOSED")

    def test_wrong_source_type_for_field(self):
        legal = make_source(self.c, self.tid, "https://demotool.dev/privacy", "OFFICIAL_WEBSITE", "marketing says $20/month")
        with self.assertRaises(ValidationError): self.propose(source_id=legal, quotes=["$20/month"])

    def test_pricing_cannot_come_from_review(self):
        r = sources.add_source(self.c, self.tid, "https://blog.example/review", "INDEPENDENT_REVIEW", "Blog", content_text="It costs $20/month")
        with self.assertRaises(ValidationError): self.propose(source_id=r, quotes=["$20/month"])

    def test_ai_note_cannot_be_source(self):
        with self.assertRaises(ValidationError): sources.add_source(self.c, self.tid, "https://demotool.dev/x", "AI_GENERATED_NOTE", "AI", content_text="x")

    def test_official_domain_must_match(self):
        with self.assertRaises(ValidationError): sources.add_source(self.c, self.tid, "https://evil.example/pricing", "OFFICIAL_PRICING", "Demo Inc", content_text="$1")

    def test_shared_host_needs_declared_namespace(self):
        from aih.db import update_tool_record
        with self.assertRaises(ValidationError): sources.add_source(self.c, self.tid, "https://github.com/someone-else/demotool", "OFFICIAL_LEGAL", "Demo Inc", content_text="MIT")
        update_tool_record(self.c, self.tid, {"official_repo_prefixes": ["github.com/demo-inc/"]})
        sources.add_source(self.c, self.tid, "https://github.com/demo-inc/demotool", "OFFICIAL_LEGAL", "Demo Inc", content_text="MIT")
        with self.assertRaises(ValidationError): sources.add_source(self.c, self.tid, "https://github.com/demo-inc-fake/x", "OFFICIAL_LEGAL", "Demo Inc", content_text="MIT")

    def test_ai_cannot_verify(self):
        cid = self.propose()
        for who in ["AI_ASSISTANT", "AI", "human:AI", "editor-1", ""]:
            with self.assertRaises(ValidationError, msg=who): claims.verify_claim(self.c, cid, who, True)

    def test_verify_needs_attestation(self):
        cid = self.propose()
        with self.assertRaises(ValidationError): claims.verify_claim(self.c, cid, "human:sief", False)

    def test_db_blocks_ai_verified_even_by_direct_sql(self):
        cid = self.propose()
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.execute("UPDATE claim SET state='VERIFIED', verified_by='AI_ASSISTANT', verified_at='2026-01-01T00:00:00Z', expires_at='2026-02-01T00:00:00Z' WHERE claim_id=?", (cid,))

    def test_db_blocks_verified_without_evidence(self):
        cid = self.propose(); self.c.execute("DELETE FROM claim_evidence WHERE claim_id=?", (cid,))
        with self.assertRaises(sqlite3.DatabaseError):
            self.c.execute("UPDATE claim SET state='VERIFIED', verified_by='human:x', verified_at='2026-01-01T00:00:00Z', expires_at='2026-02-01T00:00:00Z' WHERE claim_id=?", (cid,))

    def test_verify_sets_expiry_by_volatility(self):
        cid = self.propose(); claims.verify_claim(self.c, cid, "human:sief", True)
        r = self.c.execute("SELECT state,verified_by,verified_at,expires_at FROM claim WHERE claim_id=?", (cid,)).fetchone()
        self.assertEqual(r["state"], "VERIFIED")
        import datetime as dt
        d = dt.datetime.fromisoformat(r["expires_at"][:-1]) - dt.datetime.fromisoformat(r["verified_at"][:-1]); self.assertEqual(d.days, 30)  # V1 pricing

    def test_invalid_transitions(self):
        cid = self.propose(); claims.verify_claim(self.c, cid, "human:sief", True)
        with self.assertRaises(ValidationError): claims._transition(self.c, cid, "PROPOSED", "x")
        with self.assertRaises(ValidationError): claims._transition(self.c, cid, "UNKNOWN", "x")

    def test_new_verified_supersedes_old_and_keeps_history(self):
        a = self.propose(); claims.verify_claim(self.c, a, "human:sief", True)
        b = self.propose(statement="The Pro plan is listed at $20/month (re-check).", quotes=["$20/month"])
        claims.verify_claim(self.c, b, "human:sief", True)
        states = dict(self.c.execute("SELECT claim_id,state FROM claim").fetchall())
        self.assertEqual((states[a], states[b]), ("SUPERSEDED", "VERIFIED"))
        self.assertEqual(self.c.execute("SELECT count(*) FROM verification_event WHERE claim_id=?", (a,)).fetchone()[0], 3)

    def test_one_verified_index_enforced(self):
        a = self.propose(); b = self.propose(statement="Second statement for the same field.", quotes=["$0/month"])
        claims.verify_claim(self.c, a, "human:sief", True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.execute("UPDATE claim SET state='VERIFIED', verified_by='human:x', verified_at='2026-01-01T00:00:00Z', expires_at='2026-02-01T00:00:00Z' WHERE claim_id=?", (b,))

    def test_corroboration_two_sources_one_claim(self):  # ADR 0007 / risk R-6
        cid = self.propose()
        s2 = sources.add_source(self.c, self.tid, "https://demotool.dev/docs/plans", "OFFICIAL_DOCS", "Demo Inc", content_text="The Pro plan costs $20/month.")
        claims.add_corroboration(self.c, cid, s2, "Pro plan costs $20/month")
        self.assertEqual(self.c.execute("SELECT count(DISTINCT s.source_id) FROM claim_evidence ce JOIN evidence e USING(evidence_id) JOIN source s USING(source_id) WHERE ce.claim_id=?", (cid,)).fetchone()[0], 2)
        claims.verify_claim(self.c, cid, "human:sief", True)

    def test_one_source_supports_many_claims(self):
        a = self.propose(); b = self.propose(field_path="free_plan_available", statement="A Free plan at $0/month is listed.", value="true", quotes=["$0/month"])
        self.assertEqual(self.c.execute("SELECT count(DISTINCT claim_id) FROM claim WHERE source_id=?", (self.sid,)).fetchone()[0], 2)

    def test_contradicting_evidence_blocks_verification_and_disputes(self):
        cid = self.propose()
        s2 = sources.add_source(self.c, self.tid, "https://demotool.dev/docs/p2", "OFFICIAL_DOCS", "Demo Inc", content_text="Pro costs $25/month")
        claims.add_corroboration(self.c, cid, s2, "Pro costs $25/month", role="CONTRADICTING")
        self.assertEqual(self.c.execute("SELECT state FROM claim WHERE claim_id=?", (cid,)).fetchone()[0], "DISPUTED")
        self.assertEqual(claims.derive_tool_status(self.c, self.tid), "DISPUTED")
        with self.assertRaises(ValidationError): claims.verify_claim(self.c, cid, "human:sief", True)

    def test_expiry_sweep(self):
        cid = self.propose(); claims.verify_claim(self.c, cid, "human:sief", True)
        self.assertEqual(claims.expire_due(self.c, "2999-01-01T00:00:00Z"), [cid])
        self.assertEqual(self.c.execute("SELECT verification_status FROM tool WHERE tool_id=?", (self.tid,)).fetchone()[0], "EXPIRED")

    def test_tool_status_derivation(self):
        self.assertEqual(claims.derive_tool_status(self.c, self.tid), "UNVERIFIED")
        cid = self.propose(); self.assertEqual(claims.derive_tool_status(self.c, self.tid), "UNVERIFIED")
        claims.verify_claim(self.c, cid, "human:sief", True)
        self.assertEqual(claims.derive_tool_status(self.c, self.tid), "PARTIALLY_VERIFIED")

    def test_unknown_claim(self):
        cid = claims.record_unknown(self.c, self.tid, "privacy_notes", "Pricing page does not state data handling.", self.sid)
        self.assertEqual(self.c.execute("SELECT state FROM claim WHERE claim_id=?", (cid,)).fetchone()[0], "UNKNOWN")

    def test_source_immutable_and_failed_source_unusable(self):
        with self.assertRaises(sqlite3.DatabaseError): self.c.execute("UPDATE source SET url='https://demotool.dev/other' WHERE source_id=?", (self.sid,))
        self.c.execute("UPDATE source SET verification_status='BROKEN' WHERE source_id=?", (self.sid,))
        with self.assertRaises(ValidationError): self.propose()

    def test_append_only_tables(self):
        cid = self.propose()
        with self.assertRaises(sqlite3.DatabaseError): self.c.execute("DELETE FROM verification_event")
        with self.assertRaises(sqlite3.DatabaseError): self.c.execute("UPDATE audit_event SET actor='x'")

    def test_confidence_is_transparent_and_conservative(self):
        r = claims.research_confidence(self.c, self.tid); self.assertEqual(r["label"], "LOW"); self.assertIn("missing_required_fields", r)
        self.propose(); r = claims.research_confidence(self.c, self.tid)
        self.assertEqual(r["label"], "LOW"); self.assertIn("api_availability", r["missing_required_fields"])

    def test_tool_validation(self):
        for bad in [{"name": "", "official_website_url": "http://x", "primary_category": "nope", "product_type": "X"},
                    {"name": "A", "official_website_url": "https://a.dev", "primary_category": "writing", "product_type": "WEB_APP", "free_plan_available": None},
                    {"name": "A", "official_website_url": "https://a.dev", "primary_category": "writing", "product_type": "WEB_APP", "open_source_status": "OPEN_SOURCE"}]:
            with self.assertRaises(ValidationError): add_tool(self.c, bad)

    def test_record_update_keeps_history_and_version(self):
        update_tool_record = __import__("aih.db", fromlist=["x"]).update_tool_record
        update_tool_record(self.c, self.tid, {"api_availability": "PUBLIC_API"})
        self.assertEqual(self.c.execute("SELECT record_version FROM tool").fetchone()[0], 2)
        d = json.loads(self.c.execute("SELECT detail_json FROM audit_event WHERE action='tool.update'").fetchone()[0])
        self.assertEqual(d["previous"]["api_availability"], "UNKNOWN")

    def test_transaction_rollback(self):
        try:
            with self.c:
                self.propose(statement="Rolled back statement here.")
                raise RuntimeError("boom")
        except RuntimeError: pass
        self.assertEqual(self.c.execute("SELECT count(*) FROM claim WHERE statement LIKE 'Rolled back%'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
