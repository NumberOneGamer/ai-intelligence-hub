"""All payment and channel data here are synthetic fixtures in temporary databases. No Telegram network calls."""
import datetime as dt, pathlib, sqlite3, tempfile, unittest
from unittest.mock import patch
from helpers import *
from aihbot.billing import Billing
from aihbot.billing_store import migrate
from aihbot.config import PremiumConfig, ConfigError
from aihbot.payments import Outcome
from aihbot.membership import MembershipEntitlements, queue
from aihbot.refunds import RefundError
from aihbot.timeutil import iso, parse
from aihbot.access import AccessPolicy
from aihbot.dbtx import tx

class Clock:
    def __init__(self): self.now = parse('2026-12-01T00:00:00Z')
    def __call__(self): return self.now
    def days(self, n): self.now += dt.timedelta(days=n)

class MockTelegram(FakeClient):
    def __init__(self):
        super().__init__(); self.calls=[];self.inside={};self.refund_result=True
    def create_chat_invite_link(self,cid,name,expiry):
        self._maybe('invite');self.calls.append(('invite',cid,name,expiry));return {'invite_link':f'https://t.me/+fixture{len(self.calls)}'}
    def revoke_chat_invite_link(self,cid,link): self._maybe('revoke');self.calls.append(('revoke',cid,link));return True
    def get_chat_member(self,cid,uid): self._maybe('member');return {'status':self.inside.get(uid,'left')}
    def approve_chat_join_request(self,cid,uid): self._maybe('approve');self.inside[uid]='member';return True
    def decline_chat_join_request(self,cid,uid): self.calls.append(('decline',uid));return True
    def ban_chat_member(self,cid,uid): self._maybe('ban');self.inside[uid]='kicked';self.calls.append(('ban',uid));return True
    def unban_chat_member(self,cid,uid): self._maybe('unban');self.inside[uid]='left';return True
    def refund_star_payment(self,uid,charge): self._maybe('refund');self.calls.append(('refund',uid,charge));return self.refund_result

# A deliberately TEST-ONLY policy, not the product's refund policy. Removes access for a test refund.
def fixture_refund_policy(c,p,now,clock):
    c.execute("UPDATE billing_membership SET status='REFUNDED',expires_at=? WHERE user_id=?",(iso(now),p['user_id']))
    c.execute("UPDATE billing_entitlement SET status='REVOKED',revoked_at=? WHERE user_id=?",(iso(now),p['user_id']))
    queue(c,'REVOKE',p['user_id'],f"fixture-refund:{p['payment_id']}",clock=clock)
    return 'fixture-revoked'

class Base(unittest.TestCase):
    def setUp(self):
        self.c=open_db();self.t=Clock();self.client=MockTelegram()
        self.cfg=PremiumConfig(channel_id='-1001234567890',stars_price=250,refund_processing_enabled=True)
        self.b=Billing(self.c,self.client,self.cfg,{99},self.t,fixture_refund_policy)
    def pending(self,uid=1): return self.b.payments.start_checkout(uid)[0]
    def query(self,p,uid=1,**kw):
        q={'id':'q','from':{'id':uid},'currency':'XTR','total_amount':p['total_amount'],'invoice_payload':p['telegram_payment_payload']};q.update(kw);return q
    def success(self,p,uid=1,charge=None,**kw):
        sp={'currency':'XTR','total_amount':p['total_amount'],'invoice_payload':p['telegram_payment_payload'],'telegram_payment_charge_id':charge or f"fixture-charge-{p['payment_id']}"};sp.update(kw)
        return self.b.payments.process_successful_payment(uid,sp)
    def paid(self,uid=1):
        p=self.pending(uid);self.assertTrue(self.b.payments.pre_checkout(self.query(p,uid))[0]);self.success(p,uid);return p
    def row(self,table): return self.c.execute('SELECT * FROM '+table).fetchone()
    def refund(self,p):
        rid=self.b.refunds.request(1,p['payment_id'],'fixture reason');self.b.admin.refund_start_review(99,rid);self.b.admin.refund_approve(99,rid);return rid

