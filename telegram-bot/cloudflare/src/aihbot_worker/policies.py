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
    return ("AI Intelligence Hub help\n\n"
            "/start  welcome and main menu\n/search  search tools, e.g. /search image generators\n/categories  browse by category\n"
            "/workflows  practical workflows\n/free  free resources and free tools\n/premium  premium previews\n"
            "/membership  membership information\n/account  your preferences and data\n/support  get help\n/paysupport  payment help\n/terms  how the service works\n\n"
            "You can also just type what you are looking for.")

def support_text(contact):
    dest = contact if contact else "not configured yet"
    return ("Support\n\n"
            f"Contact: {dest}\n\n"
            "Report incorrect information: send the tool name and what looks wrong to the support contact, with a link to the page that shows the correct fact.\n"
            "Account issues: the Account screen shows exactly what is stored and lets you delete it.\n"
            "Billing support: [placeholder, no billing exists yet and no billing support destination is configured]\n\n"
            "Please do not send passwords, login codes or payment details to anyone, including this bot.")

def terms_text():
    return ("How the service works\n\n"
            "Tool information is gathered from official sources and may change after we check it. Every fact shows when it was last verified. "
            "Check the official website before you pay for anything.\n"
            "Editorial previews, if shown, are labelled as not verified.\n"
            "Some workflows are documented but not tested. They say so.\n\n"
            "Formal Terms of Service and Privacy Policy are not published yet. This text is a plain summary, not a legal agreement.")

def privacy_text():
    return ("We store your Telegram user id, when you first and last used the bot, your preferences, and anonymous usage counts. "
            "We do not store your messages or search text. You can delete your data from the Account screen.")


def payment_support_text(contact):
    dest = contact or "not configured yet; paid membership is unavailable"
    return ("Payment support\n\nContact: " + dest + "\n\n"
            "Ask about missing Premium access, failed or pending payments, duplicate charges, refund requests, "
            "expiration or the wrong Telegram account. Include your Telegram user ID and the date of the payment. "
            "Do not send passwords, login codes, OTPs or payment credentials. "
            "The merchant handles purchase disputes; Telegram support cannot resolve purchases made through this bot.\n\n"
            "Paid membership is not enabled. No payment is requested here.")
