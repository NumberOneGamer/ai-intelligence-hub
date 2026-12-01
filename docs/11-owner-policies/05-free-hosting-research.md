# 05 Free hosting for the bot: research and recommendation

**Status: research, 2026-12-01.** The owner asked what hosting means and set the budget to "free only"
([01](01-owner-answers-2026-12-01-monetisation-support-hosting.md), WhatsApp 01:54 Cairo). This document answers
what free means here, what the real limits are, and proposes one option. **Nothing was signed up for, created,
deployed or paid.** Every number below was read from the provider's own page on 2026-12-01 unless marked otherwise.

## What the bot needs

| Requirement | Why |
| --- | --- |
| A process that stays up 24/7 | The bot uses `getUpdates` long polling ([ADR 0012](../decisions/0012-bot-polling-transport.md), `telegram-bot/aihbot/app.py`). Polling has to ask Telegram constantly; it cannot sleep between requests |
| A disk that keeps its files | All four programs share one SQLite database file. A filesystem wiped on restart loses members, payments and content |
| Python 3.10+ and nothing else | Standard library only, no packages, no Docker required |
| $0 per month | Owner's answer: free only |
| Very little compute | A few MB of RAM and almost no CPU: one small process, SQLite, occasional Telegram calls |

That first line removes half the "free hosting" market. Most free tiers are built for web apps that answer HTTP
requests and may sleep when nobody calls them. A sleeping host cannot poll Telegram.

## Options, checked 2026-12-01

| Provider | What is free | Always on? | Persistent disk? | Card needed? | Main risk |
| --- | --- | --- | --- | --- | --- |
| **Oracle Cloud Always Free** | 2 AMD micro VMs (1/8 OCPU, 1 GB RAM each) **or** Ampere A1 2 OCPU / 12 GB in total; 200 GB block storage; 10 TB outbound per month; 20 GB object storage | Yes | Yes | Yes, credit or debit card that works as credit; prepaid and virtual cards refused | Idle instances may be reclaimed; sign-up and capacity failures |
| **Google Compute Engine free tier** | 1 `e2-micro` VM in `us-west1`, `us-central1` or `us-east1`; 30 GB standard disk; 1 GB outbound per month | Yes | Yes | Yes, billing account | Free trial ends after 90 days and resources stop unless the account is upgraded to paid billing; overage is billed |
| **Fly.io Free plan** | $1 credit with no card; **$5 of usage every month** once a card is added; up to 3 Machines | Yes | Volumes at $0.15/GB/month, paid from the credit | Yes, for the $5 allowance | A free allowance, not a free tier: usage above $5 is billed; the allowance can change |
| Render (free web service) | 750 instance hours/month | **No** | No (ephemeral filesystem) | No | Sleeps after 15 minutes without inbound traffic; SQLite lost on restart |
| Koyeb (free web service) | 1 service, 512 MB, 0.1 vCPU, 2 GB disk, Frankfurt or Washington DC | **No** | 2 GB, but the service scales to zero | Yes ($29 hold, plus a pro-rated Pro charge at sign-up) | Sleeps when idle; not free at sign-up in practice |
| Railway | $1 of usage/month without a card | **No** | No free volume | No for $1 | Sleeps after 5 to 10 minutes idle; the $1 runs out |
| Cloudflare Workers / Deno Deploy / Vercel Hobby | Request-based free tiers | Request only | No | Varies | Need a webhook rewrite and a different database; a code change |
| PythonAnywhere free | 1 web app | **No** | Limited | No | Free web apps expire monthly; always-on tasks are paid (secondary source, not re-read on their own page) |

