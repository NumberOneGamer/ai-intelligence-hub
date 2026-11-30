# 06 Premium channel provisioning

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Official references:
- https://core.telegram.org/bots/api/methods/createchatinvitelink.md
- https://core.telegram.org/bots/api/types/chatinvitelink.md
- https://core.telegram.org/bots/api/methods/getchatmember.md
- https://core.telegram.org/bots/api/methods/unbanchatmember.md
- https://core.telegram.org/bots/api/types/chatmemberupdated.md

Transport methods implemented: createChatInviteLink, revokeChatInviteLink, approveChatJoinRequest, declineChatJoinRequest, getChatMember, banChatMember, unbanChatMember. Additional method details were not independently fetched for every wrapper; their real behavior is NOT VERIFIED.

Proposed policy: expiring creates_join_request links. member_limit must be omitted with this flag. Approval requires the same Telegram ID the link was issued to and a current entitlement. A forwarded link alone admits nobody. Duplicate provisioning reuses a live stored link. No permanent link is published. Link values are stored only for revocation, masked from normal admin views and never logged.

Removal uses ban then unban(only_if_banned). A failed unban can be retried when status is kicked. Channel administrators/owner are not removed. Startup-rights checker expects an administrator with can_invite_users and can_restrict_members; it is not wired to startup.

Reconciliation compares getChatMember for known membership/provisioning users and detected unentitled joins. It reports active missing, expired/refunded inside, or unauthorized join. The Bot API cannot enumerate all channel members here, so unknown silent members cannot be guaranteed detected. Default limit is 200 and no cursor is implemented. There is no automatic reconcile scheduler.

Limitations: single worker only; no concurrency lease; API success followed by a DB write failure may orphan an expiring join-request link or duplicate an external action. It still cannot admit a user without a recorded bound link. Duplicate joins, expired-link cleanup after approval, race handling across simultaneous workers and full recovery need work before deployment.
