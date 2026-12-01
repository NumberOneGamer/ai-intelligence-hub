# 04 Privacy policy: DRAFT, not legal advice, not lawyer-reviewed

**Status: draft, 2026-12-01.** Written at the owner's request. **Not legal advice; no lawyer has reviewed it.**
It must not be published until a qualified person checks it and the owner fills the placeholders. It is meant to
replace the default Telegram Standard Bot Privacy Policy, which applies to bots that publish none
(https://telegram.org/privacy-tpa/). Under the Bot Platform Developer Terms §4, a bot that publishes its own policy
must register it in @BotFather, and its own policy then takes precedence.

The data list below is taken from the code and ADRs, not invented: user data is minimised by
[ADR 0011](../decisions/0011-bot-user-data-minimisation.md) and described in
[bot privacy doc](../04-telegram-bot-core/07-user-data-and-privacy.md).

---

## Privacy notice: AI Intelligence Hub

**Last updated: [date]. Version: draft.**

### 1. Who is responsible

`[legal name]`, `[country]`, contact `[contact email]` and @M4vx_1 ("we"). We run the Telegram bot
@AI_lntelligence_Bot and the private "AI Intelligence Hub Premium" channel. Telegram is a separate company: your use
of Telegram is covered by Telegram's own privacy policy, and Telegram is not responsible for what we do with the data
we receive through the bot.

### 2. What we collect

| Data | When | Why |
| --- | --- | --- |
| Telegram user id, first name, last name, username, interface language | When you start or use the bot | To know who you are, give access, answer you |
| First and last interaction time, onboarding state, your in-bot preferences (for example language or which menu you chose) | When you use the bot | To run the bot and remember your settings |
| Payment record: Telegram payment charge id, Stars amount, plan and period, timestamps, payment status, refund status, the Telegram id Telegram reports as payer | When you buy | To deliver access, handle refunds, prevent double charges, keep accounts |
| Messages you send to the bot or to @M4vx_1 | When you send them | To answer you. The bot does not save your message text; the Telegram chat itself keeps it |

**What we do not collect:** your phone number, your contacts, your location, card or bank details (Telegram and the
app stores handle payment), passwords, one-time codes, or your message history with other people. We do not run
third-party advertising or tracking SDKs.

### 3. Why we use it, and on what legal basis

- **To perform our contract with you:** giving Premium access, delivering what you paid for, handling refunds.
- **Our legitimate interests:** keeping the service secure, stopping abuse and duplicate charges, answering support,
  understanding in aggregate how the bot is used. We use only what is needed for that.
- **Legal obligations:** keeping payment records where tax or accounting law requires it.
- **Consent:** only where we ask for it separately. You can withdraw consent at any time; that does not affect what
  happened before.

### 4. Who sees your data

- **Us**, the operator(s). Access is limited to the owner.
- **Telegram**, as the platform that carries the bot and processes Stars payments.
- **Our hosting provider** `[provider to be named when hosting is chosen]`, which stores the bot's database.
- **Nobody else.** We do not sell data, we do not share it for advertising, and we do not give it to other members.

If we ever use a contractor or a new service that touches this data, this notice is updated first.

### 5. Where the data is stored

The bot's database runs on `[hosting provider, region]`, outside `[owner country]` / inside the EU `[choose]`. Where
data leaves your country, we rely on `[legal mechanism, for example standard contractual clauses]`. `[Legal review
required.]`

### 6. How long we keep it

| Data | Retention |
| --- | --- |
| Account data (Telegram id, name, preferences, interaction times) | Until you ask us to delete it, or 12 months after your last interaction |
| Payment and refund records | Kept as a minimal billing record even if you delete your account (owner-approved 2026-12-01); the exact period is `[to be set with an accountant; often 5 to 10 years for tax]` |
| Support conversations | `[period]` |

Deleting your account data does not delete the minimum payment record we must keep. We tell you when that applies.

### 7. Security

Access to the database and the server is limited to the owner. Bot and server credentials are kept in a password
manager, not in the code. `[Known gaps at this draft date: no automated backups, no monitoring, no encryption beyond
the provider's defaults.]` If a breach affects your data, we tell you and the relevant authority where the law
requires it.

### 8. Your rights

Depending on where you live, you may ask us to: show you the data we hold about you, correct it, delete it, restrict
or object to how we use it, give you a copy in a portable format, or withdraw consent. Send the request with
`/paysupport` in the bot, to @M4vx_1, or to `[contact email]`. We answer within 30 days. We may need to confirm the
request comes from the account owner. You can also complain to your local data-protection authority.

### 9. Children

The service is for adults. You must be at least 18, or the age of majority where you live, to buy a membership.
`[Owner to confirm the minimum age.]` We do not knowingly collect data from children; if we learn we have, we delete it.

### 10. Changes

We publish the current version with the service and note the date. Material changes are announced in the bot before
they apply to a new purchase.

### 11. Contact

`[legal name]`, `[country]`. Support: @M4vx_1 or `/paysupport`. Email: `[contact email]`.

---

## What still has to happen before this notice can be published

- Fill: legal name, country, contact email, hosting provider and region, retention periods, minimum age.
- Decide the international-transfer mechanism; legal review of GDPR/UK GDPR and Egyptian data-protection duties.
- Register the policy in @BotFather (Bot Platform Developer Terms §4) and link it from `/paysupport` and the bot's
  start message. **Not built.**
- Make it reachable at a stable public URL. The repo is public today; the owner plans to make it private later, so a
  separate page will be needed.

**NOT VERIFIED:** every legal statement here is a draft by an assistant. No lawyer has reviewed it. The retention
periods, the transfer mechanism and the Egyptian-law position are placeholders, not findings.
