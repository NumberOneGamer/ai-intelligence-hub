"""Public-channel membership gate. A user must be a member of the public channel to use the bot.
Checked on EVERY use (getChatMember), so someone who joined and later left is blocked again until they rejoin.
The owner is exempt. /help /terms /support /paysupport stay reachable. If Telegram cannot answer the check, the user is NOT let in:
they see a "could not verify" screen and can press Verify to retry (owner decision 2026-12-01 19:12 Cairo).
The bot must be an admin of the channel for getChatMember to work (the production bot is: verified 2026-12-01)."""
from .telegram import TelegramError
from .ui import Button, Reply, kb, cb

MEMBER, NOT_MEMBER, UNKNOWN = "member", "not_member", "unknown"
EXEMPT_COMMANDS = {"help", "terms", "support", "paysupport"}
EXEMPT_MENUS = {"help", "support", "terms"}


class Gate:
    def __init__(self, client, channel_id, username, owner_id=None):
        self.client, self.channel_id, self.username, self.owner_id = client, channel_id, (username or "").lstrip("@"), owner_id

    @property
    def enabled(self):
        return bool(self.channel_id and self.username)

    async def check(self, uid):
        if not self.enabled or (self.owner_id and uid == self.owner_id):
            return MEMBER
        try:
            r = await self.client.call("getChatMember", {"chat_id": self.channel_id, "user_id": uid})
        except TelegramError:
            return UNKNOWN
        st = (r or {}).get("status")
        if st in ("creator", "administrator", "member") or (st == "restricted" and r.get("is_member")):
            return MEMBER
        return NOT_MEMBER if st in ("left", "kicked", "restricted") else UNKNOWN

    def screen(self, state):
        url = "https://t.me/" + self.username
        if state == UNKNOWN:
            text = ("<b>\U0001F512 Could not verify your membership</b>\n\n\u26A0\uFE0F Telegram did not answer the membership check. "
                    "\U0001F4E2 Make sure you have joined the public channel, then press Verify \u2705 to try again. \U0001F501")
        else:
            text = ("<b>\U0001F512 Join the public channel first</b>\n\n\U0001F916 To use the AI Intelligence Hub bot you need to be a member of the public channel. "
                    "\U0001F4E2 Join it, then press Verify \u2705")
        return Reply(text, kb([Button("Join the public channel", url=url)], [Button("Verify membership", "v")]), html=True)

    def blocked_screen_note(self):
        return "You are not a member of the public channel yet. Join it, then press Verify."
