"""Offline Phase 5 composition. Not imported by app.py: live integration is BLOCKED pending Phase 4 acceptance and ADR/policy decisions.
Tests use mock clients and ephemeral databases only. This is not a second bot or a second database.
"""
from .billing_store import migrate
from .plans import sync_plan
from .payments import PaymentService
from .membership import MembershipService, MembershipEntitlements
from .provisioning import ProvisioningService
from .outbox import Outbox
from .refunds import RefundService
from .admin import AdminService
from .timeutil import utcnow


class Billing:
    def __init__(self, conn, client, premium, admin_ids=(), clock=utcnow, refund_policy=None):
        self.c, self.cfg, self.clock = conn, premium, clock
        migrate(conn)
        sync_plan(conn, premium, clock)
        self.payments = PaymentService(conn, clock, premium.invoice_ttl_minutes)
        self.entitlements = MembershipEntitlements(conn, clock)
        self.memberships = MembershipService(conn, premium, clock, admin_ids)
        self.provisioning = ProvisioningService(conn, client, premium, self.entitlements, clock, admin_ids)
        self.refunds = RefundService(conn, client, clock, premium.refund_processing_enabled, admin_ids, refund_policy)
        self.outbox = Outbox(conn, client, self.provisioning, clock)
        self.admin = AdminService(conn, admin_ids, self.memberships, self.refunds, self.provisioning, clock)

    def maintain(self):
        """One offline-testable maintenance cycle. Deployment must arrange a single supervised worker; none is started here."""
        return {'invoices_expired': self.payments.expire_pending(), 'memberships': self.memberships.run_expiration(), 'outbox': self.outbox.run()}
