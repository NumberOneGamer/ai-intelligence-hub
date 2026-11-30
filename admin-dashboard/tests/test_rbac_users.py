"""Brief 23.2 authorization and 23.3 users/memberships."""
import unittest
from dhelpers import *
from aihadmin import rbac
from aihadmin.backend import RefusedError


class Rbac(Base):
    def test_matrix_roles_are_nested_sensibly(self):
        self.assertTrue(rbac.PERMISSIONS["VIEWER"] < rbac.PERMISSIONS["OWNER"])
        for perm in rbac.PERMISSIONS["VIEWER"]:
            self.assertFalse(perm.endswith(".change") or perm.endswith(".manage") or perm.endswith(".approve"))

    def test_viewer_is_read_only(self):
        for fn in (lambda: self.b.membership_grant(self.p["VIEWER"], 1, 5, "reason here", True), lambda: self.b.add_note(self.p["VIEWER"], "user", 1, "x"),
                   lambda: self.b.pub_approve(self.p["VIEWER"], 1, "", True), lambda: self.b.users_list(self.p["VIEWER"]), lambda: self.b.payments_list(self.p["VIEWER"])):
            with self.assertRaises(PermissionError):
                fn()

    def test_editor_has_no_financial_or_user_access(self):
        ed = self.p["EDITOR"]
        for fn in (lambda: self.b.payments_list(ed), lambda: self.b.refunds_list(ed), lambda: self.b.users_list(ed), lambda: self.b.export(ed, "payments"),
                   lambda: self.b.admins_list(ed), lambda: self.b.audit_list(ed)):
            with self.assertRaises(PermissionError):
                fn()
        self.assertNotIn("financial", self.b.overview(ed))

    def test_admin_cannot_manage_admins_or_process_refunds_or_settings(self):
        a = self.p["ADMIN"]
        for fn in (lambda: self.b.admin_create(a, "x1x", "ADMIN", None, "reason here", True), lambda: self.b.refund_process(a, 1, "reason here", True),
                   lambda: self.b.set_data_origin(a, "PRODUCTION", "reason here", True), lambda: self.b.export(a, "payments"), lambda: self.b.export(a, "audit")):
            with self.assertRaises(PermissionError):
                fn()

    def test_denied_attempt_is_audited(self):
        with self.assertRaises(PermissionError):
            self.b.payments_list(self.p["EDITOR"])
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE result='DENIED' AND actor_role='EDITOR'").fetchone()[0], 1)

    def test_none_principal_rejected(self):
        with self.assertRaises(PermissionError):
            self.b.overview(None)

    def test_forged_role_principal_cannot_exceed_matrix(self):
        from aihadmin.auth import Principal
        fake = Principal(99, "x", "SUPERUSER", None, 1, "s")
        with self.assertRaises(PermissionError):
            self.b.overview(fake)

    def test_cross_user_data_access_limited_to_requested_id(self):
        self.e.user(1); self.e.user(2); self.e.payment(1); self.e.payment(2)
        d = self.b.user_detail(self.p["ADMIN"], 1)
        self.assertTrue(all(x["payment_id"] in (1,) for x in d["payments"]))

    def test_owner_cannot_change_own_role_or_status(self):
        o = self.p["OWNER"]
        for fn in (lambda: self.b.admin_change_role(o, o.admin_id, "VIEWER", "reason here", True), lambda: self.b.admin_set_status(o, o.admin_id, "DISABLED", "reason here", True)):
            with self.assertRaises(RefusedError):
                fn()

    def test_role_change_needs_reason_and_confirm_and_revokes_sessions(self):
        o, a = self.p["OWNER"], self.p["ADMIN"]
        with self.assertRaises(RefusedError):
            self.b.admin_change_role(o, a.admin_id, "EDITOR", "", True)
        with self.assertRaises(RefusedError):
            self.b.admin_change_role(o, a.admin_id, "EDITOR", "valid reason", False)
        self.b.admin_change_role(o, a.admin_id, "EDITOR", "valid reason", True)
        self.assertEqual(self.e.conn.execute("SELECT role FROM admin_account WHERE admin_id=?", (a.admin_id,)).fetchone()[0], "EDITOR")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_session WHERE admin_id=? AND revoked_at IS NULL", (a.admin_id,)).fetchone()[0], 0)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_role_history WHERE admin_id=?", (a.admin_id,)).fetchone()[0], 2)

    def test_owner_handover_keeps_one_owner(self):
        o = self.p["OWNER"]
        self.b.admin_change_role(o, self.p["ADMIN"].admin_id, "OWNER", "second owner", True)
        second = self.e.login("admin1")
        self.b.admin_change_role(second, o.admin_id, "ADMIN", "step down", True)
        n = self.e.conn.execute("SELECT count(*) FROM admin_account WHERE role='OWNER' AND status='ACTIVE'").fetchone()[0]
        self.assertEqual(n, 1)
        with self.assertRaises(RefusedError):
            self.b.admin_change_role(second, second.admin_id, "ADMIN", "last owner leaves", True)

    def test_create_admin_returns_password_once_only_hash_stored(self):
        aid, pw = self.b.admin_create(self.p["OWNER"], "newadmin", "VIEWER", None, "onboarding", True)
        h = self.e.conn.execute("SELECT password_hash FROM admin_account WHERE admin_id=?", (aid,)).fetchone()[0]
        self.assertNotIn(pw, h)
        self.assertEqual(self.e.login("newadmin", pw).role, "VIEWER")

    def test_backend_identity_required_for_mutations(self):
        self.e.plan(); self.e.user(5)
        with self.assertRaises(PermissionError):
            self.b.membership_grant(self.p["VIEWER"], 5, 5, "reason here", True)
        # an OWNER account not linked to an allowlisted telegram id cannot call the services
        aid, pw = self.b.admin_create(self.p["OWNER"], "unlinked", "OWNER", None, "test unlinked", True)
        un = self.e.login("unlinked", pw)
        with self.assertRaises(PermissionError):
            self.b.membership_grant(un, 5, 5, "reason here", True)

    def test_direct_service_bypass_blocked_for_non_allowlisted_id(self):
        with self.assertRaises(PermissionError):
            self.b.admin_svc.grant(424242, 5, 5, "bypass attempt")


