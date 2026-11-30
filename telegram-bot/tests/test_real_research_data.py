"""Integration with the REAL Phase 3 research records (the committed JSON exports of the 13 tools). The exports are loaded into a
temporary database with the engine schema; the bot's content service must treat them exactly as the publication rules say:
zero VERIFIED claims means zero public tools."""
import unittest, json, pathlib
from helpers import *
from aihbot.content import ContentService
from aihbot.search import SearchService

TOOLS = pathlib.Path(__file__).resolve().parents[2] / "research-engine" / "research-data" / "tools"


def load_exports(conn):
    n_claims = 0
    for f in sorted(TOOLS.glob("*.json")):
        d = json.loads(f.read_text())
        conn.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,developer_name,primary_category,product_type,is_illustrative,research_status,verification_status,editorial_status,record_json,record_version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (d["tool_id"], d["name"], d["slug"], d["official_website_url"], d["developer_name"], d["primary_category"], d["product_type"], d["is_illustrative"], d["research_status"], d["verification_status"], d["editorial_status"], json.dumps(d["record"]), d["record_version"], d["created_at"], d["updated_at"]))
        srcs = {c["source_id"] for c in d["claims"]}
        for sid in srcs:
            conn.execute("INSERT OR IGNORE INTO source(source_id,tool_id,url,source_type,publisher,accessed_at,reliability,verification_status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                         (sid, d["tool_id"], "https://stub.invalid/" + sid, "OFFICIAL_WEBSITE", "stub", "2026-11-30T00:00:00Z", "R2", "CHECKED", "2026-11-30T00:00:00Z"))
        for c in d["claims"]:
            conn.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,value_json,source_id,evidence_level,state,proposed_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                         (c["claim_id"], d["tool_id"], c["field_path"], c["statement"], json.dumps(c.get("value")), c["source_id"], c["evidence_level"], c["state"], c["proposed_by"], c["created_at"], c["updated_at"]))
            n_claims += 1
    conn.commit()
    return n_claims


class RealRecords(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(); self.n = load_exports(self.conn)

    def test_loaded_real_records(self):
        self.assertEqual(self.conn.execute("SELECT count(*) FROM tool").fetchone()[0], 13)
        self.assertEqual(self.n, 49)
        states = dict(self.conn.execute("SELECT state, count(*) FROM claim GROUP BY 1").fetchall())
        self.assertEqual(states.get("VERIFIED", 0), 0)

    def test_zero_public_tools_from_real_records(self):
        cs = ContentService(self.conn)
        self.assertEqual(cs.count_tools(), 0); self.assertEqual(cs.eligible_cards(), [])
        for slug in ("claude", "chatgpt", "cursor", "comfyui"): self.assertIsNone(cs.tool_detail(slug))

    def test_even_if_editorially_approved_unverified_claims_do_not_publish(self):
        self.conn.execute("UPDATE tool SET editorial_status='APPROVED'")
        cs = ContentService(self.conn); self.assertEqual(cs.count_tools(), 0)
        self.conn.execute("UPDATE tool SET verification_status='PARTIALLY_VERIFIED'")
        self.assertEqual(cs.count_tools(), 0)        # no VERIFIED claims: still nothing

    def test_search_and_bot_show_honest_empty_state(self):
        d, c, conn, _ = make(fixture=False); load_exports(conn)
        d.handle_update(msg(7, "claude")); self.assertIn("being prepared", c.sent[-1][1]); self.assertNotIn("Claude", c.sent[-1][1])
        d.handle_update(cbq(7, "m:discover")); self.assertIn("being prepared", c.edited[-1][2])

    def test_incomplete_verified_data_is_not_published(self):
        """Even a human-verified pricing claim plus editorial approval is not enough without a verified description claim."""
        conn = self.conn
        # claim state VERIFIED needs PRIMARY evidence (trigger); add a stub evidence row to the throwaway DB
        conn.execute("INSERT INTO evidence(source_id,excerpt,excerpt_sha256,created_at) SELECT source_id,'stub excerpt','x'||claim_id,'2026-11-30T00:00:00Z' FROM claim WHERE tool_id='TL-0002' AND field_path='free_plan_available'")
        conn.execute("INSERT INTO claim_evidence(claim_id,evidence_id,role) SELECT c.claim_id,e.evidence_id,'PRIMARY' FROM claim c JOIN evidence e ON e.excerpt_sha256='x'||c.claim_id WHERE c.tool_id='TL-0002' AND c.field_path='free_plan_available'")
        conn.execute("UPDATE claim SET state='VERIFIED', verified_by='human:test', verified_at='2026-11-30T00:00:00Z', expires_at='2999-01-01T00:00:00Z' WHERE tool_id='TL-0002' AND field_path='free_plan_available'")
        conn.execute("UPDATE tool SET editorial_status='APPROVED', verification_status='PARTIALLY_VERIFIED' WHERE tool_id='TL-0002'")
        cs = ContentService(conn)
        self.assertEqual(cs.count_tools(), 0)        # still no VERIFIED description claim: incomplete data is not published


if __name__ == "__main__":
    unittest.main()