class Payments(Base):
    def test_invoice_pending_before_api(self):
        p=self.pending();self.assertEqual(p['status'],'PENDING');self.assertFalse(self.b.entitlements.has_premium(1));self.assertEqual(self.client.calls,[])
    def test_invoice_shape(self):
        p=self.pending();v=self.b.payments.invoice_params(p,self.row('billing_plan'));self.assertEqual(v['currency'],'XTR');self.assertEqual(v['prices'],[{'label':'AI Insider','amount':250}]);self.assertGreaterEqual(len(v['payload']),16)
    def test_invoice_reuse(self): self.assertEqual(self.pending()['payment_id'],self.pending()['payment_id'])
    def test_bad_payload(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),invoice_payload='forged'))[0])
    def test_missing_record(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),invoice_payload='x'*32))[0])
    def test_wrong_user(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),uid=2))[0])
    def test_wrong_currency(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),currency='USD'))[0])
    def test_wrong_amount(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),total_amount=249))[0])
    def test_bool_amount(self): self.assertFalse(self.b.payments.pre_checkout(self.query(self.pending(),total_amount=True))[0])
    def test_duplicate_precheckout(self):
        p=self.pending();q=self.query(p);self.assertTrue(self.b.payments.pre_checkout(q)[0]);n=self.c.total_changes;self.assertTrue(self.b.payments.pre_checkout(q)[0]);self.assertEqual(self.c.total_changes,n)
    def test_expired_precheckout(self):
        p=self.pending();self.t.days(1);self.assertFalse(self.b.payments.pre_checkout(self.query(p))[0])
    def test_success_activates(self): self.paid();self.assertTrue(self.b.entitlements.has_premium(1));self.assertEqual(self.row('billing_payment')['status'],'PAID')
    def test_duplicate_success(self):
        p=self.paid();n=self.c.total_changes;self.assertEqual(self.success(p)[0],Outcome.DUPLICATE);self.assertEqual(n,self.c.total_changes)
    def test_second_charge_review(self): p=self.paid();self.assertEqual(self.success(p,charge='other')[0],Outcome.REVIEW)
    def test_duplicate_charge_other_invoice(self):
        p=self.paid();q=self.pending(2);self.b.payments.pre_checkout(self.query(q,2));self.assertEqual(self.success(q,2,charge=f"fixture-charge-{p['payment_id']}")[0],Outcome.REVIEW);self.assertFalse(self.b.entitlements.has_premium(2))
    def test_no_precheckout_no_grant(self): self.assertEqual(self.success(self.pending())[0],Outcome.REVIEW);self.assertFalse(self.b.entitlements.has_premium(1))
    def test_success_wrong_user(self): p=self.pending();self.b.payments.pre_checkout(self.query(p));self.assertEqual(self.success(p,2)[0],Outcome.REVIEW)
    def test_success_wrong_currency(self): p=self.pending();self.b.payments.pre_checkout(self.query(p));self.assertEqual(self.success(p,currency='USD')[0],Outcome.REVIEW)
    def test_success_wrong_amount(self): p=self.pending();self.b.payments.pre_checkout(self.query(p));self.assertEqual(self.success(p,total_amount=1)[0],Outcome.REVIEW)
    def test_db_failure_rolls_back_then_retry(self):
        p=self.pending();self.b.payments.pre_checkout(self.query(p))
        with patch('aihbot.payments.apply_paid_period',side_effect=sqlite3.OperationalError('fixture')):
            with self.assertRaises(sqlite3.Error): self.success(p)
        self.assertEqual(self.row('billing_payment')['status'],'PENDING');self.assertEqual(self.c.execute('SELECT count(*) FROM billing_entitlement').fetchone()[0],0)
        self.assertEqual(self.success(p)[0],Outcome.ACTIVATED)
    def test_abandoned_idempotent(self): self.pending();self.t.days(1);self.assertEqual(self.b.payments.expire_pending(),1);self.assertEqual(self.b.payments.expire_pending(),0)
    def test_late_approved_receipt(self): p=self.pending();self.b.payments.pre_checkout(self.query(p));self.t.days(1);self.b.payments.expire_pending();self.assertEqual(self.success(p)[0],Outcome.ACTIVATED)
    def test_immutable_payment(self):
        self.paid()
        with self.assertRaises(sqlite3.IntegrityError): self.c.execute('DELETE FROM billing_payment')
        self.c.rollback()
    def test_snapshot_plan_price(self):
        p=self.pending();from dataclasses import replace
        from aihbot.plans import sync_plan
        sync_plan(self.c,replace(self.cfg,stars_price=300),self.t);self.assertEqual(p['total_amount'],250)

