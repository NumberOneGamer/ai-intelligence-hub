"""Brief 23.4 financial tests."""
import unittest
from dhelpers import *
from aihadmin import analytics
from aihadmin.backend import RefusedError


def metric(ms, mid):
    return next(m for m in ms if m["id"] == mid)


class Finance(Base):
    def snap(self):
        s, u = analytics.period("2026-11-01", "2026-12-01", self.e.clock)
        return analytics.financial(self.e.conn, s, u, self.e.clock)

    def test_confirmed_payments_counted_pending_excluded(self):
        self.e.payment(1, "PAID", 250); self.e.payment(2, "PENDING", 250, created="2026-11-29T00:00:00Z")
        self.e.payment(3, "REVIEW", 250, created="2026-11-29T00:00:00Z"); self.e.payment(4, "EXPIRED", 250, created="2026-11-10T00:00:00Z")
        f = self.snap()
        self.assertEqual(metric(f, "pay_confirmed")["value"], 1)
        self.assertEqual(metric(f, "stars_gross")["value"], 250)
        self.assertEqual(metric(f, "pay_pending")["value"], 1)
        self.assertEqual(metric(f, "pay_review")["value"], 1)
        self.assertEqual(metric(f, "pay_failed")["value"], 1)

    def test_stars_aggregation_and_average(self):
        for i, a in enumerate((100, 200, 300), 1):
            self.e.payment(i, "PAID", a)
        f = self.snap()
        self.assertEqual((metric(f, "stars_gross")["value"], metric(f, "pay_avg")["value"]), (600, 200.0))

    def test_average_has_no_value_without_payments(self):
        m = metric(self.snap(), "pay_avg")
        self.assertEqual((m["value"], m["status"]), (None, "NO_DATA"))

    def test_refund_confirmed_vs_requested_vs_processing(self):
        p1 = self.e.payment(1, "REFUNDED", 250); p2 = self.e.payment(2, "PAID", 250); p3 = self.e.payment(3, "PAID", 250)
        self.e.refund(p1, "COMPLETED", completed="2026-11-28T00:00:00Z"); self.e.refund(p2, "REQUESTED"); self.e.refund(p3, "PROCESSING")
        f = self.snap()
        self.assertEqual(metric(f, "refunds_confirmed")["value"], 1)
        self.assertEqual(metric(f, "stars_refunded")["value"], 250)
        self.assertEqual(metric(f, "stars_net")["value"], 750 - 250)
        self.assertEqual(metric(f, "refund_open")["value"], 2)
        self.assertEqual(metric(f, "refund_ambiguous")["value"], 1)

    def test_ambiguous_refund_visible_and_never_completed(self):
        p = self.e.payment(1, "PAID"); self.e.refund(p, "PROCESSING")
        d = self.b.refund_detail(self.p["ADMIN"], 1)
        self.assertTrue(d["ambiguous"]); self.assertEqual(d["status"], "PROCESSING")

    def test_no_currency_conversion_anywhere(self):
        self.e.payment(1)
        blob = str(self.snap()) + str(analytics.METRICS if hasattr(analytics, "METRICS") else "")
        self.assertNotIn("USD", str(self.snap()))
        self.assertIn("NOT USD", analytics.METRICS["stars_gross"]["limitations"])

    def test_duplicate_charge_cannot_exist(self):
        self.e.payment(1, "PAID", charge="DUP")
        with self.assertRaises(Exception):
            self.e.payment(2, "PAID", charge="DUP")

    def test_period_boundaries_half_open(self):
        self.e.payment(1, "PAID", paid="2026-11-01T00:00:00Z", created="2026-10-31T23:00:00Z")
        self.e.payment(2, "PAID", paid="2026-12-01T00:00:00Z", created="2026-11-30T23:00:00Z")
        self.assertEqual(metric(self.snap(), "pay_confirmed")["value"], 1)

    def test_payment_detail_hides_payload_and_charge_for_admin_shows_for_owner(self):
        self.e.payment(1, "PAID", charge="CHARGE-SECRET-ID")
        a = self.b.payment_detail(self.p["ADMIN"], 1); o = self.b.payment_detail(self.p["OWNER"], 1)
        self.assertNotIn("CHARGE-SECRET-ID", str(a)); self.assertIn("CHARGE-SECRET-ID", str(o))
        self.assertNotIn("synthetic-payload", str(o))

    def test_payment_classification_labels(self):
        self.assertIn("not revenue", self.b.classify_payment("PENDING"))
        self.assertIn("not revenue", self.b.classify_payment("REVIEW"))

    def test_payment_filters_and_injection(self):
        self.e.payment(1, "PAID"); self.e.payment(2, "PENDING")
        self.assertEqual(self.b.payments_list(self.p["ADMIN"], status="PAID")["total"], 1)
        self.assertEqual(self.b.payments_list(self.p["ADMIN"], user_id="2")["total"], 1)
        self.assertEqual(self.b.payments_list(self.p["ADMIN"], q="%' OR 1=1 --")["total"], 0)
        with self.assertRaises(ValueError):
            self.b.payments_list(self.p["ADMIN"], status="x' OR '1'='1")

    def test_origin_label_on_payment_list(self):
        self.assertEqual(self.b.payments_list(self.p["ADMIN"])["origin"], "SYNTHETIC")

    def test_refund_processing_disabled_without_policy(self):
        p = self.e.payment(1); self.e.refund(p, "APPROVED")
        st = self.b.refund_processing_state()
        self.assertFalse(st["enabled"]); self.assertIn("PENDING", st["policy"])
        with self.assertRaises(RefusedError):
            self.b.refund_process(self.p["OWNER"], 1, "customer request", True)
        self.assertEqual(self.e.conn.execute("SELECT status FROM billing_refund").fetchone()[0], "APPROVED")

    def test_refund_review_through_service_with_audit(self):
        p = self.e.payment(1); self.e.refund(p, "REQUESTED")
        self.b.refund_review(self.p["ADMIN"], 1, "start", "start review", True)
        self.b.refund_review(self.p["ADMIN"], 1, "approve", "valid request", True)
        self.assertEqual(self.e.conn.execute("SELECT status FROM billing_refund").fetchone()[0], "APPROVED")
        self.assertGreaterEqual(self.e.conn.execute("SELECT count(*) FROM billing_audit_event WHERE entity_type='refund'").fetchone()[0], 2)

    def test_refund_review_unauthorised_and_unconfirmed(self):
        p = self.e.payment(1); self.e.refund(p, "REQUESTED")
        with self.assertRaises(PermissionError):
            self.b.refund_review(self.p["EDITOR"], 1, "approve", "valid request", True)
        with self.assertRaises(RefusedError):
            self.b.refund_review(self.p["ADMIN"], 1, "approve", "valid request", False)

    def test_refund_cannot_be_marked_completed_through_backend(self):
        p = self.e.payment(1); self.e.refund(p, "APPROVED")
        with self.assertRaises(ValueError):
            self.b.refund_review(self.p["ADMIN"], 1, "complete", "valid reason", True)

    def test_financial_hidden_from_overview_for_viewer(self):
        self.assertNotIn("financial", self.b.overview(self.p["VIEWER"]))
        self.assertIn("financial", self.b.overview(self.p["ADMIN"]))

    def test_synthetic_not_labelled_production(self):
        self.assertEqual(self.b.analytics_view(self.p["ADMIN"])["data_origin"], "SYNTHETIC")

    def test_unset_origin_by_default(self):
        e = Env(origin="UNSET")
        self.assertEqual(e.backend.overview(e.p["OWNER"])["data_origin"], "UNSET")

    def test_data_origin_change_is_owner_only_confirmed_audited(self):
        with self.assertRaises(PermissionError):
            self.b.set_data_origin(self.p["ADMIN"], "PRODUCTION", "go live now", True)
        with self.assertRaises(ValueError):
            self.b.set_data_origin(self.p["OWNER"], "UNSET", "reset origin", True)
        self.b.set_data_origin(self.p["OWNER"], "PRODUCTION", "owner verified", True)
        self.assertEqual(self.b.origin(), "PRODUCTION")


if __name__ == "__main__":
    unittest.main()
