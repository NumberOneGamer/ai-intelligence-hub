import unittest
from helpers import *
from aih.db import ValidationError
from aih.dedupe import *


class DedupeTests(unittest.TestCase):
    def setUp(self):
        self.c = connect(); self.tid = make_tool(self.c, "Demo Tool AI", "https://www.demotool.dev/")

    def test_names(self):
        self.assertEqual(normalize_name("Demo-Tool AI"), normalize_name("demo tool"))
        self.assertEqual(normalize_name("Éclair Labs"), "eclair")

    def test_new(self):
        self.assertEqual(check_candidate(self.c, "Other", "https://other.io")[0], "NEW")

    def test_duplicate_suspected_name_and_domain(self):
        st, dup, _ = check_candidate(self.c, "DemoTool", "https://demotool.dev/pricing?utm_source=x")
        self.assertEqual((st, dup), ("DUPLICATE_SUSPECTED", self.tid))

    def test_same_domain_other_name_needs_review_not_merge(self):
        st, dup, why = check_candidate(self.c, "Totally Different", "https://app.demotool.dev/")
        self.assertEqual(st, "NEEDS_HUMAN_REVIEW"); self.assertIn("same domain", why)

    def test_same_name_other_domain_needs_review(self):
        self.assertEqual(check_candidate(self.c, "Demo Tool", "https://demo-tool.org/")[0], "NEEDS_HUMAN_REVIEW")

    def test_alias_match(self):
        self.c.execute("UPDATE tool SET aliases_json='[\"DT Pro\"]'")
        self.assertEqual(check_candidate(self.c, "DT Pro")[0], "NEEDS_HUMAN_REVIEW")

    def test_ambiguous_multiple(self):
        make_tool(self.c, "Demo Tool Two", "https://other.example")
        self.c.execute("UPDATE tool SET aliases_json='[\"demotool\"]' WHERE name='Demo Tool Two'")
        self.assertEqual(check_candidate(self.c, "demotool", "https://demotool.dev")[0], "NEEDS_HUMAN_REVIEW")

    def test_unsupported_urls_rejected(self):
        for u in ["http://x.com", "https://127.0.0.1", "ftp://x"]:
            self.assertEqual(check_candidate(self.c, "X", u)[0], "REJECTED_UNSUPPORTED")

    def test_duplicate_tool_blocked_by_slug(self):
        with self.assertRaises(ValidationError): make_tool(self.c, "Demo Tool AI", "https://x.example")


if __name__ == "__main__":
    unittest.main()