class Memberships(Base):
    def test_before_expiry_renewal(self):
        self.paid();end=self.b.memberships.get(1)['expires_at'];self.t.days(2);self.paid();self.assertEqual(self.b.memberships.get(1)['expires_at'],iso(parse(end)+dt.timedelta(days=30)))
    def test_after_expiry_renewal(self): self.paid();self.t.days(40);self.paid();self.assertEqual(self.b.memberships.get(1)['expires_at'],iso(self.t()+dt.timedelta(days=30)))
    def test_expiry_time_check_without_job(self): self.paid();self.t.days(30);self.assertFalse(self.b.entitlements.has_premium(1))
    def test_expiration_repeated(self): self.paid();self.t.days(30);self.assertEqual(self.b.memberships.run_expiration()['expired'],1);self.assertEqual(self.b.memberships.run_expiration()['expired'],0)
    def test_warning(self): self.paid();self.t.days(28);self.assertEqual(self.b.memberships.run_expiration()['expiring_soon'],1);self.assertEqual(self.b.memberships.run_expiration()['expiring_soon'],0)
    def test_cancellation_keeps_access(self): self.paid();self.assertTrue(self.b.memberships.cancel(1));self.assertTrue(self.b.entitlements.has_premium(1));self.assertFalse(self.b.memberships.cancel(1))
    def test_admin_grant(self): self.b.admin.grant(99,1,3,'fixture');self.assertTrue(self.b.entitlements.has_premium(1))
    def test_unauthorised_grant(self):
        with self.assertRaises(PermissionError): self.b.admin.grant(2,1,30,'fixture')
    def test_direct_service_unauthorised_grant(self):
        with self.assertRaises(PermissionError): self.b.memberships.grant(2,1,30,'fixture')
    def test_unauthorised_revoke(self):
        self.paid()
        with self.assertRaises(PermissionError): self.b.admin.suspend(2,1,'fixture')
    def test_suspend_reinstate(self): self.paid();self.b.admin.suspend(99,1,'fixture');self.assertFalse(self.b.entitlements.has_premium(1));self.b.admin.reinstate(99,1,'fixture');self.assertTrue(self.b.entitlements.has_premium(1))
    def test_other_user_cannot_cancel(self): self.paid();self.assertFalse(self.b.memberships.cancel(2));self.assertTrue(self.b.entitlements.has_premium(1))