class UsersMemberships(Base):
    def test_user_search_and_pagination(self):
        for i in range(1, 61):
            self.e.user(i)
        r = self.b.users_list(self.p["ADMIN"], None, 1)
        self.assertEqual((r["total"], len(r["rows"]), r["pages"]), (60, 25, 3))
        self.assertEqual(len(self.b.users_list(self.p["ADMIN"], None, 3)["rows"]), 10)
        self.assertEqual([x["user_id"] for x in self.b.users_list(self.p["ADMIN"], "42")["rows"]], [42])
        with self.assertRaises(ValueError):
            self.b.users_list(self.p["ADMIN"], "alice")

    def test_page_size_capped(self):
        for i in range(1, 150):
            self.e.user(i)
        self.assertEqual(len(self.b._rows("SELECT user_id FROM bot_user", [], 1, per=100000)["rows"]), 100)

    def test_user_detail_hides_secrets(self):
        self.e.user(1); self.e.membership(1); self.e.payment(1)
        d = self.b.user_detail(self.p["ADMIN"], 1)
        blob = str(d)
        self.assertNotIn("synthetic-payload", blob)
        self.assertNotIn("SYN-CHARGE", blob)

    def test_unknown_user_lookup(self):
        with self.assertRaises(LookupError):
            self.b.user_detail(self.p["ADMIN"], 31337)

    def test_membership_filters(self):
        self.e.membership(1); self.e.membership(2, status="EXPIRED", expires="2026-11-01T00:00:00Z", entitlement=False)
        self.e.membership(3, status="CANCELLED", cancelled="2026-11-25T00:00:00Z"); self.e.membership(4, expires="2026-12-04T00:00:00Z")
        ids = lambda v: sorted(x["user_id"] for x in self.b.memberships_list(self.p["ADMIN"], view=v)["rows"])
        self.assertEqual(ids("active"), [1, 3, 4]); self.assertEqual(ids("expired"), [2]); self.assertEqual(ids("cancelled"), [3]); self.assertEqual(ids("expiring"), [4])
        self.assertEqual([x["user_id"] for x in self.b.memberships_list(self.p["ADMIN"], user_id="3")["rows"]], [3])

    def test_expired_by_clock_even_if_status_stale(self):
        self.e.membership(1, status="ACTIVE", expires="2026-11-30T00:00:00Z")
        self.assertEqual(len(self.b.memberships_list(self.p["ADMIN"], view="expired")["rows"]), 1)
        self.assertEqual(len(self.b.memberships_list(self.p["ADMIN"], view="active")["rows"]), 0)

    def test_manual_grant_audited_and_consistent(self):
        self.e.plan(); self.e.user(7)
        self.b.membership_grant(self.p["ADMIN"], 7, 10, "support goodwill", True)
        m = self.e.conn.execute("SELECT status,source FROM billing_membership WHERE user_id=7").fetchone()
        en = self.e.conn.execute("SELECT status FROM billing_entitlement WHERE user_id=7").fetchone()
        self.assertEqual((m[0], m[1], en[0]), ("ACTIVE", "ADMIN_GRANT", "ACTIVE"))
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE action='MEMBERSHIP_GRANT' AND result='OK'").fetchone()[0], 1)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_audit_event WHERE event_type='MEMBERSHIP_GRANTED'").fetchone()[0], 1)

    def test_manual_grant_needs_reason_and_confirmation(self):
        self.e.plan()
        for reason, confirm in (("", True), ("ok reason", False), ("abc", True)):
            with self.assertRaises(RefusedError):
                self.b.membership_grant(self.p["ADMIN"], 7, 10, reason, confirm)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_membership").fetchone()[0], 0)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE result='REFUSED'").fetchone()[0], 3)

    def test_suspend_and_reinstate_keep_entitlement_consistent(self):
        self.e.plan(); self.b.membership_grant(self.p["ADMIN"], 7, 10, "grant for test", True)
        self.b.membership_suspend(self.p["ADMIN"], 7, "abuse report", True)
        self.assertEqual(self.e.conn.execute("SELECT status FROM billing_entitlement WHERE user_id=7").fetchone()[0], "REVOKED")
        self.b.membership_reinstate(self.p["ADMIN"], 7, "resolved case", True)
        self.assertEqual(self.e.conn.execute("SELECT status FROM billing_entitlement WHERE user_id=7").fetchone()[0], "ACTIVE")

    def test_discrepancy_detected(self):
        self.e.user(1); self.e.membership(1, entitlement=False)
        self.assertIn("entitlement", self.b.user_detail(self.p["ADMIN"], 1)["discrepancy"])

    def test_plan_terms_flagged_as_proposed(self):
        self.assertIn("PROPOSED", self.b.memberships_list(self.p["ADMIN"])["plan_status_note"])

    def test_notes_append_only(self):
        self.b.add_note(self.p["ADMIN"], "user", 1, "called user")
        with self.assertRaises(Exception):
            self.e.conn.execute("DELETE FROM admin_note")
        with self.assertRaises(Exception):
            self.e.conn.execute("UPDATE admin_note SET note='x'")


if __name__ == "__main__":
    unittest.main()
