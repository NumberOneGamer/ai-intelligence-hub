"""Scheduled maintenance: invoice expiry, membership expiry, outbox, pruning. One invocation, bounded work, one job_run row."""
import json

from .billing import Billing
from .outbox import Outbox
from .publishing import Publisher
from .content import ContentService
from .access import AccessPolicy
from .timeutil import iso, utcnow
import datetime as dt


async def maintain(db, tg, config, clock=utcnow):
    now = clock()
    started = iso(now)
    summary = {}
    ok = 1
    billing = Billing(db, config, clock)
    try:
        summary["plan_synced"] = bool(await billing.sync_plan())
        summary["invoices_expired"] = await billing.expire_invoices()
        summary["memberships_expired"] = await billing.expire_memberships()
        summary["outbox"] = await Outbox(db, tg, config, clock).run()
        summary["publishing"] = await Publisher(db, tg, config, ContentService(db, AccessPolicy(db, clock)), clock).run_due()
        cutoff = iso(now - dt.timedelta(days=7))
        await db.batch([("DELETE FROM processed_update WHERE update_id IN (SELECT update_id FROM processed_update WHERE received_at<? LIMIT 200)", (cutoff,)),
                        ("DELETE FROM job_run WHERE run_id NOT IN (SELECT run_id FROM job_run ORDER BY run_id DESC LIMIT 200)", ())])
    except Exception as e:                                 # noqa: BLE001 - recorded, then re-raised so the run is visible as failed
        ok = 0
        summary["error"] = type(e).__name__
        summary["detail"] = str(e)[:200]
        raise
    finally:
        try:
            summary["d1"] = db.usage()
            await db.execute("INSERT INTO job_run(job,started_at,finished_at,ok,summary_json) VALUES('maintain',?,?,?,?)", (started, iso(clock()), ok, json.dumps(summary)))
        except Exception:                                  # noqa: BLE001
            pass
    return summary