class Access(Base):
    def test_no_access_without_payment(self): self.pending();self.assertEqual(self.b.provisioning.provision(1),('NOT_ENTITLED',None))
    def test_link_reused(self): self.paid();a=self.b.provisioning.provision(1);self.assertEqual(a,self.b.provisioning.provision(1));self.assertEqual(len(self.client.calls),1)
    def test_invite_api_failure_no_entitlement_loss(self):
        self.paid();self.client.fail['invite']=TelegramError('fixture',500)
        with self.assertRaises(TelegramError): self.b.provisioning.provision(1)
        self.assertTrue(self.b.entitlements.has_premium(1));self.assertEqual(self.row('billing_access_provisioning')['status'],'FAILED')
    def req(self,link,uid=1): return {'chat':{'id':-1001234567890},'from':{'id':uid},'invite_link':{'invite_link':link}}
    def test_join_correct_user(self): self.paid();_,l=self.b.provisioning.provision(1);self.assertEqual(self.b.provisioning.handle_join_request(self.req(l)),'APPROVE')
    def test_forwarded_link_rejected(self): self.paid();_,l=self.b.provisioning.provision(1);self.assertEqual(self.b.provisioning.handle_join_request(self.req(l,2)),'DECLINE')
    def test_expired_link_rejected(self): self.paid();_,l=self.b.provisioning.provision(1);self.t.days(1);self.assertEqual(self.b.provisioning.handle_join_request(self.req(l)),'DECLINE')
    def test_expired_removed(self): self.paid();self.client.inside[1]='member';self.t.days(31);self.assertEqual(self.b.provisioning.revoke(1),'REMOVED')
    def test_reconciliation_expired_inside(self): self.paid();self.client.inside[1]='member';self.t.days(31);self.b.memberships.run_expiration();r=self.b.provisioning.reconcile();self.assertEqual(r['findings'][0]['finding'],'EXPIRED_MEMBER_STILL_INSIDE')
    def test_reconciliation_missing(self): self.paid();self.assertEqual(self.b.provisioning.reconcile()['findings'][0]['finding'],'ACTIVE_MEMBER_NOT_IN_CHANNEL')
    def test_outbox_retry(self): self.paid();self.client.fail['invite']=TelegramError('fixture',500);r=self.b.outbox.run();self.assertEqual(r['retry'],1);self.assertTrue(self.b.entitlements.has_premium(1))
    def test_content_seam(self): self.paid();self.assertTrue(AccessPolicy(self.b.entitlements).can_read_full(1,'PREMIUM'));self.assertFalse(AccessPolicy(self.b.entitlements).can_read_full(2,'PREMIUM'))

class Refunds(Base):
    def test_complete_with_fixture_policy(self): p=self.paid();rid=self.refund(p);self.assertEqual(self.b.admin.refund_process(99,rid)['status'],'COMPLETED');self.assertFalse(self.b.entitlements.has_premium(1))
    def test_failure_keeps_access(self): p=self.paid();rid=self.refund(p);self.client.fail['refund']=TelegramError('fixture',400);self.assertEqual(self.b.admin.refund_process(99,rid)['status'],'FAILED');self.assertTrue(self.b.entitlements.has_premium(1))
    def test_unknown_not_completed(self): p=self.paid();rid=self.refund(p);self.client.fail['refund']=TelegramError('fixture',None);self.assertEqual(self.b.admin.refund_process(99,rid)['status'],'PROCESSING')
    def test_no_policy_no_refund(self):
        p=self.paid();rid=self.refund(p);self.b.refunds.entitlement_policy=None
        with self.assertRaises(RefundError): self.b.admin.refund_process(99,rid)
        self.assertEqual(self.client.calls,[])
    def test_duplicate_refund_refused(self):
        p=self.paid();self.refund(p)
        with self.assertRaises(RefundError): self.b.refunds.request(1,p['payment_id'],'again')
    def test_other_user_refund_refused(self):
        p=self.paid()
        with self.assertRaises(RefundError): self.b.refunds.request(2,p['payment_id'],'wrong')
    def test_unauthorised_process(self):
        p=self.paid();rid=self.refund(p)
        with self.assertRaises(PermissionError): self.b.refunds.process(2,rid)
    def test_duplicate_complete_refused(self):
        p=self.paid();rid=self.refund(p);self.b.admin.refund_process(99,rid)
        with self.assertRaises(RefundError): self.b.admin.refund_process(99,rid)

