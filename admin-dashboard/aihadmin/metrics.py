"""Metric dictionary (brief 5.1). Every metric the dashboard computes has exactly one entry here. A test enforces that.
Fields: name, definition, formula, source, aggregation, exclusions, limitations, unit. Time zone for every metric: UTC.
Data class: all values come from THIS database. Whether it is production, offline test or synthetic data is stated by
admin_meta.data_origin and shown beside every figure; the dashboard never merges origins."""

_E = "None beyond those stated in the definition."


def _d(name, definition, formula, source, unit="count", aggregation="COUNT", exclusions=_E, limitations="None known."):
    return dict(name=name, definition=definition, formula=formula, source=source, unit=unit, aggregation=aggregation,
                exclusions=exclusions, limitations=limitations, timezone="UTC")


METRICS = {
    # ---- platform activity ----
    "users_total": _d("Registered users", "Rows in the bot user table (people who have started the bot and not deleted their data).", "count(bot_user)", "bot_user", limitations="Deleted users are gone by design (ADR 0011). Blocked users are still counted."),
    "users_new": _d("New users", "Users whose first_seen_at falls in the period.", "count(bot_user WHERE first_seen_at in [since, until))", "bot_user.first_seen_at"),
    "users_active": _d("Active users (period)", "Users whose last_seen_at falls in the period.", "count(bot_user WHERE last_seen_at in [since, until))", "bot_user.last_seen_at", limitations="last_seen_at is overwritten on every interaction, so a user active early in the period and again later counts once, and a user active earlier but not since the period is not counted. Only reliable for periods ending now."),
    "users_dau": _d("Daily active users", "Users with last_seen_at in the 24 hours before the period end.", "count(last_seen_at >= until-1d)", "bot_user.last_seen_at", limitations="Only meaningful when the period ends now. History is not reconstructable (last_seen_at is not an event log)."),
    "users_wau": _d("Weekly active users", "Users with last_seen_at in the 7 days before the period end.", "count(last_seen_at >= until-7d)", "bot_user.last_seen_at", limitations="Same as DAU."),
    "users_mau": _d("Monthly active users", "Users with last_seen_at in the 30 days before the period end.", "count(last_seen_at >= until-30d)", "bot_user.last_seen_at", limitations="Same as DAU."),
    # ---- membership ----
    "mem_active": _d("Active Premium memberships", "Memberships in ACTIVE, EXPIRING_SOON or CANCELLED state whose expires_at is in the future (CANCELLED keeps access until expiry).", "count(status in ACTIVE,EXPIRING_SOON,CANCELLED AND expires_at > now)", "billing_membership", exclusions="SUSPENDED, REFUNDED, INACTIVE, PENDING_PAYMENT. Admin grants (source ADMIN_GRANT) are included and also reported separately.", limitations="Computed from the clock at query time, so it is right even when the expiration job is late."),
    "mem_active_paid": _d("Active memberships from payments", "mem_active restricted to source PAYMENT.", "count(mem_active AND source='PAYMENT')", "billing_membership"),
    "mem_active_granted": _d("Active memberships granted by an admin", "mem_active restricted to source ADMIN_GRANT.", "count(mem_active AND source='ADMIN_GRANT')", "billing_membership"),
    "mem_expiring": _d("Expiring memberships (7 days)", "Active memberships expiring within 7 days of now.", "count(mem_active AND expires_at <= now+7d)", "billing_membership"),
    "mem_expired": _d("Expired memberships", "Memberships whose period has ended: status EXPIRED, or an entitled-state row whose expires_at is in the past.", "count(status=EXPIRED OR (status in ACTIVE,EXPIRING_SOON,CANCELLED AND expires_at <= now))", "billing_membership"),
    "mem_cancelled": _d("Cancelled memberships", "Memberships in CANCELLED state (user stopped reminders; access runs to expiry).", "count(status=CANCELLED)", "billing_membership", limitations="A cancelled membership that later expires moves to EXPIRED and leaves this count."),
    "mem_new": _d("New memberships", "Memberships created in the period that have started.", "count(created_at in period AND starts_at IS NOT NULL)", "billing_membership", limitations="One membership row per user (unique), so a returning member is a renewal, not a new membership."),
    "mem_renewals": _d("Membership renewals", "Confirmed payments in the period made by a user who already had an earlier confirmed payment.", "count(confirmed payments in period p WHERE exists earlier confirmed payment for p.user_id)", "billing_payment", exclusions="Admin grants. Payments in REVIEW.", limitations="Renewal is manual (no auto-renewal exists)."),
    # ---- financial (Stars only) ----
    "pay_confirmed": _d("Confirmed Stars payments", "Payments Telegram reported as successful and that matched an invoice: status PAID or REFUNDED, paid_at in the period.", "count(status in PAID,REFUNDED AND paid_at in period)", "billing_payment", exclusions="PENDING, EXPIRED, CANCELLED, REVIEW.", limitations="Only as trustworthy as the data origin. If the database is offline test or synthetic data this is not revenue. No live Stars payment has been verified by Phase 7."),
    "stars_gross": _d("Gross Stars collected", "Sum of Stars on confirmed payments.", "sum(COALESCE(received_amount, total_amount)) over pay_confirmed", "billing_payment", unit="Stars", aggregation="SUM", limitations="Stars received by the bot. This is NOT USD, NOT a developer reward estimate and NOT withdrawable balance. No exchange rate is applied."),
    "refunds_confirmed": _d("Confirmed refunds", "Refunds in COMPLETED state (set only after Telegram returned True), completed_at in the period.", "count(refund.status=COMPLETED AND completed_at in period)", "billing_refund"),
    "stars_refunded": _d("Stars refunded", "Stars on payments whose refund is COMPLETED in the period.", "sum(payment.total_amount) over refunds_confirmed", "billing_refund JOIN billing_payment", unit="Stars", aggregation="SUM"),
    "stars_net": _d("Net Stars after confirmed refunds", "Gross Stars collected minus Stars refunded, both in the period.", "stars_gross - stars_refunded", "billing_payment, billing_refund", unit="Stars", aggregation="DERIVED", limitations="A refund completed in the period for a payment made in an earlier period can make a period's net negative."),
    "pay_failed": _d("Abandoned or failed payments", "Invoices that ended EXPIRED or CANCELLED without payment, created in the period.", "count(status in EXPIRED,CANCELLED AND created_at in period)", "billing_payment", limitations="Telegram-side payment failures that never reach the bot are invisible here."),
    "pay_pending": _d("Pending payments", "Invoices not yet paid and not expired. Never counted as revenue.", "count(status=PENDING AND expires_at > now)", "billing_payment"),
    "pay_review": _d("Payments needing review", "Payments in REVIEW: Telegram reported money but the bot could not match it safely. Unresolved, not revenue.", "count(status=REVIEW)", "billing_payment"),
    "pay_processing_errors": _d("Payment processing errors", "Audit events of type PAYMENT_PROCESSING_ERROR in the period.", "count(billing_audit_event.event_type=PAYMENT_PROCESSING_ERROR in period)", "billing_audit_event"),
    "pay_avg": _d("Average payment value", "Gross Stars divided by confirmed payments.", "stars_gross / pay_confirmed", "billing_payment", unit="Stars", aggregation="AVG", limitations="Shown only when there is at least one confirmed payment."),
    "refund_open": _d("Open refund requests", "Refunds in REQUESTED, UNDER_REVIEW, APPROVED, PROCESSING or FAILED.", "count(status in those)", "billing_refund"),
    "refund_ambiguous": _d("Refunds with unresolved outcome", "Refunds in PROCESSING (Telegram outcome unknown). Need reconciliation; never shown as completed.", "count(status=PROCESSING)", "billing_refund"),
    # ---- content / research ----
    "research_tools": _d("Researched tools", "Tool records that are not illustrative.", "count(tool WHERE is_illustrative=0)", "tool", exclusions="Illustrative (fixture) tools are counted separately."),
    "research_tools_illustrative": _d("Illustrative tool records", "Tool records flagged is_illustrative=1 (synthetic or fixture).", "count(tool WHERE is_illustrative=1)", "tool"),
    "claims_verified": _d("Verified claims", "Claims in VERIFIED state (human verified with primary evidence), excluding illustrative tools.", "count(claim.state=VERIFIED, tool not illustrative)", "claim", limitations="A VERIFIED claim can expire; EXPIRED claims are counted separately."),
    "claims_proposed": _d("Proposed (unverified) claims", "Claims in PROPOSED state.", "count(claim.state=PROPOSED)", "claim"),
    "claims_unknown": _d("Unknown claims", "Claims in UNKNOWN state.", "count(claim.state=UNKNOWN)", "claim"),
    "claims_disputed": _d("Disputed claims", "Claims in DISPUTED state.", "count(claim.state=DISPUTED)", "claim"),
    "claims_expired": _d("Expired or superseded claims", "Claims in EXPIRED or SUPERSEDED state.", "count(claim.state in EXPIRED,SUPERSEDED)", "claim"),
    "sources_total": _d("Sources", "Source records of non-illustrative tools.", "count(source)", "source"),
    "research_sessions": _d("Research sessions", "Rows in research_session.", "count(research_session)", "research_session"),
    "drafts_created": _d("Drafts created (research engine)", "Rows in draft_version.", "count(draft_version)", "draft_version"),
    "eval_completion": _d("Evaluation completion rate", "Share of non-illustrative tools whose research_status is COMPLETE.", "count(COMPLETE)/count(tools)", "tool", unit="ratio", aggregation="RATIO", limitations="Counts tools, says nothing about claim quality."),
    "pub_pending_review": _d("Content pending editorial review", "Publications in EDITORIAL_REVIEW.", "count(status=EDITORIAL_REVIEW)", "pub_publication"),
    "pub_approved": _d("Approved content", "Publications in APPROVED state (approved, not yet scheduled).", "count(status=APPROVED)", "pub_publication"),
    "pub_scheduled": _d("Scheduled publications", "Publications in SCHEDULED or QUEUED state.", "count(status in SCHEDULED,QUEUED)", "pub_publication"),
    "pub_published": _d("Published posts", "Publications in PUBLISHED state.", "count(status=PUBLISHED)", "pub_publication", limitations="A publication targeting two channels is PUBLISHED only when every target is SENT."),
    "pub_failed": _d("Failed publications", "Publications in PUBLISH_FAILED state.", "count(status=PUBLISH_FAILED)", "pub_publication"),
    "pub_approvals": _d("Editorial approvals", "Rows in pub_approval (all statuses).", "count(pub_approval)", "pub_approval"),
    "pub_correction_rate": _d("Content correction rate", "Corrections opened per published post.", "count(pub_correction)/count(PUBLISHED)", "pub_correction, pub_publication", unit="ratio", aggregation="RATIO", limitations="Shown only when at least one post is published."),
    # ---- business analytics ----
    "pay_success_rate": _d("Payment success rate", "Confirmed payments divided by concluded invoices (confirmed + EXPIRED + CANCELLED + REVIEW) created in the period.", "confirmed/(confirmed+expired+cancelled+review)", "billing_payment", unit="ratio", aggregation="RATIO", exclusions="PENDING invoices (not concluded).", limitations="Shown only when the denominator is above zero."),
    "refund_rate": _d("Refund rate", "COMPLETED refunds divided by confirmed payments, both created in the period.", "refunds_completed/pay_confirmed", "billing_refund, billing_payment", unit="ratio", aggregation="RATIO"),
    "cancel_rate": _d("Cancellation rate", "Memberships ever cancelled divided by memberships ever started.", "count(cancelled_at IS NOT NULL)/count(starts_at IS NOT NULL)", "billing_membership", unit="ratio", aggregation="RATIO"),
    "renewal_rate": _d("Renewal rate (paid membership retention)", "Of users whose first confirmed payment period has already ended, the share who made a second confirmed payment.", "users with >=2 confirmed payments / users with >=1 whose first period ended", "billing_payment", unit="ratio", aggregation="RATIO", limitations="PAID MEMBERSHIP retention only. Not user activity retention and not channel membership retention. Needs history: shown only with at least one eligible user."),
    "mem_duration": _d("Membership duration distribution", "Histogram of (expires_at - starts_at) in days for memberships that have started, 30-day buckets.", "bucket(expires_at - starts_at)", "billing_membership", limitations="Duration is the current span including renewals. Admin grants included, labelled."),
    "cohorts": _d("Activation and renewal cohorts", "Users grouped by the UTC month of their first confirmed payment; shows cohort size and how many renewed.", "group by month(min(paid_at))", "billing_payment", aggregation="GROUP", limitations="Paid membership cohorts only; not registration cohorts (bot_user has no event history) and shown only when confirmed payments exist."),
    "funnel": _d("Payment funnel", "Counts of invoices created, pre-checkout approved, paid, membership active, access provisioned.", "count per step over billing_payment, billing_membership, billing_access_provisioning", "billing_*", aggregation="GROUP", limitations="Steps before invoice creation (bot started, premium page viewed, checkout initiated) are UNAVAILABLE: the bot analytics events are anonymised and no checkout event exists, so a user level conversion cannot be computed."),
    # ---- channels ----
    "chan_published": _d("Posts delivered per channel", "Publication targets in SENT state per channel type.", "count(pub_target.status=SENT) by target_type", "pub_target"),
    "chan_success_rate": _d("Publishing success rate", "SENT targets divided by concluded targets (SENT + FAILED + UNCERTAIN).", "sent/(sent+failed+uncertain)", "pub_target", unit="ratio", aggregation="RATIO", limitations="Counts targets, so a two channel post counts twice. UNCERTAIN means Telegram outcome unknown."),
    "chan_frequency": _d("Publication frequency", "Posts published per UTC day over the period.", "count(pub_publication.published_at) by day", "pub_publication", aggregation="GROUP"),
    "chan_subscribers": _d("Channel subscribers", "Not available: no subscriber snapshots are recorded and the bot does not call Telegram for member counts.", "n/a", "none", unit="n/a", aggregation="n/a", limitations="UNAVAILABLE."),
    "chan_engagement": _d("Views, reach, click-through", "Not available: Telegram does not expose channel statistics to bots through the Bot API.", "n/a", "none", unit="n/a", aggregation="n/a", limitations="UNAVAILABLE."),
}
