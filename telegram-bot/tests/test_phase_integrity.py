"""Phase 1-3 functionality intact and Phase 5/6 features absent."""
import unittest, subprocess, sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[2]
BOT = ROOT / "telegram-bot" / "aihbot"


class Integrity(unittest.TestCase):
    def test_phase3_engine_tests_still_pass(self):
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT / "research-engine", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:]); self.assertIn("Ran 84 tests", r.stderr)

    def test_no_payment_or_publishing_code(self):
        banned = re.compile(r"\bXTR\b|(?i:sendInvoice|createInvoiceLink|answerPreCheckoutQuery|successful_payment|pre_checkout|refundStarPayment|sendChannelPost|copyMessage|forwardMessage|publish_post)")
        for p in BOT.glob("*.py"):
            self.assertIsNone(banned.search(p.read_text()), p.name)

    def test_no_phase3_files_modified_by_phase4(self):
        r = subprocess.run(["git", "status", "--porcelain", "research-engine", "docs/01-business-foundation.md", "docs/02-content-infrastructure", "docs/03-ai-research-engine", "docs/decisions"], cwd=ROOT, capture_output=True, text=True)
        changed = [l for l in r.stdout.splitlines() if not l.endswith(("0009-telegram-bot-stack-and-content-eligibility.md", "0010-premium-access-abstraction.md", "0011-bot-user-data-minimisation.md", "0012-bot-polling-transport.md"))]
        self.assertEqual(changed, [], changed)

    def test_bot_does_not_write_content_tables(self):
        writers = re.compile(r"(INSERT INTO|UPDATE|DELETE FROM)\s+(tool|claim|source|evidence|workflow|resource|premium_preview|draft_version)\b", re.I)
        for p in BOT.glob("*.py"):
            if p.name == "devfixture.py": continue
            self.assertIsNone(writers.search(p.read_text()), p.name)