class Foundations(Base):
    def test_migration_idempotent(self): migrate(self.c);migrate(self.c);self.assertEqual(self.c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_audit_append_only(self):
        with self.assertRaises(sqlite3.IntegrityError): self.c.execute('DELETE FROM billing_audit_event')
        self.c.rollback()
    def test_no_payload_in_audit(self): p=self.paid();self.assertNotIn(p['telegram_payment_payload'],str(self.b.admin.audit_history(99)))
    def test_no_links_in_admin(self): self.paid();self.b.provisioning.provision(1);self.assertNotIn('https://t.me',str(self.b.admin.search_user(99,1)))
    def test_nested_transaction_rejected(self):
        self.c.execute("INSERT INTO bot_meta VALUES('fixture','1')")
        with self.assertRaises(RuntimeError):
            with tx(self.c): pass
        self.c.rollback()
    def test_live_config_blocked(self):
        with self.assertRaises(ConfigError): Config(token=TOKEN,premium=self.cfg).require_token()
    def test_paysupport_bot(self):
        d,cl,c,_=make(fixture=False);d.handle_update(msg(1,'/paysupport'));self.assertIn('Payment support',cl.sent[-1][1]);self.assertNotIn('payload',cl.sent[-1][1])
    def test_no_live_wiring(self):
        import inspect,aihbot.app
        self.assertNotIn('from .billing import',inspect.getsource(aihbot.app))

class TransportAndConfig(unittest.TestCase):
    def test_sensitive_methods_not_retried(self):
        from aihbot.telegram import TelegramClient
        import urllib.error
        calls=[]
        def fail(req,timeout): calls.append(req);raise urllib.error.URLError('fixture')
        c=TelegramClient(TOKEN,opener=fail,sleep=lambda _:None)
        for method in ['sendInvoice','answerPreCheckoutQuery','refundStarPayment','createChatInviteLink']:
            n=len(calls)
            with self.assertRaises(TelegramError): c.call(method)
            self.assertEqual(len(calls),n+1)
    def test_stars_fields_single_chat(self):
        from aihbot.telegram import TelegramClient
        c=TelegramClient(TOKEN)
        with patch.object(c,'call',return_value=True) as call:
            c.send_invoice(1,'Fixture','Fixture description','x'*32,'XTR',[{'label':'Fixture','amount':250}])
            self.assertEqual(call.call_args.args[1]['provider_token'],'')
            self.assertEqual(call.call_args.args[1]['start_parameter'],'premium')
    def test_precheckout_deadline_timeout(self):
        from aihbot.telegram import TelegramClient
        c=TelegramClient(TOKEN)
        with patch.object(c,'call',return_value=True) as call:
            c.answer_pre_checkout_query('fixture',False,'fixture rejection')
            self.assertEqual(call.call_args.kwargs['timeout'],8)
    def test_plan_config_no_default_price(self): self.assertIsNone(Config.from_env({}).premium)
    def test_half_configuration_rejected(self):
        with self.assertRaises(ConfigError): Config.from_env({'AIH_PREMIUM_CHANNEL_ID':'-1001234567890'})
    def test_missing_support_rejected(self):
        with self.assertRaises(ConfigError): Config.from_env({'AIH_PREMIUM_STARS_PRICE':'250','AIH_PREMIUM_CHANNEL_ID':'-1001234567890','AIH_ADMIN_USER_IDS':'99'})
    def test_config_validates_price(self):
        e={'AIH_PREMIUM_STARS_PRICE':'-1','AIH_PREMIUM_CHANNEL_ID':'-1001234567890','AIH_ADMIN_USER_IDS':'99','AIH_SUPPORT_CONTACT':'fixture'}
        with self.assertRaises(ConfigError): Config.from_env(e)
    def test_file_migration_preserves_user(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(pathlib.Path(d)/'fixture.db');c=open_db(path);UserService=__import__('aihbot.users',fromlist=['UserService']).UserService
            UserService(c).touch(42);migrate(c);c.close();c=open_db(path);migrate(c)
            self.assertEqual(UserService(c).get(42)['user_id'],42);self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');c.close()
