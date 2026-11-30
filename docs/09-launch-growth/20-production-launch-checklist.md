# 20 Production launch checklist

Do not tick a box without evidence. Today every box is open. "Evidence" means a dated note or test result in docs/09-launch-growth.

## Security and billing
- [ ] L-01 durable receipt inbox, `pre_checkout_query` and `successful_payment` handlers, offset advanced only after durable save
- [ ] L-02 worker lease
- [ ] L-03 expiration worker scheduled and alerted
- [ ] L-04 recovery for ambiguous refund and provisioning calls
- [ ] L-06 migrations validated on a copy of real data
- [ ] No open P0 or P1; P8-F09 and others decided
- [ ] Real minimal Stars end-to-end test approved by owner and recorded
- [ ] Refund flow implemented to the confirmed policy
## Access
- [ ] Premium join flow tested live with a test account
- [ ] Public and Premium channel separation verified live
- [ ] Revocation at expiry tested
## Content
- [ ] Minimum verified inventory (doc 04), owner-approved posts
- [ ] Premium sample ready
## Legal and policy
- [ ] Terms and privacy reviewed by a qualified person, placeholders filled
- [ ] OD-02, 06, 07, 08, 11, 12, 14 decided
## Support
- [ ] `AIH_SUPPORT_CONTACT` set; `/support` placeholder replaced
- [ ] Playbook (doc 12) dry-run
## Operations
- [ ] Host chosen, services supervised, restart tested
- [ ] Backup, off-host copy and restore rehearsed
- [ ] Logs and health check watched; alert path works
- [ ] Dashboard behind TLS, owner id set
## Marketing
- [ ] Copy in doc 07 re-checked against live features (section 11)
- [ ] Owner approves each public post, and every community post after reading rules
## Authorization
- [ ] Owner's dated message authorizing the named stage
