# 17 Owner answers: channels, editors, publishing switch, Phase 4 acceptance

Source: the owner's WhatsApp reply on 2026-12-01 at 01:01 Cairo (Arabic), answering four numbered items. Recorded by the assistant.

| Item | Owner answer | Recorded as |
|------|--------------|-------------|
| D6-13 editors | "Me only" | Sole editor and approver is the owner. His numeric Telegram id still has to go into `AIH_ADMIN_USER_IDS`. NOT VERIFIED: the id has not been supplied. |
| Phase 4 acceptance | "Accept" | Phase 4 is formally ACCEPTED by the owner on 2026-12-01. ADRs 0009 to 0012 stay as they are until he answers them one by one. |
| D6-12 publishing | "Enable" | Real publishing is authorized. It is an environment switch (`AIH_PUB_ENABLED=true`), not a committed setting, and the repo default stays `false`. Enabling it is not a post. No message goes to either channel without the owner's separate OK for that specific post. |
| Repo visibility | "When we finish, there are still other phases" | Repo stays public until the remaining phases are done. The owner will switch it to private then. |

## D6-11 channels (verified read-only, 2026-12-01)

- Public channel: `@ai_intelligence_hub`, title "AI Intelligence Hub", numeric id `-1005686197122`.
- Premium channel: private, title "AI Intelligence Hub Premium". Its numeric id was verified but is kept out of the repo, like the invite link. It goes only in the real environment as `AIH_PUB_PREMIUM_CHANNEL_ID`.
- Bot: `@AI_lntelligence_Bot`. Administrator in both channels with post, invite and ban rights, read through the Bot API (`getChat`, `getChatMember`). Nothing was sent or changed.
- The bot token is in the owner's vault, never in git. The Premium invite link is never stored in the repo or docs.

## What is not done

- No real post was sent. No end-to-end publish test against the real channels was run (NOT VERIFIED).
- The switch is not set anywhere persistent: no deployment host exists yet.
- Terms and privacy (doc 15) still need legal review before paid launch.
