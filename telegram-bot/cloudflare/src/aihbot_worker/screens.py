"""Controller: turns a request (user id + intent) into a Reply by calling services. All user-visible wording lives here and in
policies.py. Handlers call these methods and contain no business logic."""
from . import policies, taxonomy
from .content import (PRICING_LABEL, RESOURCE_LABEL, PREVIEW_LABEL, PRICING_FILTERS, ContentService)
from .search import SearchService
from .ui import Button, Reply, cb, fit, home_row, kb, pager_row

EMPTY_LIBRARY = ("The tool library is being prepared.\n\n"
                 "Nothing is listed yet because no tool has passed human verification and editorial approval. "
                 "AI Intelligence Hub does not show unchecked facts or placeholder tools.")
KIND_TITLE = {"featured": "Featured tools", "recent": "Recently verified tools", "free": "Free tools", "freemium": "Tools with a free plan",
              "oss": "Open source tools", "recommended": "Recommended for you", "popular": "Popular categories"}


def _date(s):
    return (s or "")[:10] or "unknown"


class Screens:
    def __init__(self, content, search, users, analytics, nav, support_contact="", billing_ready=False):
        self.content, self.search_svc, self.users, self.an, self.nav = content, search, users, analytics, nav
        self.support, self.billing_ready = support_contact, billing_ready

    # ---------- entry and menu ----------
    async def start(self, uid, is_new):
        if is_new:
            self.an.record("bot_started", uid)
        text = ("AI INTELLIGENCE HUB\nCurated AI tools. Practical workflows. Real productivity.\n\n"
                f"{policies.about_text()}\n\n{policies.free_vs_premium_text()}")
        return Reply(fit(text), kb([Button("Start exploring", "h")], [Button("Discover tools", cb("m", "discover")), Button("Search", cb("m", "help"))]))

    async def home(self, uid, from_button=False):
        if from_button and await self.users.mark_onboarded(uid):
            self.an.record("onboarding_completed", uid)
        self.nav.set_back(uid, "h")
        return Reply("AI INTELLIGENCE HUB\nWhat would you like to do? You can also type what you are looking for.", kb(
            [Button("Discover Tools", cb("m", "discover")), Button("Browse Categories", cb("m", "cats"))],
            [Button("Practical Workflows", cb("m", "wf")), Button("Free Resources", cb("m", "free"))],
            [Button("Premium Preview", cb("m", "prem")), Button("Membership", cb("m", "mem"))],
            [Button("Account", cb("m", "acct")), Button("Help & Support", cb("m", "support"))]))

    async def menu(self, uid, name):
        table = {"discover": self.discover_menu, "cats": self.categories, "wf": lambda u: self.workflow_list(u, "all", 1),
                 "free": self.free_menu, "prem": lambda u: self.premium_list(u, 1), "mem": self.membership, "acct": self.account,
                 "help": self.help, "support": self.support_screen, "terms": self.terms}
        return await table[name](uid)

    async def help(self, uid):
        return Reply(fit(policies.help_text()), kb(home_row()), html=True)

    async def terms(self, uid):
        self.an.record("support_opened", uid, topic="terms")
        return Reply(fit(policies.terms_text() + "\n\n" + policies.privacy_text()), kb(home_row()))

    async def support_screen(self, uid):
        self.an.record("support_opened", uid, topic="support")
        return Reply(fit(policies.support_text(self.support)), kb([Button("How it works", cb("m", "terms")), Button("Help", cb("m", "help"))], home_row()))

    async def paysupport(self, uid):
        return Reply(fit(policies.payment_support_text(self.support, self.billing_ready)), kb(home_row()))

    async def membership(self, uid):
        self.an.record("support_opened", uid, topic="membership")
        text = policies.membership_text()
        if self.billing_ready:
            text = ("Membership\n\nFree Explorer: the plan you are on (discovery, search, public workflows, free resources, previews).\n\n"
                    "AI Premium: paid with Telegram Stars. Send /membership to see the price and pay. This bot never asks for card details or passwords.")
        return Reply(fit(text), kb([Button("Premium preview", cb("m", "prem"))], home_row()))

    async def unknown_command(self, uid):
        return Reply("That command is not available. Here is what the bot can do.\n\n" + policies.help_text(), kb(home_row()), html=True)

    async def invalid_callback(self, uid):
        return Reply("That button is no longer valid. Please start again from the menu.", kb(home_row()))

    async def error(self, uid=None):
        return Reply("Something went wrong on our side. Please try again in a moment.", kb(home_row()))

    def rate_limited(self):
        return "You are going a bit fast. Please wait a few seconds."

    # ---------- discovery ----------
    async def discover_menu(self, uid):
        self.nav.set_back(uid, cb("m", "discover"))
        if await self.content.count_tools() == 0:
            return Reply(fit(EMPTY_LIBRARY), kb([Button("Workflows", cb("m", "wf")), Button("Free resources", cb("m", "free"))], [Button("Membership", cb("m", "mem"))], home_row()))
        return Reply("Discover tools", kb(
            [Button("Featured", cb("d", "featured", 1)), Button("Recently verified", cb("d", "recent", 1))],
            [Button("Free", cb("d", "free", 1)), Button("Free plan", cb("d", "freemium", 1)), Button("Open source", cb("d", "oss", 1))],
            [Button("Recommended for you", cb("d", "recommended", 1)), Button("Popular categories", cb("d", "popular", 1))],
            [Button("By use case", cb("d", "usecase", 1)), Button("Categories", cb("m", "cats"))], home_row()))

    async def discover(self, uid, kind, page):
        if await self.content.count_tools() == 0:
            return await self.discover_menu(uid)
        if kind == "popular":
            pop = await self.content.popular_categories()
            if not pop:
                return await self.discover_menu(uid)
            return Reply("Popular categories", kb(*[[Button(f"{taxonomy.label(s)} ({n})", cb("c", s, "all", 1))] for s, n in pop[:8]], [Button("Back", cb("m", "discover"))], home_row()))
        if kind == "usecase":
            tags = await self.content.use_case_tags()
            if not tags:
                return Reply("No use cases are listed yet. Try Browse Categories or search.", kb([Button("Back", cb("m", "discover"))], home_row()))
            return Reply("Pick a use case", kb(*[[Button(t.replace("-", " ").capitalize() + f" ({n})", cb("u", t, 1))] for t, n in tags[:10]], [Button("Back", cb("m", "discover"))], home_row()))
        pg = await self.content.list_tools(kind, page, preferred_categories=await self.users.categories(uid), preferred_pricing=await self.users.pricing(uid))
        here = cb("d", kind, pg.page)
        if kind == "recommended" and not pg.items and not await self.users.categories(uid) and await self.users.pricing(uid) == "any":
            return Reply("Choose a few categories in your account and recommendations will appear here.", kb([Button("Choose categories", cb("a", "cats"))], [Button("Back", cb("m", "discover"))], home_row()))
        return await self._tool_list(uid, KIND_TITLE[kind], pg, lambda p: cb("d", kind, p), here, back=cb("m", "discover"),
                               empty="Nothing matches yet. Try another list or search.")

    async def _tool_list(self, uid, title, pg, make, here, back, empty, extra_rows=()):
        self.nav.set_back(uid, here)
        if not pg.items:
            return Reply(f"{title}\n\n{empty}", kb(*extra_rows, [Button("Back", back)], home_row()))
        lines = [f"{title} ({pg.total})", ""]
        for i, c in enumerate(pg.items, 1):
            lines.append(f"{i}. {c.name} | {PRICING_LABEL[c.pricing_model]}\n   {c.summary}")
        rows = [[Button(c.name, cb("t", c.slug))] for c in pg.items]
        return Reply(fit("\n".join(lines)), kb(*extra_rows, *rows, pager_row(make, pg.page, pg.pages), [Button("Back", back)], home_row()))

    async def use_case(self, uid, tag, page):
        pg = await self.content.list_tools("all", page, tag=tag)
        return await self._tool_list(uid, "Use case: " + tag.replace("-", " "), pg, lambda p: cb("u", tag, p), cb("u", tag, pg.page), cb("d", "usecase", 1), "No tools for this use case.")

    async def tool(self, uid, slug):
        d = await self.content.tool_detail(slug)
        back = await self.nav.back(uid)
        if d is None:
            return Reply("That tool is not available any more. It may have been withdrawn for review.", kb([Button("Back", back)], home_row()))
        self.an.record("tool_viewed", uid, category=d.card.category)
        L = [d.card.name, f"{taxonomy.label(d.card.category)} | {PRICING_LABEL[d.card.pricing_model]}"]
        if d.developer: L.append(f"By {d.developer}")
        L += [f"Last verified: {_date(d.card.last_verified)}", "", d.description]
        def block(title, items):
            if items: L.extend(["", title] + [f"- {x}" for x in items])
        block("Key features:", d.features)
        block("Pricing:", d.pricing)
        if d.free_plan: L.extend(["", f"Free plan: {d.free_plan}"])
        block("Free plan limits:", d.limitations)
        if d.open_source: L.extend(["", f"Open source: {d.open_source}"])
        block("Integrations:", d.integrations)
        if d.use_cases: L.extend(["", "Use cases: " + ", ".join(d.use_cases)])
        if d.subcategory: L.extend(["", "Subcategory: " + taxonomy.sub_label(d.subcategory)])
        if d.rating: L.extend(["", f"Editorial rating: {d.rating['score']}/5 (rated {_date(d.rating['rated_at'])})"])
        block("Related workflows:", [w.title for w in d.workflows])
        L.extend(["", "Every fact above was checked by a person against official sources on the date shown. Prices and limits change, so confirm on the official site.", f"Official website: {d.website}"])
        rows = [[Button("Official website", url=d.website)]]
        rows += [[Button(w.title[:50], cb("w", w.slug))] for w in d.workflows]
        return Reply(fit("\n".join(L)), kb(*rows, [Button("Back", back)], home_row()))

    # ---------- categories ----------
    async def categories(self, uid):
        counts = await self.content.category_counts()
        self.nav.set_back(uid, cb("m", "cats"))
        rows = [[Button(f"{label} ({counts.get(slug, 0)})", cb("c", slug, "all", 1))] for slug, label in taxonomy.categories()]
        note = "" if sum(counts.values()) else "\n\nNo tools are listed yet. The library is being prepared."
        return Reply(fit("Browse categories" + note), kb(*rows, home_row()))

    async def category(self, uid, cat, pf, page):
        self.an.record("category_opened", uid, category=cat)
        pg = await self.content.list_tools("all", page, category=cat, pricing=pf)
        filt = [Button(("* " if pf == k else "") + lbl, cb("c", cat, k, 1)) for k, lbl in (("all", "All"), ("free", "Free"), ("freemium", "Free plan"), ("oss", "Open source"))]
        empty = "No tools in this category yet." if pf == "all" else "No tools match this filter."
        return await self._tool_list(uid, taxonomy.label(cat), pg, lambda p: cb("c", cat, pf, p), cb("c", cat, pf, pg.page), cb("m", "cats"), empty, extra_rows=(filt,))

    # ---------- search ----------
    async def search(self, uid, raw, page=1):
        res = await self.search_svc.search(raw, page)
        if res is None:
            return Reply("Please type at least two characters, for example: free image generators.", kb(home_row()))
        q = self.search_svc.parse(raw)[0]
        self.nav.set_search(uid, q)
        self.an.record("search_performed", uid, result_count=res.total, query_length=len(q))
        if await self.content.count_tools() == 0:
            return Reply(fit(EMPTY_LIBRARY), kb(home_row()))
        return await self._tool_list(uid, f'Results for "{q}"', res, lambda p: cb("s", p), cb("s", res.page), "h",
                               "No tools matched. Try fewer words, a category name, or Browse Categories.")

    async def search_page(self, uid, page):
        q = await self.nav.search(uid)
        if not q:
            return Reply("This search has expired. Please type your search again.", kb(home_row()))
        return await self.search(uid, q, page)

    # ---------- workflows ----------
    async def workflow_list(self, uid, cat, page):
        pg = await self.content.list_workflows(page, None if cat == "all" else cat)
        here = cb("wl", cat, pg.page)
        self.nav.set_back(uid, here)
        filt = [[Button(label[:24], cb("wl", slug, 1))] for slug, label in taxonomy.categories()][:0]
        if not pg.items:
            return Reply("Practical workflows\n\nNo workflows are published yet. Workflows appear only after their tools are verified and an editor approves them.",
                         kb([Button("Browse categories", cb("m", "cats"))], home_row()))
        L = [f"Practical workflows ({pg.total})", ""]
        for i, w in enumerate(pg.items, 1):
            L.append(f"{i}. {w.title} | {w.difficulty.title()}{' | Premium' if w.access == 'PREMIUM' else ''}\n   {w.summary}")
        rows = [[Button(w.title[:50], cb("w", w.slug))] for w in pg.items]
        return Reply(fit("\n".join(L)), kb(*rows, pager_row(lambda p: cb("wl", cat, p), pg.page, pg.pages), home_row()))

    async def workflow(self, uid, slug):
        v = await self.content.get_workflow(slug, uid)
        back = await self.nav.back(uid)
        if v is None:
            return Reply("That workflow is not available any more.", kb([Button("Back", back)], home_row()))
        self.an.record("workflow_viewed", uid, access=v.card.access, full=v.full)
        L = [v.card.title, f"{v.card.difficulty.title()} | {taxonomy.label(v.card.category)}", v.executed_note, "", "Problem: " + v.problem, "Outcome: " + v.outcome]
        if v.audiences: L.append("For: " + ", ".join(a.lower() for a in v.audiences))
        if v.tools: L.append("Tools: " + ", ".join(f"{n} ({r.lower()})" for n, r in v.tools))
        if v.accounts: L.append("Accounts needed: " + "; ".join(str(a.get("note", a)) if isinstance(a, dict) else str(a) for a in v.accounts))
        if v.time: L.append("Time: " + v.time)
        L.append("Cost: " + v.cost)
        L.append(f"Verification: {v.verification.replace('_', ' ').lower()}")
        for title, items in (("Limitations:", v.limitations), ("Alternatives:", v.alternatives)):
            if items: L.extend(["", title] + [f"- {x if isinstance(x, str) else x.get('text', x.get('why', ''))}" for x in items])
        rows = []
        if v.full:
            L.extend(["", "Steps:"])
            for pos, t, ins, res in v.steps:
                L.append(f"{pos}. {t}\n   {ins}\n   You should see: {res}")
        else:
            self.an.record("premium_preview_opened", uid, kind="WORKFLOW")
            L.extend(["", f"This is a premium workflow with {v.step_count} steps. The steps are not available through this bot yet.", "Membership cannot be bought yet."])
            rows.append([Button("Membership info", cb("m", "mem"))])
        return Reply(fit("\n".join(L)), kb(*rows, [Button("Back", back)], home_row()))

    # ---------- free resources ----------
    async def free_menu(self, uid):
        self.nav.set_back(uid, cb("m", "free"))
        return Reply("Free resources\n\nFree means different things, so each item says which kind it is: completely free, free tier with limits, free trial, or open source.",
                     kb([Button("Free tools", cb("d", "free", 1)), Button("Free plans", cb("d", "freemium", 1))], [Button("Open source tools", cb("d", "oss", 1))],
                        [Button("Learning and tutorials", cb("r", "all", 1)), Button("Templates", cb("r", "TEMPLATE", 1))], home_row()))

    async def resources(self, uid, kind, page):
        pg = await self.content.list_resources(None if kind == "all" else kind, page)
        self.nav.set_back(uid, cb("r", kind, pg.page))
        if not pg.items:
            return Reply("Free resources\n\nNo resources are published yet. Each one will show its source and when it was checked.", kb([Button("Back", cb("m", "free"))], home_row()))
        L = [f"Free resources ({pg.total})", ""]
        rows = []
        for i, r in enumerate(pg.items, 1):
            L.append(f"{i}. {r.title} | {RESOURCE_LABEL[r.kind]}\n   {r.summary}\n   Source: {r.source_note}\n   Status: {r.verification.replace('_', ' ').lower()}"
                     + (f", checked {_date(r.verified_at)}" if r.verified_at else "") + f"\n   {r.url}")
            rows.append([Button(r.title[:50], url=r.url)])
        return Reply(fit("\n".join(L)), kb(*rows, pager_row(lambda p: cb("r", kind, p), pg.page, pg.pages), [Button("Back", cb("m", "free"))], home_row()))

    # ---------- premium preview ----------
    async def premium_list(self, uid, page):
        self.an.record("premium_preview_opened", uid, kind="LIST")
        pg = await self.content.list_previews(page)
        prem = await self.content.premium_workflow_cards()
        self.nav.set_back(uid, cb("pl", pg.page))
        if not pg.items and not prem:
            return Reply(fit("Premium preview\n\nNo previews are published yet.\n\n" + policies.free_vs_premium_text()), kb([Button("Membership", cb("m", "mem"))], home_row()))
        L = ["Premium preview", "Previews show what premium offers. Full premium material is not available through this bot yet.", ""]
        rows = []
        for i, p in enumerate(pg.items, 1):
            L.append(f"{i}. {p.title} | {PREVIEW_LABEL[p.kind]}")
            rows.append([Button(p.title[:50], cb("pv", p.preview_id))])
        if pg.page == 1:
            for w in prem[:3]:
                L.append(f"- {w.title} | premium workflow")
                rows.append([Button(w.title[:50], cb("w", w.slug))])
        return Reply(fit("\n".join(L)), kb(*rows, pager_row(lambda p: cb("pl", p), pg.page, pg.pages), [Button("Membership", cb("m", "mem"))], home_row()))

    async def preview(self, uid, preview_id):
        p = await self.content.get_preview(preview_id)
        if p is None:
            return Reply("That preview is not available any more.", kb([Button("Back", cb("pl", 1))], home_row()))
        self.an.record("premium_preview_opened", uid, kind=p.kind)
        return Reply(fit(f"{p.title}\n{PREVIEW_LABEL[p.kind]}\n\n{p.teaser}\n\nThis is a preview only. Full premium material is not available through this bot yet."),
                     kb([Button("Membership", cb("m", "mem"))], [Button("Back", cb("pl", 1))], home_row()))

    # ---------- account ----------
    async def account(self, uid):
        u = await self.users.get(uid)
        cats = [taxonomy.label(c) for c in await self.users.categories(uid)]
        self.nav.set_back(uid, cb("m", "acct"))
        text = ("Your account\n\n"
                f"Telegram ID: {uid}\nFirst used: {_date(u['first_seen_at'])}\nLast used: {_date(u['last_seen_at'])}\n"
                f"Plan: Free Explorer (no paid membership exists yet)\nStatus: {u['status'].lower()}\n"
                f"Preferred categories: {', '.join(cats) if cats else 'none'}\nPricing preference: {await self.users.pricing(uid)}\n\n" + policies.privacy_text())
        return Reply(fit(text), kb([Button("Choose categories", cb("a", "cats")), Button("Pricing preference", cb("a", "price"))], [Button("Delete my data", cb("a", "del"))], home_row()))

    async def account_action(self, uid, args):
        act = args[0]
        if act == "main":
            return await self.account(uid)
        if act == "cats":
            chosen = set(await self.users.categories(uid))
            rows = [[Button(("[x] " if s in chosen else "[ ] ") + l, cb("a", "tc", s))] for s, l in taxonomy.categories()]
            return Reply("Tap to choose the categories you care about. They shape the Recommended list.", kb(*rows, [Button("Done", cb("a", "main"))]))
        if act == "tc":
            await self.users.toggle_category(uid, args[1]); return await self.account_action(uid, ("cats",))
        if act == "price":
            cur = await self.users.pricing(uid)
            opts = (("any", "Any"), ("free", "Free"), ("freemium", "Free plan"), ("oss", "Open source"))
            return Reply("Which pricing do you prefer in recommendations?", kb([Button(("* " if cur == k else "") + l, cb("a", "sp", k)) for k, l in opts], [Button("Done", cb("a", "main"))]))
        if act == "sp":
            await self.users.set_pricing(uid, args[1]); return await self.account_action(uid, ("price",))
        if act == "del":
            return Reply("Delete everything we store about you (id, preferences)? Anonymous usage counts cannot be linked to you and stay. This cannot be undone.",
                         kb([Button("Yes, delete my data", cb("a", "delok")), Button("Cancel", cb("a", "main"))]))
        if act == "delok":
            await self.users.delete(uid); self.nav.clear(uid)
            return Reply("Your data was deleted. You can start again any time with /start.", kb())
        return await self.invalid_callback(uid)
