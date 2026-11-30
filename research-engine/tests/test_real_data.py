"""Data validation over the real research output (research-data/research.db built by seed_phase3.py).
Skips with a clear message if the archive is absent (the archive of raw page text is not committed)."""
import unittest, sqlite3, re, json, hashlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from aih import claims
from aih.claims import quote_in_text
ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "research-data" / "research.db"
ARCH = ROOT / "research-data" / "archive"


@unittest.skipUnless(DB.exists() and ARCH.exists(), "research.db or raw archive not present; run research-data/seed_phase3.py")
class RealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = sqlite3.connect(DB); cls.c.row_factory = sqlite3.Row

    def q(self, sql, *a): return self.c.execute(sql, a).fetchall()

    def test_count_and_category_spread(self):
        n = self.q("SELECT count(*) FROM tool")[0][0]; self.assertTrue(10 <= n <= 15, n)
        cats = {r[0] for r in self.q("SELECT primary_category FROM tool")}
        self.assertGreaterEqual(len(cats), 8)
        for need in ("writing", "image-generation", "video-generation", "audio-voice", "coding-development", "research-knowledge", "automation-agents", "productivity"):
            self.assertIn(need, cats)
        self.assertLessEqual(max(r[1] for r in self.q("SELECT primary_category, count(*) FROM tool GROUP BY 1")), 2)

    def test_pricing_model_mix(self):
        models = {r[0] for r in self.q("SELECT json_extract(record_json,'$.pricing_model') FROM tool")}
        self.assertTrue({"FREEMIUM", "OPEN_SOURCE_FREE"} <= models)

    def test_no_claim_is_verified_by_an_ai(self):
        self.assertEqual(self.q("SELECT count(*) FROM claim WHERE state='VERIFIED'")[0][0], 0)  # only a human may set it; none did
        self.assertEqual(self.q("SELECT count(*) FROM claim WHERE verified_by IS NOT NULL")[0][0], 0)

    def test_every_tool_has_official_source_and_timestamp(self):
        for r in self.q("SELECT tool_id FROM tool"):
            s = self.q("SELECT source_type, accessed_at FROM source WHERE tool_id=? AND verification_status='CHECKED'", r[0])
            self.assertTrue(any(x[0].startswith("OFFICIAL_") for x in s), r[0])
            for x in s: self.assertRegex(x[1], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_every_claim_has_evidence_and_quote_is_in_archived_text(self):
        for cl in self.q("SELECT claim_id,state,source_id FROM claim"):
            ev = self.q("SELECT e.excerpt, s.content_text, s.content_hash FROM claim_evidence ce JOIN evidence e USING(evidence_id) JOIN source s ON s.source_id=e.source_id WHERE ce.claim_id=?", cl["claim_id"])
            if cl["state"] == "UNKNOWN": continue
            self.assertTrue(ev, cl["claim_id"])
            for e in ev: self.assertTrue(quote_in_text(e["excerpt"], e["content_text"]), cl["claim_id"])

    def test_archived_files_match_source_hashes(self):
        for s in self.q("SELECT source_id, content_hash, content_text FROM source"):
            self.assertEqual(s["content_hash"], "sha256:" + hashlib.sha256(s["content_text"].encode()).hexdigest())

    def test_pricing_claims_use_official_pricing_and_numbers_are_in_the_evidence(self):
        for cl in self.q("SELECT c.claim_id, c.field_path, c.statement, c.state, s.source_type FROM claim c JOIN source s USING(source_id)"):
            if cl["field_path"].startswith(("pricing_details.", "free_plan_available")) and cl["field_path"] != "pricing_details.retrieved":
                self.assertEqual(cl["source_type"], "OFFICIAL_PRICING", cl["claim_id"])
            if cl["state"] in ("UNKNOWN",) or cl["field_path"] in ("pricing_details.retrieved",): continue
            quotes = " ".join(r[0] for r in self.q("SELECT e.excerpt FROM claim_evidence ce JOIN evidence e USING(evidence_id) WHERE ce.claim_id=?", cl["claim_id"]))
            for num in re.findall(r"\$\s?\d[\d.,]*|\d[\d.,]*\s?EUR|US\$\d+", cl["statement"]):
                digits = re.sub(r"[^\d.]", "", num).rstrip(".")
                self.assertIn(digits, re.sub(r"[^\d.]", " ", quotes).split() + [re.sub(r"[^\d.]", "", quotes)], f"{cl['claim_id']}: {num} not in evidence")

    def test_unknowns_are_not_turned_into_facts(self):
        for r in self.q("SELECT value_json FROM claim WHERE state='UNKNOWN'"): self.assertEqual(json.loads(r[0])["value"], "UNKNOWN")

    def test_conflicting_tool_is_flagged(self):
        r = self.q("SELECT verification_status FROM tool WHERE slug='cursor'")[0][0]; self.assertEqual(r, "DISPUTED")

    def test_statuses_valid_and_nothing_beyond_research(self):
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT editorial_status FROM tool")}, {"RESEARCHING"})
        for r in self.q("SELECT verification_status FROM tool"): self.assertIn(r[0], {"UNVERIFIED", "PARTIALLY_VERIFIED", "VERIFIED", "EXPIRED", "DISPUTED"})

    def test_open_source_records_have_licence_evidence(self):
        for r in self.q("SELECT tool_id, record_json FROM tool"):
            rec = json.loads(r["record_json"])
            if rec.get("open_source_status") == "OPEN_SOURCE":
                self.assertTrue(self.q("SELECT 1 FROM claim WHERE tool_id=? AND field_path='licence_spdx'", r["tool_id"]), r["tool_id"])
        n8n = json.loads(self.q("SELECT record_json FROM tool WHERE slug='n8n'")[0][0]); self.assertEqual(n8n["open_source_status"], "SOURCE_AVAILABLE")

    def test_no_secrets_in_data(self):
        blob = json.dumps([tuple(r) for r in self.q("SELECT detail_json FROM audit_event")] + [tuple(r) for r in self.q("SELECT detail_json FROM research_log")])
        self.assertNotRegex(blob, r"sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{20,}|github_pat_")

    def test_audit_trail_exists(self):
        self.assertGreater(self.q("SELECT count(*) FROM audit_event")[0][0], 50)


if __name__ == "__main__":
    unittest.main()
