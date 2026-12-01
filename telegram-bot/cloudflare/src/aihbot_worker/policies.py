"""Static policy and support text. Honest placeholders where the owner has not decided anything yet. No legal guarantees."""

def about_text():
    return ("AI Intelligence Hub helps you find AI tools and practical workflows without wading through hype.\n\n"
            "How it works: tool information is researched from official sources, checked by a person, and only then shown here. "
            "If a fact has not been checked, the bot does not show it as a fact.")

def free_vs_premium_text():
    return ("Free: browse tools, categories and workflows that are open to everyone, search, free resources, and premium previews.\n"
            "Premium: full premium workflows, detailed reviews and resources. Premium access is not available through this bot yet.")

def membership_text():
    return ("Membership\n\n"
            "Free Explorer: the plan you are on. It includes discovery, search, public workflows, free resources and premium previews.\n\n"
            "AI Insider: a planned paid plan with daily curated discoveries, detailed reviews, workflow tutorials and a premium resource library.\n\n"
            "Status: paid membership cannot be bought yet. Price and payment method are not final, so nothing is listed here. "
            "This bot never asks for card details or passwords.")

def help_text():
    from . import fmt
    L = ["🧭 <b>AI Intelligence Hub help</b>", "",
         "<b>Find things</b>",
         "🔎 /search - search tools, e.g. /search image generators",
         "🗂 /categories - browse by category",
         "🧩 /workflows - practical workflows",
         "🆓 /free - free resources and free tools",
         "🔒 /premium - premium previews", "",
         "<b>Your account and support</b>",
         "🎟 /membership - membership information",
         "👤 /account - your preferences and data",
         "💬 /support - get help",
         "💳 /paysupport - payment help",
         "📄 /terms - how the service works", "",
         "✨ /start - welcome and main menu", "",
         "You can also just type what you are looking for."]
    return "\n".join(L)

def support_text(contact):
    dest = contact if contact else "not configured yet"
    return ("Support\n\n"
            f"Contact: {dest}\n\n"
            "Report incorrect information: send the tool name and what looks wrong to the support contact, with a link to the page that shows the correct fact.\n"
            "Account issues: the Account screen shows exactly what is stored and lets you delete it.\n"
            "Billing support: contact the support contact above. Paid membership is not enabled yet, so no payment is requested here.\n\n"
            "Please do not send passwords, login codes or payment details to anyone, including this bot.")

def terms_text():
    return ("How the service works (summary)\n\n"
            "AI Intelligence Hub (AI Insider): curated information about AI tools and workflows. Tool facts come from official sources, are checked by a person, "
            "and show when they were last verified. Check the official website before you pay for anything.\n\n"
            "Premium: 250 Telegram Stars for 30 days of access to the private Premium channel. One purchase is one 30-day period. No automatic renewal. "
            "We do not promise a number of posts or any income or career result. Access is personal: do not share your invite link or resell content.\n\n"
            "Payment is only in Telegram Stars, inside Telegram. We never ask for card details, passwords or login codes.\n\n"
            "Refunds: see /paysupport. Support: reply within 24 hours.\n\n"
            "Operator: an anonymous individual, \"M4vx\". The only contact is @M4vx_1 on Telegram; no legal name, country or email is published.\n\n"
            "Status: these terms are a plain summary and have NOT been reviewed by a lawyer. "
            "Nothing here removes a right you have under the law where you live.")

def refund_text():
    return ("Refunds for Premium (250 Stars per 30 days)\n\n"
            "Full refund if: you were charged twice for the same period; you paid and got no channel access within 24 hours and support could not fix it; "
            "a confirmed fault on our side stopped you using what you paid for and we could not fix it within 24 hours; we end the service before your period ends "
            "(unused full days); or the law where you live gives you a refund.\n\n"
            "Change of mind: contact us within 7 days of payment. We review each request. If you already used the Premium content we may refuse, unless the law says otherwise. "
            "If you did not, we normally refund.\n\n"
            "Paid back as Stars to your Telegram balance, through Telegram. Not to a card or bank. When we refund a period, access for that period ends. "
            "If you started a chargeback with Apple, Google or your bank, tell us: we do not refund the same purchase twice.\n\n"
            "If we refuse and you think that is wrong, you can report it to Telegram (Settings > Your Stars, copy the transaction id).\n\n"
            "NOT reviewed by a lawyer.")

def privacy_text():
    return ("We store your Telegram user id, when you first and last used the bot, your preferences, and anonymous usage counts. "
            "We do not store your messages or search text. You can delete your data from the Account screen.")


def payment_support_text(contact, billing_on=False):
    dest = contact or "not configured yet"
    head = ("Payment support\n\nContact: " + dest + " (reply within 24 hours)\n\n"
            "Ask about missing Premium access, failed or pending payments, duplicate charges, refund requests, expiry or the wrong Telegram account. "
            "Include your Telegram user ID and the date of the payment. Do not send passwords, login codes, OTPs or payment credentials.\n\n")
    tail = "" if billing_on else "Paid membership is not enabled yet. No payment is requested here.\n\n"
    return head + tail + refund_text()