Sources: [Oracle Free Tier](https://www.oracle.com/cloud/free/),
[Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm),
[Oracle regions](https://www.oracle.com/cloud/public-cloud-regions/),
[Google Cloud free tier](https://cloud.google.com/free/docs/free-cloud-features),
[Fly.io pricing](https://fly.io/docs/about/pricing/),
[Render free](https://render.com/docs/free),
[Koyeb pricing FAQ](https://www.koyeb.com/docs/faqs/pricing).

## The two real candidates

### Oracle Cloud Always Free

**What you get:** a normal Linux virtual machine that runs all the time, with a 50 GB boot disk by default and 1 GB
of RAM on the AMD micro shape. The bot needs about 50 MB. The database lives on the disk, so it survives restarts.
10 TB of outbound traffic a month is far more than a bot uses.

**Why it is genuinely free:** an Always Free account cannot be charged unless the owner upgrades it to Pay As You Go.
There is no overage bill to fear, unlike Google or Fly.

**Real risks, from Oracle's own pages:**

- **Idle reclamation.** Oracle "may" reclaim an Always Free instance when, over 7 days, CPU is below 20% (95th
  percentile), network is below 20%, and (on Arm shapes) memory is below 20%. A polling bot sits far below all three.
  A community report from July 2026 describes exactly this happening to a small app, with the boot volume surviving
  and a difficult re-provision because of capacity
  (https://www.reddit.com/r/oraclecloud/comments/1ulme2e/my_always_free_oracle_instance_got_idlereclaimed/ — community
  report, not official). **NOT VERIFIED:** how often this happens in practice, or whether a small keep-busy task
  reliably prevents it.
- **Capacity.** "Out of host capacity" when creating an instance is common for free shapes; the fix is to retry, try
  another availability domain, or wait.
- **Home region only.** Always Free resources must be in the account's home region, and the region cannot be changed
  later. There is no Oracle region in Egypt; the nearest are Jeddah, Dubai, Casablanca, Frankfurt and Madrid.
- **Sign-up friction.** A real credit or debit card that functions as credit is required; prepaid and virtual cards
  are refused. Accounts left idle for 30 days may be suspended.
- **Arm quota change.** Oracle's current documentation gives 2 OCPU / 12 GB for the A1 shape, not the 4 / 24 that
  older guides quote.

### Fly.io Free plan

**What you get:** a $5 monthly usage allowance on a personal organisation. An always-on `shared-cpu-1x` Machine with
256 MB costs $2.19 per 30 days, and a 1 GB volume for SQLite costs $0.15 a month, so a small bot fits inside the
allowance with room to spare. No idle reclamation: the Machine runs until you stop it.

**Risks:** it is an allowance, not a tier. A card is required for the $5, usage above it is billed, the allowance has
changed before, and a card on file means a misconfiguration can cost money. No free plan is a contract.

## Recommendation

**Start with Oracle Cloud Always Free, AMD micro shape, Ubuntu, home region Frankfurt (or Jeddah if Frankfurt
capacity fails). Keep Fly.io Free plan as the fallback if Oracle sign-up is refused or the instance is reclaimed.**

Why this order:

1. It is the only option that cannot produce a bill. With zero budget and no revenue yet, a surprise charge is worse
   than an outage.
2. It is a full machine with a real disk, which is what SQLite and long polling need. No code change.
3. The failure mode is known and recoverable: the VM can be reclaimed, the disk survives, and the bot can be rebuilt
   from the repo plus a database backup.

How to reduce the two real risks:

- **Backups:** a daily copy of the SQLite file to Oracle Object Storage (20 GB free) or to the owner's own machine.
  Without this, a reclaimed or broken VM means lost members and payments. The repo has no backup system today
  ([L-03](../10-final-audit-documentation/19-known-issues-and-technical-debt.md)).
- **Idle reclamation:** keep the machine visibly busy, for example a small scheduled job that uses about a fifth of
  one core for part of each hour, or run a second tiny service on the same VM. **NOT VERIFIED** that this prevents
  reclamation; treat it as a mitigation, not a guarantee. Check the instance monthly.
- **Monitoring:** one free uptime check (for example the provider's own alarm, or a free external pinger) that emails
  the owner when the bot stops answering. Without it, an outage is discovered by a paying member.

What I would not use for this bot: Render, Koyeb and Railway free tiers (they sleep, and SQLite is lost), serverless
platforms (webhook rewrite and a different database), PythonAnywhere free (expires monthly, no always-on tasks), and
"free bot hosting" sites that advertise 24/7 with no card (small unknown operators holding member data; none of them
can be checked from their own marketing page, and a member database is not something to hand to an unvetted host).

## If the owner ever pays

A paid VPS at roughly $4 to $6 a month removes the reclamation, capacity and sign-up problems at once. It is not the
recommendation today because the budget is zero and there is no revenue. Revisit when the first members pay.

## What setting it up would involve (not done)

1. Owner creates the Oracle account with his own card and identity; the assistant cannot do this for him.
2. Create one Always Free AMD micro VM, Ubuntu image, home region chosen once.
3. On the VM: install `python3`, clone the repo, set the environment variables (bot token from the vault, `AIH_DB`,
   channel ids), run the bot under `systemd` so it restarts on crash and boot.
4. Point `AIH_DB` at one file on the disk and schedule the daily backup.
5. Add the uptime check.
6. Test with the owner's own Telegram account first; nothing goes live for members until he says so.

No step above has been taken.

## NOT VERIFIED

- Whether Oracle will accept the owner's card and identity at sign-up from Egypt.
- How often Oracle actually reclaims a small Always Free instance, and whether a keep-busy job prevents it.
- Oracle's current A1 availability in the regions near Egypt.
- Fly.io's $5 free allowance persisting; free allowances change.
- Railway and PythonAnywhere figures come from a secondary round-up, not their own pages, and were not re-checked.
- Latency from Frankfurt or Jeddah to Telegram's API for a polling bot; not measured.


> Phase 11 update (2026-12-01): a Cloudflare Python Workers + D1 build now exists in `telegram-bot/cloudflare/` (partial, not deployed, CPU limit unverified). See `docs/hosting/`. The hosting choice is still the owner's.
