#!/usr/bin/env python3
"""liveops - checks and what-if maths for Roblox monetisation and live-ops specs (stdlib only).

  python liveops.py check   SPEC.json [SPEC.json ...]         validate monetisation.json and/or liveops.json
  python liveops.py offers  monetisation.json [liveops.json]  free vs paid pacing, and update effects, through econsim
  python liveops.py revenue scenarios.json                    Robux spent -> earned -> USD, from labelled inputs
  python liveops.py sample  --base 0.02 --lift 0.2            players per group an A/B test needs
  python liveops.py export  monetisation.json [liveops.json] --luau Out.luau
  python liveops.py selftest

DEFECT = objectively wrong, exits 1. CONCERN = judgement: fix it or record why it stays.
NEEDS DATA = only real players can answer. Formats: references/formats.md.
The maths never predicts revenue: every scenario input carries its source, and a guess stays a guess.
"""
import argparse, copy, datetime as dt, json, math, os, re, statistics, sys

# Verified platform numbers. Recheck before each release (references/platform.md); a scenario file may override them.
FACTS = {"creator_share": 0.70, "devex_usd_per_robux": 0.0038, "devex_min_robux": 30000,
         "devex_usd_us18": 0.0054, "engagement_reward_robux": 5, "subscription_min_robux": 49, "price_max_robux": 10 ** 9, "checked": "2026-12-16"}
STALE_DAYS = 60

KINDS = {"pass", "product", "subscription", "private_server"}
REPEAT = {"once", "repeatable", "monthly"}
LIFETIMES = {"permanent", "timed", "consumable", "subscription"}
POWER = ["none", "convenience", "economy", "competitive", "core"]
CLASSES = ["maintenance", "lightweight", "standard", "seasonal", "major"]
PRESSURE = re.compile(r"last chance|hurry|act now|get it now|don'?t miss|before it'?s gone|only \d+ left|limited stock|"
                      r"ending soon|final hours|everyone has|you need this", re.I)
PRICE_TEXT = re.compile(r"R\$|\b\d[\d,]*\s*(?:robux|rbx)\b", re.I)
DISCOUNT = re.compile(r"\b\d+\s*% off\b|\bsale\b|\bdiscount|\bwas \d|best value", re.I)


class Report(list):
    def add(self, level, where, what):
        self.append((level, where, what))

    def defect(self, w, t): self.add("DEFECT", w, t)
    def concern(self, w, t): self.add("CONCERN", w, t)
    def data(self, w, t): self.add("NEEDS DATA", w, t)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except OSError as e:
        sys.exit(f"{path}: {e.strerror}")
    except ValueError as e:
        sys.exit(f"{path}: not valid JSON: {e}")
    if not isinstance(d, dict):
        sys.exit(f"{path}: expected a JSON object")
    return d


def sibling(path, name):
    return os.path.join(os.path.dirname(os.path.abspath(path)), name) if name else None


def day(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def need(r, where, obj, keys):
    miss = [k for k in keys if obj.get(k) in (None, "", [], {})]
    if miss:
        r.defect(where, "missing " + ", ".join(miss))
    return not miss


def copy_check(r, where, p):
    text = " ".join(str(p.get(k, "")) for k in ("name", "description"))
    if PRESSURE.search(text):
        r.defect(where, f"pressure wording: '{PRESSURE.search(text).group()}' (Roblox guidance for minors; say what it is instead)")
    if PRICE_TEXT.search(text):
        r.defect(where, "price written in copy: prices differ per player, read them from MarketplaceService on the client")
    if DISCOUNT.search(text) and not p.get("discount_basis"):
        r.defect(where, "discount or value claim without discount_basis (real earlier price, or the parts it is compared with)")


def random_currencies(econ):
    """Currencies an economy spec spends on a roll with more than one tier."""
    return {c for z in (econ or {}).get("zones", []) if len(z.get("tier_weights", {})) > 1 for c, v in z.get("attempt_cost", {}).items() if v}


def odds_upgrades(econ):
    """{currency: [upgrades it buys that raise luck]}: a probability modifier, even when the roll itself is free."""
    luck, out = str((econ or {}).get("stats", {}).get("luck", "")), {}
    for u in (econ or {}).get("upgrades", []):
        if re.search(rf"\blvl\.{re.escape(u['id'])}\b", luck):
            for c, v in u.get("cost", {}).items():
                if v:
                    out.setdefault(c, []).append(u["id"])
    return out


# ---------------------------------------------------------------- monetisation

def check_links(r, prods, updates):
    """Things that only break once two parts of the plan meet: ids, skus, dates, and products that fight each other."""
    seen = {"id": {}, "sku": {}}
    for p in prods:
        w = f"product {p.get('key')}"
        pid = p.get("id")
        if pid is not None and (isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0):
            r.defect(w, f"id {pid!r} is not a Roblox id: use null until the product exists")
            pid = None
        # passes and developer products are numbered separately, so the same number in both is fine
        for field, v in (("id", pid and (p.get("kind"), pid)), ("sku", (p.get("analytics") or {}).get("sku"))):
            if v and v in seen[field]:
                r.defect(w, f"same {field} as {seen[field][v]}: " + ("a receipt could grant the wrong thing" if field == "id" else "sales could not be told apart"))
            if v:
                seen[field][v] = p.get("key")
        av = p.get("available") or {}
        a, b = (day(av[k]) if av.get(k) else None for k in ("from", "until"))
        if av.get("until") and not b:
            r.defect(w, f"available.until '{av['until']}' is not a date")
        elif b and not b.tzinfo:
            r.concern(w, "available.until has no timezone: the offer would end at a different moment than the card says")
        if a and b and a.replace(tzinfo=None) >= b.replace(tzinfo=None):
            r.defect(w, "available.until is not after available.from")
        if av.get("from", "launch") != "launch" and not a and updates is not None and av["from"] not in updates:
            r.defect(w, f"available.from '{av['from']}' is neither launch, a date nor an update in liveops.json")
        if b and updates and (updates.get(av.get("from")) or {}).get("event"):
            end = day(updates[av["from"]]["event"].get("end"))
            if end and end.tzinfo and b.tzinfo and b < end:
                r.concern(w, f"leaves the store before its event {av['from']} ends")
    live = [p for p in prods if not p.get("retired")]
    params = lambda p: set((p.get("economy") or {}).get("sim") or {})
    lasting = [p for p in live if params(p) and p.get("repeat") != "repeatable" and not p.get("contains")]
    for i, p in enumerate(lasting):
        for q in lasting[i + 1:]:
            if params(p) & params(q):
                r.concern("portfolio", f"{p['key']} and {q['key']} both raise {', '.join(sorted(params(p) & params(q)))} for good: the second makes the first feel wasted, unless the price credits it")
        for q in live:
            if q.get("repeat") == "repeatable" and params(p) & params(q) and not q.get("stacking"):
                r.concern("portfolio", f"{q['key']} repeats what owners of {p['key']} already have: say in `stacking` what they get from it")
    sizes = {}
    for p in live:
        mins = pack_size(p)[0]
        rob = (p.get("price") or {}).get("robux")
        if mins and rob and p.get("repeat") == "repeatable":
            sizes.setdefault(tuple(sorted(str(g.get("entitlement")) for g in p.get("grants", []))), []).append((rob, mins, p["key"]))
    for rows in sizes.values():
        rows.sort()
        for a, b in zip(rows, rows[1:]):
            if b[1] / b[0] < a[1] / a[0]:
                r.defect("portfolio", f"{b[2]} gives less per Robux than the smaller {a[2]}")
            if b[1] / b[0] > 3 * a[1] / a[0]:
                r.concern("portfolio", f"{b[2]} is over three times better value than {a[2]}: the small one becomes a decoy")


def check_thinking(r, m):
    """Did anyone compare and attack the plan? Presence only: whether the reasoning is good is for a reader."""
    meta, prods = m.get("meta", {}), [p for p in m.get("products", []) if not p.get("retired")]
    if not prods:
        return
    thin = [p.get("key") for p in prods if not p.get("fits") or not p.get("lasts")]
    if thin:
        r.concern("judgement", f"no `fits` (why this game) or `lasts` (worth after the next stage) for {', '.join(map(str, thin))}: references/invent.md")
    if len(m.get("alternatives", [])) < 2:
        r.concern("judgement", "fewer than two rival portfolios in `alternatives`: the first idea was accepted unchallenged")
    if not any(p.get("repeat") == "repeatable" for p in prods) and not meta.get("no_repeat_reason"):
        r.concern("judgement", "nothing can be bought twice, which caps income at one visit per look: look for one honest repeat (references/pricing.md), or say in meta.no_repeat_reason which you tried and what it costs")
    if len(prods) < 4 and sum(all(n.get(k) for k in ("offer", "buyer", "opens_when")) for n in meta.get("next_products", [])) < 3:
        r.concern("judgement", "fewer than four products and no meta.next_products: write three designed offers with `offer`, `buyer` and `opens_when`, for the players this shop gives nothing to want")
    ages = [int(x) for x in re.findall(r"\b(\d{1,2})\b", str(meta.get("audience", "")))]
    if ages and min(ages) < 16 and not meta.get("access_plan"):
        r.data("audience", "a new game is first shown only to age-checked players of 16 and over: write in meta.access_plan how and when the real audience gets in (references/platform.md)")
    if not meta.get("review"):
        r.concern("judgement", "no meta.review: what the hostile review attacked and what changed")


def check_monetisation(m, econ=None, today=None, live=None):
    r, today = Report(), today or dt.date.today()
    meta, ents, prods = m.get("meta", {}), m.get("entitlements", {}), m.get("products", [])
    need(r, "meta", meta, ["game", "version", "date", "status", "policy_checked"])
    for k, what in (("policy_checked", "platform rules last checked {}: recheck references/platform.md"), ("prices_checked", "comparable prices last read {}: run storefront.py again")):
        when = day(meta.get(k)) if meta.get(k) else None
        if meta.get(k) and not when:
            r.defect("meta", f"{k} is not a date")
        elif when and (today - when.date()).days > STALE_DAYS:
            r.concern("meta", what.format(meta[k]))
    if meta.get("economy_spec") and econ is None:
        if meta["economy_spec"].startswith("roblox-"):  # lives in another skill, which may not be installed here
            r.concern("meta", f"{meta['economy_spec']} not found, so paid-random and pacing checks did NOT run: install that skill")
        else:
            r.defect("meta", f"economy_spec {meta['economy_spec']} not found")
    for eid, e in ents.items():
        if need(r, f"entitlement {eid}", e, ["gives", "lifetime", "power", "storage"]):
            if e["lifetime"] not in LIFETIMES or e["power"] not in POWER:
                r.defect(f"entitlement {eid}", f"lifetime must be one of {sorted(LIFETIMES)}, power one of {POWER}")
        if e.get("power") == "core":
            r.defect(f"entitlement {eid}", "sells the core mechanic: free players must keep the verb and every core experience")
        if e.get("power") == "competitive":
            r.concern(f"entitlement {eid}", "paid competitive power: show it is bounded and that free players still win")
        if e.get("lifetime") == "timed" and not e.get("stacks"):
            r.defect(f"entitlement {eid}", "timed entitlement must state `stacks` (extend, replace or blocked) and what happens on rejoin")

    keys, names, sold, rolls, odds = {}, {}, {}, random_currencies(econ), odds_upgrades(econ)
    luck = str((econ or {}).get("stats", {}).get("luck", ""))
    for p in prods:
        k = p.get("key", "?"); w = f"product {k}"
        if k in keys:
            r.defect(w, "duplicate key")
        keys[k] = p
        if not need(r, w, p, ["key", "kind", "name", "description", "price", "grants", "repeat", "buyer", "placements", "trigger", "analytics", "tests"]):
            continue
        n = p["name"].strip().lower()
        if n in names:
            r.defect(w, f"same name as {names[n]}: buyers cannot tell them apart")
        names[n] = k
        copy_check(r, w, p)
        if p["kind"] not in KINDS or p["repeat"] not in REPEAT:
            r.defect(w, f"kind must be one of {sorted(KINDS)}, repeat one of {sorted(REPEAT)}")
        robux = p["price"].get("robux")
        low = FACTS["subscription_min_robux"] if p["kind"] == "subscription" else 0 if p["kind"] == "private_server" else 1
        if not isinstance(robux, int) or isinstance(robux, bool) or not low <= robux <= FACTS["price_max_robux"]:
            r.defect(w, f"price.robux must be a whole number from {low}")
            continue
        if any(not isinstance(g.get("qty", 1), (int, float)) or g.get("qty", 1) <= 0 for g in p["grants"]):
            r.defect(w, "grants a quantity that is not above zero")
            continue
        if not p["price"].get("why"):
            r.defect(w, "price has no reason (price.why)")
        if not p["price"].get("refs"):
            r.concern(w, "price has no observed comparison (price.refs); run storefront.py on comparable games")
        if p["trigger"] != "tap":
            r.defect(w, f"prompt trigger '{p['trigger']}': open a purchase prompt only after the player taps this offer")
        for g in p["grants"]:
            eid = g.get("entitlement")
            if eid not in ents:
                r.defect(w, f"grants unknown entitlement {eid}")
                continue
            e = ents[eid]
            if robux:
                sold.setdefault(eid, []).append((robux, g.get("qty", 1), k, p["kind"], len(p["grants"])))
            if p["kind"] == "pass" and (e.get("lifetime") == "consumable" or e.get("currency")):
                r.defect(w, f"pass grants {eid}, a consumable or currency: use a developer product (passes can be trialled and refunded)")
            if p["kind"] in ("pass", "subscription") and e.get("storage") == "saved":
                r.defect(w, f"{eid} is saved, but {p['kind']} benefits must come from a live ownership check")
            if p["kind"] == "product" and e.get("storage") != "saved":
                r.defect(w, f"{eid} must be saved: Roblox keeps no per-player record of developer products")
            if e.get("currency") in rolls and not p.get("random"):
                r.defect(w, f"sells {e['currency']}, which the economy spends on a random roll: that makes the roll a paid random item. "
                            "Add `random` (odds and restricted-player treatment) or make the roll free")
            if e.get("currency") in odds and not p.get("random"):
                r.defect(w, f"sells {e['currency']}, which buys {', '.join(odds[e['currency']])}, which raises luck: that is a paid probability modifier. "
                            "Earn it through play, or add `random` (exact effect on the odds and restricted-player treatment)")
            if POWER.index(e.get("power", "none") if e.get("power") in POWER else "none") >= 2 and not p.get("economy"):
                r.concern(w, f"{eid} changes the economy but has no `economy` block to simulate")
        if not p.get("random") and any(re.search(rf"\bP\.{re.escape(k2)}\b", luck) for k2 in p.get("economy", {}).get("sim", {})):
            r.defect(w, "raises luck for Robux: a paid probability modifier needs `random` (exact effect on the odds and restricted-player treatment)")
        if p["kind"] == "pass" and p["repeat"] != "once":
            r.defect(w, "a pass is bought once per player")
        if p["kind"] == "subscription" and p["repeat"] != "monthly":
            r.defect(w, "a subscription repeats monthly")
        if p["kind"] == "product" and p["repeat"] == "once" and not p.get("owned_rule"):
            r.defect(w, "a developer product sold once needs `owned_rule`: how the server hides it and handles a second receipt")
        rnd = p.get("random")
        if rnd:
            total = sum(rnd.get("odds", {}).values())
            if any(v <= 0 for v in rnd.get("odds", {}).values()):
                r.defect(w, "an outcome with odds of zero or less is listed")
            if abs(total - 100) > 0.01:
                r.defect(w, f"displayed odds sum to {total:g} %, not 100 %")
            if not rnd.get("restricted"):
                r.defect(w, "no treatment for players with ArePaidRandomItemsRestricted")
        av = p.get("available", {})
        if av.get("until") and not av.get("reason"):
            r.defect(w, "time limit without a real reason (available.reason): fake scarcity")
        parts = p.get("contains", [])
        if parts:
            unknown = [c for c in parts if c == k or c not in {q.get("key") for q in prods if isinstance((q.get("price") or {}).get("robux"), int)}]
            if unknown:
                r.defect(w, f"bundle contains unknown, unpriced or its own products {unknown}")
            else:
                alone = sum(q["price"]["robux"] for q in prods if q.get("key") in parts)
                if robux >= alone:
                    r.defect(w, f"bundle costs {robux}, its parts {alone}: no saving")
                elif robux < 0.4 * alone:
                    r.concern(w, f"bundle is {1 - robux / alone:.0%} below its parts: it makes the single products look like bad deals")

    for eid in ents:
        if not any(g.get("entitlement") == eid for p in prods for g in p.get("grants", [])):
            r.concern(f"entitlement {eid}", "defined but no product grants it")
    check_links(r, prods, None if live is None else {u.get("id"): u for u in live.get("updates", [])})
    check_thinking(r, m)
    for eid, offers in sold.items():
        alone = sorted(o for o in offers if o[4] == 1)
        if len(alone) > 1:
            if len({o[3] for o in alone}) > 1:
                r.concern(f"entitlement {eid}", "sold both as pass and product: " + ", ".join(o[2] for o in alone) + " overlap")
            for a, b in zip(alone, alone[1:]):
                if b[1] / b[0] < a[1] / a[0]:
                    r.defect(f"entitlement {eid}", f"{b[2]} costs more per unit than the smaller {a[2]}")
            if ents[eid].get("lifetime") == "permanent":
                r.concern(f"entitlement {eid}", "one permanent benefit sold by several products: " + ", ".join(o[2] for o in alone))
    launch = [p for p in prods if p.get("available", {}).get("from", "launch") == "launch" and p.get("kind") != "private_server" and not p.get("retired")]
    limit = meta.get("launch_limit", 10)
    offers_ = {tuple(sorted(str(g.get("entitlement")) for g in p.get("grants", []))) for p in launch}  # sizes of one thing are one decision
    if len(offers_) > limit:
        r.concern("portfolio", f"{len(offers_)} different launch offers in {len(launch)} products (limit {limit}): cut the weakest, "
                               "or set meta.launch_limit and say in meta.launch_reason what the game has that needs more")
    if limit > 10 and not meta.get("launch_reason"):
        r.concern("portfolio", f"launch_limit raised to {limit} without meta.launch_reason")
    if launch and not any(p.get("price", {}).get("robux", 0) and p["price"]["robux"] <= 50 for p in launch):
        r.concern("portfolio", "no launch product at or under 50 Robux for a first purchase")
    store = m.get("store", {})
    if need(r, "store", store, ["entry", "sections"]):
        listed = [k for s in store["sections"] for k in s.get("products", [])]
        for k in listed:
            if k not in keys:
                r.defect("store", f"lists unknown product {k}")
        for k in keys:
            if k not in listed and not keys[k].get("retired"):
                r.defect("store", f"{k} is in no section: players cannot find it again")
            if k in listed and keys[k].get("retired"):
                r.defect("store", f"{k} is retired but still listed")
    tested = {t for p in prods for t in p.get("tests", [])}
    if prods and not m.get("shared_tests"):
        r.defect("tests", "no shared_tests (receipt replay, full rejoin, failed save ...): references/implementation.md")
    if prods and not tested:
        r.defect("tests", "no product has its own test")
    if prods:
        r.data("portfolio", "prices are hypotheses until purchases are measured: shop views, prompt-to-purchase rate, " + ("repeat buys" if any(p.get("repeat") == "repeatable" for p in prods) else "use a week later") + " per product")
    return r


# ---------------------------------------------------------------- live ops

def derived_class(u):
    a, s = u.get("assets", {}), u.get("systems", {})
    new_sys, maps = len(s.get("new", [])), a.get("maps", 0)
    if u.get("event"):
        return "seasonal" if new_sys < 2 else "major"
    if new_sys >= 2 or (new_sys and maps):
        return "major"
    if new_sys or maps or a.get("models", 0):
        return "standard"
    return "lightweight" if any(a.values()) or u.get("rewards") else "maintenance"


def check_liveops(l, mon=None, today=None):
    r, ids, currencies = Report(), {}, 0
    meta, ups = l.get("meta", {}), l.get("updates", [])
    need(r, "meta", meta, ["game", "version", "date", "status", "content_horizon"])
    if meta.get("monetisation_spec") and mon is None:
        r.defect("meta", f"monetisation_spec {meta['monetisation_spec']} not found")
    prods = {p.get("key") for p in (mon or {}).get("products", [])}
    windows = []
    for u in ups:
        i = u.get("id", "?"); w = f"update {i}"
        if i in ids:
            r.defect(w, "duplicate id")
        ids[i] = u
        if not need(r, w, u, ["id", "name", "class", "horizon", "trigger", "objective", "hypothesis", "content", "systems", "economy",
                              "why_return", "analytics", "tests", "rollback"]):
            continue
        if PRESSURE.search(u["name"] + " " + str(u.get("announcement", ""))):
            r.defect(w, "pressure wording in the name or announcement")
        cls, got = u["class"], derived_class(u)
        if cls not in CLASSES:
            r.defect(w, f"class must be one of {CLASSES}")
        elif CLASSES.index(cls) < CLASSES.index(got):
            r.concern(w, f"classed {cls}, but its assets and systems make it {got}: scope is understated")
        for k in u.get("products", []):
            if mon is not None and k not in prods:
                r.defect(w, f"sells unknown product {k}")
        if u.get("products") and not any(c.get("free", True) for c in u["content"]):
            r.concern(w, "adds products but nothing free players can do")
        if u.get("removes_progress"):
            r.defect(w, "removes progress or owned items: earned and bought things stay usable")
        limited = bool(u.get("event"))
        for rew in u.get("rewards", []):
            if rew.get("power") and limited:
                r.defect(w, f"{rew.get('id')}: permanent power only obtainable in a limited event; move it to normal play or make it cosmetic")
            elif rew.get("power") and not (u["economy"].get("patch") or u["economy"].get("sim")):
                r.concern(w, f"{rew.get('id')} adds power but the economy block has no patch or sim to test it")
            if limited and not rew.get("after"):
                r.defect(w, f"{rew.get('id')}: not said whether it returns after the event (rewards[].after)")
        if not u.get("new_action") and cls != "maintenance":
            r.concern(w, "no `new_action`: what can a player do that they could not do before? Say 'routine' if nothing (references/invent.md)")
        ev = u.get("event")
        if ev:
            check_event(r, w, ev, windows)
            currencies += bool(ev.get("currency"))
    for a, b in zip(sorted(windows), sorted(windows)[1:]):
        if b[0] < a[1]:
            r.concern("calendar", f"{a[2]} and {b[2]} overlap: they split attention and confound each other's results")
    if currencies > 2:
        r.concern("calendar", f"{currencies} event currencies: reuse one balance that is converted out after each event")
    inst = l.get("instrumentation", {})
    known = {e.get("name") for kind in inst.values() for e in kind}
    for kind, evs in inst.items():
        for e in evs:
            need(r, f"instrumentation {e.get('name')}", e, ["name", "when", "question"])
            if len(e.get("fields", [])) > 3:
                r.defect(f"instrumentation {e.get('name')}", "more than 3 custom fields: AnalyticsService accepts three")
    for u in ups:
        lost = [x for x in u.get("analytics", []) if x not in known]
        if lost:
            r.defect(f"update {u.get('id')}", f"analytics {lost} not defined in instrumentation")
    launch = day(meta["launch_date"]) if meta.get("launch_date") else None
    if meta.get("launch_date") and not launch:
        r.defect("meta", "launch_date is not a date")
    for u in ups:
        start = day((u.get("event") or {}).get("start")) if (u.get("event") or {}).get("start") else None
        if launch and start and u.get("week"):
            real = (start.replace(tzinfo=None) - launch.replace(tzinfo=None)).days / 7 + 1
            if abs(real - u["week"]) > 1.5:
                r.concern(f"update {u.get('id')}", f"planned for week {u['week']:g}, but its event starts in week {real:.0f} after launch_date")
    if ups and len(l.get("candidates", [])) < 3:
        r.concern("judgement", "fewer than three rejected update or event ideas in `candidates`: was anything compared?")
    check_capacity(r, meta, ups)
    for x in l.get("experiments", []):
        check_experiment(r, x)
    if ups:
        r.data("calendar", "hypotheses need launch data: compare the week before, the update week and the week after, then decide the next update")
    return r


def check_capacity(r, meta, ups):
    """Can the plan be made, reviewed and tested in time, and does the next stage arrive before the last one is finished?"""
    cap = meta.get("capacity") or {}
    if ups and not cap:
        r.data("calendar", "no meta.capacity: cadence is a guess until hours to make, review and test are recorded")
    per_week = cap.get("per_week", {})
    if cap and not re.match(r"(measured|assumption)\b", str(cap.get("source", ""))):
        r.defect("calendar", "capacity.source must start with measured or assumption")
    timed = sorted((u for u in ups if isinstance(u.get("week"), (int, float))), key=lambda u: u["week"])
    if cap and len(timed) < len(ups):
        r.concern("calendar", "capacity is set, but these updates have no week: " + ", ".join(str(u.get("id")) for u in ups if u not in timed))
    used = dict.fromkeys(per_week, 0)
    for u in timed if cap else []:
        w, work = f"update {u.get('id')}", u.get("work") or {}
        if any((u.get("assets") or {}).values()) and not (work.get("review") and work.get("test")):
            r.defect(w, "new assets without review and test hours in work: generated content still needs both")
        for k, per in per_week.items() if u.get("ready") != "launch" else ():  # finished before release, opened by its trigger
            used[k] += work.get(k, 0)
            if used[k] > per * u["week"]:
                r.concern(w, f"needs {used[k]:g} h of {k} by week {u['week']:g}, capacity is {per * u['week']:g} h: move it, shrink it or reuse more")
    day_out = meta.get("horizon_day")
    stage = next((u for u in timed if (u.get("economy", {}).get("patch") or {}).get("zones")), None)
    if day_out and stage and stage.get("ready") != "launch" and stage["week"] * 7 > day_out:
        r.concern(f"update {stage.get('id')}", f"arrives on day {stage['week'] * 7:g}, but a typical player has finished the last stage on day {day_out:g}")


def check_experiment(r, x):
    w = f"experiment {x.get('id')}"
    if not need(r, w, x, ["id", "hypothesis", "config_key", "change", "primary", "guardrails", "days", "base", "lift", "expected_players", "confounders", "decide"]):
        return
    if not 14 <= x["days"] <= 60:
        r.defect(w, "Roblox experiments run 14 to 60 days")
    groups = x.get("variants", 1)
    if not 1 <= groups <= 2:
        r.defect(w, "Roblox in-game tests have one control and one or two variants")
        return
    n = (groups + 1) * sample_size(x["base"], x["lift"], groups)
    if x["expected_players"] < n:
        r.concern(w, f"needs about {n:,} players to detect {x['base']:.1%} +{x['lift']:.0%}, expects {x['expected_players']:,}: "
                     "ship it behind a flag and compare before/after, or wait for traffic")
    r.data(w, "base rate and traffic are guesses until measured; trust the minimum detectable effect the dashboard shows")


def check_event(r, w, ev, windows):
    if not need(r, w + " event", ev, ["start", "end", "why_window", "core_minutes", "budget", "late_join", "unclaimed", "returns", "after", "purchases_after"]):
        return
    a, b = day(ev["start"]), day(ev["end"])
    if not a or not b or not a.tzinfo or not b.tzinfo or b <= a:
        r.defect(w, "event needs ISO start and end with a timezone, and end after start")
        return
    windows.append((a, b, w))
    bud = ev["budget"]
    try:
        have = bud["days_played"] * bud["minutes_per_day"] * bud["share"]
        if not (0 < bud["share"] <= 1 and 0 < bud["minutes_per_day"] <= 1440 and bud["days_played"] > 0 and ev["core_minutes"] >= 0):
            r.defect(w, "budget: share is above 0 and at most 1, days and minutes are above 0, core_minutes not negative")
            return
        if bud["days_played"] > (b - a).total_seconds() / 86400:
            r.defect(w, "budget.days_played is longer than the event")
    except (KeyError, TypeError):
        r.defect(w, "budget needs days_played, minutes_per_day, share")
        return
    if ev["core_minutes"] > have:
        r.defect(w, f"core rewards need {ev['core_minutes']} min, a typical player has {have:g} min in the event")
    cur = ev.get("currency")
    if cur:
        need(r, w + " event currency", cur, ["id", "sources", "sinks", "at_end"])
        rate, shop = cur.get("per_minute"), [x for x in cur.get("sinks") or [] if isinstance(x, dict)]
        if not rate or not shop:
            r.concern(w, "event currency without per_minute and priced sinks ({id, cost, core}): whether the shop fits the time cannot be checked")
        elif any(not isinstance(x.get("cost"), (int, float)) or x["cost"] <= 0 for x in shop) or rate <= 0:
            r.defect(w, "event currency: per_minute and every cost must be above zero")
        else:
            core, full = (sum(x["cost"] for x in shop if x.get("core") or every) / rate for every in (False, True))
            if core > ev["core_minutes"] * 1.05:
                r.defect(w, f"core rewards cost {core:.0f} min at {rate:g} a minute, but core_minutes says {ev['core_minutes']:g}")
            if full > 2 * have:
                r.concern(w, f"the whole shop takes {full:.0f} min, over twice a typical player's {have:g}: most will leave with a visible gap")
        if cur.get("sold") and not cur.get("refund_rule"):
            r.defect(w, "event currency is sold for Robux but has no refund_rule for what is left at the end")


# ---------------------------------------------------------------- economy what-ifs (roblox-economy-design does the maths)

def skill_dirs():
    """Folders that may hold sibling skills: next to this one, then the Claude and Codex skill folders."""
    here = os.path.dirname(os.path.abspath(__file__))
    return [os.path.join(here, "..", "..")] + [os.path.join(os.path.expanduser("~"), d, "skills") for d in (".claude", ".codex")]


def econsim(path=None):
    places = [path and os.path.dirname(os.path.abspath(path))] + [os.path.join(d, "roblox-economy-design", "scripts") for d in skill_dirs()]
    for p in places:
        if p and os.path.exists(os.path.join(p, "econsim.py")):
            sys.path.insert(0, p)
            import econsim as e
            return e
    sys.exit("econsim.py not found: install roblox-economy-design or pass --econsim PATH")


def load_economy(mpath, meta):
    """The economy spec named in meta.economy_spec (beside the file, or inside an installed skill), with meta.economy_patch applied."""
    ref = meta.get("economy_spec")
    for d in [os.path.dirname(os.path.abspath(mpath))] + skill_dirs() if ref else []:
        if os.path.exists(os.path.join(d, ref)):
            return patched(load(os.path.join(d, ref)), meta.get("economy_patch", {}))
    return None


def patched(spec, patch):
    """Dicts merge; in lists, an entry with a known `id` merges into that entry and the rest append; anything else replaces."""
    out = copy.deepcopy(spec)
    def merge(a, b):
        for k, v in b.items():
            if isinstance(v, dict) and isinstance(a.get(k), dict):
                a[k] = merge(a[k], v) if v else {}
            elif isinstance(v, list) and isinstance(a.get(k), list):
                old = {x["id"]: x for x in a[k] if isinstance(x, dict) and "id" in x}
                for x in copy.deepcopy(v):
                    if isinstance(x, dict) and x.get("id") in old:
                        merge(old[x["id"]], x)
                    else:
                        a[k].append(x)
            else:
                a[k] = copy.deepcopy(v)
        return a
    return merge(out, patch)


def combine(params, sims):
    """Several purchases at once: params with base 1 are multipliers and compound, anything else adds its change."""
    out = {}
    for sim in sims:
        for k, v in sim.items():
            if k not in params:
                sys.exit(f"economy.sim names unknown param {k}: add a neutral pay_* param to the economy spec")
            was = out.get(k, params[k])
            out[k] = was * v if params[k] == 1 else was + v - params[k]
    return out


def paid_game(e, spec, buys):
    """econsim's Game plus Robux purchases made during the run. The simulator itself is not changed: this only adds to the state it visits.
    buys: [{sim | minutes | goal_share, when (econsim expression), every (active minutes), times, lasts (active minutes)}].
    A purchase lands, and a boost ends, when the simulated player next looks at the shop: at most 20 attempts late."""
    class Paid(e.Game):
        def ns(self, st, zone=None):
            n = super().ns(st, zone)
            if st.get("paid"):
                n["P"] = st["paid"]
            return n

        def candidates(self, st):
            if buys and "zev" in st:
                self.purchase(st)
            return super().candidates(st)

        def purchase(self, st):
            t, changed = st["t"] / 60, False
            own = st.setdefault("own", [dict(n=0, next=0, until=None) for _ in buys])
            for b, o in zip(buys, own):
                if o["until"] is not None and t >= o["until"]:
                    o["until"], changed = None, True
                times = b.get("times", math.inf if b.get("every") else 1)
                if o["n"] >= times or t < o["next"] or not e.ev(b.get("when", "True"), self.ns(st)):
                    continue
                o["n"], o["next"] = o["n"] + 1, t + (b.get("every") or math.inf)
                if b.get("sim"):
                    o["until"], changed = t + b.get("lasts", math.inf), True
                if b.get("minutes") or b.get("goal_share"):
                    gate = min(((c[2].get(self.primary, 0), c[1]) for c in super().candidates(st) if c[0] == "zone"), default=(0, None))
                    if b.get("goal_share"):  # a share of the next stage, or of the next rebirth when every stage is open
                        again = (self.s.get("rebirth") or {}).get("cost", {}).get(self.primary)
                        amount = b["goal_share"] * (gate[0] or (float(e.ev(again, self.ns(st))) if again else 0))
                    else:
                        amount = b["minutes"] * 60 * (self.passive(st) or self.potential(st))
                    st["earned"].setdefault("robux", 0.0)
                    self.credit(st, self.primary, amount, "robux")
                    st.setdefault("packs", []).append((t, amount, gate))
            if changed:
                active = combine(self.P, [b["sim"] for b, o in zip(buys, own) if o["until"] is not None])
                st["paid"], st["dirty"] = e.NS({**self.P, **active}), True
    return Paid(spec)


def pacing(e, spec, buys, names, seeds, days):
    """econsim summary per profile, plus per seed: `packs` (minute, amount, (price, id) of the next zone) and `zones` {id: minute opened}."""
    game = paid_game(e, spec, buys)
    bad = [f for f in e.static_checks(e.Game(spec)) if f["level"] == "DEFECT"]
    runs = e.run_profiles(game, names, seeds, days)
    out = e.summarize(game, runs)
    for n in names:
        out[n]["packs"] = [r.get("packs", []) for r in runs[n]]
        out[n]["zones"] = [{ev[2]: ev[0] for ev in reversed(r["events"]) if ev[1] == "zone"} for r in runs[n]]  # first opening, also after a rebirth
        mid = lambda xs: sorted(xs)[len(xs) // 2]
        until = lambda r: min((h[0] for k, h in r["ms"].items() if k == list(spec["milestones"])[-1]), default=r["t"] / 60)
        # first-time moments (unlocks, discoveries) met on the way to the last milestone: what a faster player may skip
        out[n]["beats"] = mid([len({(ev[1], ev[2]) for ev in r["events"] if ev[3] != "minor" and ev[0] <= until(r)}) for r in runs[n]])
        out[n]["found"] = mid([len(r["index"]) for r in runs[n]])
        out[n]["idle_money_h"] = out[n]["end_balance_p50"] / max(out[n]["end_rate_p50"], 1e-9) / 3600
        out[n]["done"] = out[n]["exhausted"]["collection"]["p50"]
    return out, bad


def clock(x):
    return "-" if x is None else f"{x:.0f}m" if x < 120 else f"{x / 60:.1f}h"


def buy(p, **over):
    ec = p.get("economy", {})
    return {**{k: ec[k] for k in ("sim", "minutes", "goal_share", "when", "every", "lasts") if k in ec}, **over}


def pack_size(p):
    """(minutes of income or share of the next goal, words); (0, "") when it is not a pack. One game should use one kind, so sizes compare."""
    ec = p.get("economy") or {}
    return (ec["minutes"], f"{ec['minutes']:g} min") if ec.get("minutes") else (ec["goal_share"], f"{ec['goal_share']:.0%} of the next goal") if ec.get("goal_share") else (0, "")


def quality(r, name, s, free, seeds):
    """A purchase can look fine on the clock and still cost the buyer the game: skipped finds, long waits, nothing left."""
    got = lambda x: int(x["exhausted"]["collection"]["reached"].split("/")[0]) / seeds
    if got(free) - got(s) >= 0.25 or s["found"] < 0.9 * free["found"]:
        r.concern(name, f"buyers leave collectibles behind: {got(s):.0%} of them finish the collection, {got(free):.0%} of free players do "
                        f"({s['found']} against {free['found']} found). Give old places a reason to return, or slow the skip")
    if s["beats"] < 0.8 * free["beats"]:
        r.concern(name, f"reaches the end having met {s['beats']} first-time moments, a free player {free['beats']}: it skips play, not waiting")
    if s["accomplish_gap_p50"] > max(60, 1.25 * free["accomplish_gap_p50"]):
        r.concern(name, f"longest wait for something meaningful grows from {clock(free['accomplish_gap_p50'])} to {clock(s['accomplish_gap_p50'])} after paying")


def matrix(r, e, econ, prods, live, a):
    """Every kind of player against every way of paying, on one page."""
    seeds, days = a.seeds or 4, a.days or econ.get("sim", {}).get("days", 14)
    wanted = a.milestones.split(",") if a.milestones else list(econ["milestones"])
    names = a.profile.split(",") if "," in a.profile else ["casual", "typical", "efficient"]
    first = pacing(e, econ, [], names, seeds, days)[0]
    last = next((k for k in reversed(wanted) if any(first[n]["milestones"][k]["p50"] for n in names)), wanted[-1])
    if last != wanted[-1]:
        print(f"nobody reaches {wanted[-1]} within {days} days without paying; comparing {last} instead")
    sims = [p for p in prods if p.get("economy", {}).get("sim") and not p.get("contains")]
    perm = sorted((p for p in sims if p["repeat"] != "repeatable"), key=lambda p: -p["price"]["robux"])
    boosts = [p for p in sims if p["repeat"] == "repeatable" and p["economy"].get("lasts")]
    packs = sorted((p for p in prods if pack_size(p)[0] and p["repeat"] == "repeatable"), key=pack_size)
    rows = [("free", [])]
    rows += [(f"one lasting: {perm[0]['key']}", [buy(perm[0])])] if perm else []
    rows += [("all lasting", [buy(p) for p in perm])] if len(perm) > 1 else []
    rows += [(f"{packs[0]['key']} every 5 h", [buy(packs[0], every=300)]), (f"{packs[-1]['key']} every hour", [buy(packs[-1], every=60)])] if packs else []
    rows += [("a boost every 3 h", [buy(p, every=180) for p in boosts])] if boosts else []
    rows += [("everything, every hour", [buy(p) for p in perm] + [buy(p, every=60) for p in boosts + packs[-1:]])] if len(rows) > 2 else []
    print(f"\nPLAYERS x PAYING ({seeds} seeds, {days} days; '{last}' = active time, day; all = share of runs with the whole collection; wait = longest gap\n"
          "between meaningful events; done = collection complete; idle = hours of income lying unspent at the end)")
    free, out = {}, None
    for name, buys in rows:
        out = pacing(e, econ, buys, names, seeds, days)[0] if buys else first
        print(f"  {name}")
        for n in names:
            s, m = out[n], out[n]["milestones"][last]
            free.setdefault(n, s)
            print(f"      {n:10s} {last} {clock(m['p50']):>6s} d{m['day50'] if m['day50'] is not None else '-'} ({m['reached']})  all {s['exhausted']['collection']['reached']}"
                  f"  wait {clock(s['accomplish_gap_p50']):>5s}  done {clock(s['done']):>6s}  idle {s['idle_money_h']:.1f}h")
            if buys:
                quality(r, f"{n}, {name}", s, free[n], seeds)
                was = free[n]["milestones"][last]["p50"]
                if "every" in name and "everything" not in name and was and m["p50"] and m["p50"] > 0.95 * was:
                    r.concern(f"{n}, {name}", f"pays again and again and reaches {last} no sooner than a free player (within 5 %): make it matter or do not sell it")
    stage = next((u for u in (live or {}).get("updates", []) if (u.get("economy", {}).get("patch") or {}).get("zones") and u.get("week")), None)
    if stage:
        for n in names:
            if free[n]["done"] and free[n]["active_min"]:
                d = free[n]["done"] / free[n]["active_min"] * days
                if d < stage["week"] * 7 - 3:
                    r.concern(f"free {n}", f"has found everything by about day {d:.0f}; the next stage {stage['id']} comes on day {stage['week'] * 7:g}")


def offers(mon, econ, live, a):
    e = econsim(a.econsim)
    seeds, days, who = a.seeds or 4, a.days or econ.get("sim", {}).get("days", 14), a.profile
    ms = a.milestones.split(",") if a.milestones else list(econ["milestones"])
    lost = [k for k in ms if k not in econ["milestones"]]
    if lost:
        sys.exit(f"unknown milestones {lost}; the economy has {list(econ['milestones'])}")
    r, short = Report(), set()
    if a.matrix:
        matrix(r, e, econ, [p for p in mon["products"] if not p.get("retired")], live, a)
        return r
    base, bad = pacing(e, econ, [], [who], seeds, days)
    free, b = base[who], base[who]["milestones"]
    for x in bad:
        r.defect("economy", f"{x['what']}: {x['detail']}")
    tail = lambda s: (f"collection finished {clock(s['exhausted']['collection']['p50'])} ({s['exhausted']['collection']['reached']}), "
                      f"longest wait for something meaningful {clock(s['accomplish_gap_p50'])}, end income x{s['end_rate_p50'] / max(free['end_rate_p50'], 1e-9):.1f}")
    print(f"FREE PLAYER ({who}, {seeds} seeds, {days} days; assumed behaviour; active play time)")
    print("  " + "  ".join(f"{k} {clock(b[k]['p50'])} ({b[k]['reached']})" for k in ms) + "\n      " + tail(free))
    for k, v in econ["milestones"].items():
        if isinstance(v, dict) and v.get("required") and b[k]["p50"] is None:
            r.defect("free player", f"never reaches required milestone {k} in {days} days without paying")

    e_min, done = free["active_min"], free["exhausted"]["purchases"]["p50"]
    if free["income_share"]["active"] < 0.1 and free["earned_p50"]:
        r.concern("economy", f"playing earns only {free['income_share']['active']:.1%} of a free player's income, the rest comes by itself: anything sold on top speeds up waiting. Ask roblox-economy-design whether that is meant")
    if done and done < 0.6 * e_min and free["idle_money_h"] > 2:
        r.concern("economy", f"a free player has bought everything after {clock(done)} and ends with {free['idle_money_h']:.0f} h of income unspent: income products would soon be worthless, and content is the first need")

    def row(name, buys):
        s = pacing(e, econ, buys, [who], seeds, days)[0][who]
        t, cells, last = s["milestones"], [], None
        for k in ms:
            if b[k]["p50"] and t[k]["p50"]:
                last = t[k]["p50"] / b[k]["p50"]
                part = any(len(set(x[k]["reached"].split("/"))) > 1 for x in (b, t))
                short.update([k] if part else [])
                cells.append(f"{k} {last:.0%}" + ("*" if part else ""))
            else:
                cells.append(f"{k} {clock(t[k]['p50'])}")
        end = next((k for k in reversed(ms) if b[k]["p50"] and t[k]["p50"]), None)
        saved = f"saves {clock(max(0, b[end]['p50'] - t[end]['p50']))} of play before {end}, " if end else ""
        print(f"  {name}\n      " + "  ".join(cells) + "\n      " + saved + tail(s))
        return last, s

    prods = [p for p in mon["products"] if not p.get("retired")]
    perm = [p for p in prods if p.get("economy", {}).get("sim") and p.get("repeat") != "repeatable" and not p.get("contains")]
    print(f"\nPERMANENT PURCHASES: time to each milestone as a share of the free player's")
    sets = [(p["key"], [buy(p)]) for p in perm] + ([("ALL PERMANENT TOGETHER", [buy(p) for p in perm])] if len(perm) > 1 else [])
    for name, buys in sets:
        last, s = row(name + "  " + json.dumps([x["sim"] for x in buys]), buys)
        quality(r, name, s, free, seeds)
        if last is not None and last < a.floor:
            r.concern(name, f"reaches the last shared milestone in {last:.0%} of the free time (floor {a.floor:.0%}): it burns content the updates must replace")
    boosts = [p for p in prods if p.get("economy", {}).get("sim") and p.get("repeat") == "repeatable"]
    if boosts:
        print("\nREPEATABLE BOOSTS")
    for p in boosts:
        lasts = p["economy"].get("lasts")
        if lasts:
            row(f"{p['key']}, one per hour of play", [buy(p, every=60)])
        row(f"{p['key']}, always on (upper bound)", [{k: v for k, v in buy(p).items() if k in ("sim", "when")}])
    packs = [p for p in prods if pack_size(p)[0]]
    if packs:
        print("\nCURRENCY PACKS (minutes x passive income at that moment, or a share of the next goal's price)")
    mid = lambda xs: sorted(xs)[len(xs) // 2]
    for p in packs:
        moment = p["economy"].get("moment", p["economy"].get("when", "True"))
        for every in (None, 60) if p["repeat"] == "repeatable" else (None,):
            how = "one per hour of play" if every else "bought once, at its useful moment"
            _, s = row(f"{p['key']} {p['price']['robux']} Robux, {pack_size(p)[1]}, {how}",
                       [buy(p, every=60) if every else buy(p, when=moment)])
            if every:
                continue
            first = [(i, x[0]) for i, x in enumerate(s["packs"]) if x]
            if not first:
                r.concern(p["key"], f"never bought in the simulation: '{moment}' did not become true")
                continue
            part = [x[1] / x[2][0] for _, x in first if x[2][0]]
            gain = [free["zones"][i][x[2][1]] - s["zones"][i][x[2][1]] for i, x in first if x[2][1] in free["zones"][i] and x[2][1] in s["zones"][i]]
            if part and gain:
                print(f"      bought by {len(first)}/{seeds} at {clock(mid([x[0] for _, x in first]))}: pays {mid(part):.0%} of the next zone, reached {clock(max(0, mid(gain)))} sooner (median, same seeds)")
                if mid(part) >= 0.5:
                    r.concern(p["key"], f"one purchase usually pays for {mid(part):.0%} of the next zone: smaller size, or a later gate")
                if mid(gain) < 1:
                    r.concern(p["key"], "makes no measurable difference to the next zone even at its useful moment: the buyer gets nothing they can feel")
    big = max((p for p in packs if p["repeat"] == "repeatable"), key=pack_size, default=None)
    if big and perm:
        print("\nHEAVIEST BUYER")
        _, s = row(f"every permanent purchase and {big['key']} once per hour of play", [buy(p) for p in perm] + [buy(big, every=60)])
        quality(r, "heaviest buyer", s, free, seeds)
    refused = [x for x in mon.get("rejected", []) if x.get("economy")]
    if refused:
        print("\nREJECTED PRODUCTS, for the record")
    for x in refused:
        row(f"{x['offer']}  " + json.dumps(x["economy"]), [buy(x)])
    if short:
        print("\n* not every seed got there within the horizon, so the share is only indicative: raise --days")
    now = econ  # each update lands on top of the earlier ones
    for u in sorted((live or {}).get("updates", []), key=lambda u: u.get("week") or math.inf):
        ec = u.get("economy", {})
        if not (ec.get("patch") or ec.get("sim")):
            continue
        new, n = patched(now, ec.get("patch", {})), ec.get("days", days)
        out, bad = pacing(e, new, [{"sim": ec["sim"]}] if ec.get("sim") else [], ["typical", "efficient"], seeds, n)
        old = (base if now is econ and who == "typical" and n == days else pacing(e, now, [], ["typical"], seeds, n)[0])["typical"]["milestones"]
        now = new
        print(f"\nUPDATE {u['id']}, on top of the updates before it (typical / efficient, {n} days)")
        for k, v in out["typical"]["milestones"].items():
            x = out["efficient"]["milestones"][k]
            if k not in old:
                print(f"  new  {k:18s} {clock(v['p50']):>6s} ({v['reached']}) / {clock(x['p50']):>6s} ({x['reached']})")
            elif old[k]["p50"] and v["p50"] and abs(v["p50"] / old[k]["p50"] - 1) > 0.15:
                print(f"  was  {k:18s} {clock(old[k]['p50'])} -> {clock(v['p50'])}")
                r.concern(f"update {u['id']}", f"moves {k} from {clock(old[k]['p50'])} to {clock(v['p50'])}: old content changes value for new players")
        for x in bad:
            r.defect(f"update {u['id']}", f"economy check: {x['what']}: {x['detail']}")
    return r


# ---------------------------------------------------------------- revenue scenarios and sample size

def val(s, key, default=None):
    """Inputs are [value, "verified|measured|assumption: source"]. An unlabelled number is refused."""
    v = s.get(key, default)
    if v is None:
        return None
    if not (isinstance(v, list) and len(v) == 2 and re.match(r"(verified|measured|assumption)\b", str(v[1]))):
        raise SystemExit(f"{s.get('name')}: {key} must be [value, 'verified|measured|assumption: source']")
    return v[0]


def cohort_dau(new_per_day, retention, days):
    """Average DAU over the period from new players per day and D1/D7/D30 retention (power-law between points)."""
    pts = sorted((int(k), v) for k, v in retention.items())
    def keep(d):
        if d == 0:
            return 1.0
        if min(v for _, v in pts) <= 0:  # a zero has no power law: step down to the last known point instead
            return next((v for k, v in pts if d <= k), pts[-1][1])
        if len(pts) == 1 or d <= pts[0][0]:
            return pts[0][1]
        lo, hi = next(((p, q) for p, q in zip(pts, pts[1:]) if d <= q[0]), (pts[-2], pts[-1]))
        slope = math.log(hi[1] / lo[1]) / math.log(hi[0] / lo[0])
        return min(1.0, lo[1] * (d / lo[0]) ** slope)
    curve = [keep(d) for d in range(days)]
    return new_per_day * sum(sum(curve[:t + 1]) for t in range(days)) / days


COSTS = ("ads_usd", "development_usd", "running_usd", "cost_usd")  # cost_usd: older files, one lump
SHARES = ("payer_conversion", "us_18_share", "spender_share")


def spent_per_day(s, dau):
    """Robux players spend per day, from a product mix, or conversion x spend, or spend per hour played. Exactly one way."""
    ways = [k for k in ("mix", "payer_conversion", "robux_per_hour") if k in s]
    if len(ways) != 1:
        raise SystemExit(f"{s.get('name')}: give exactly one of mix, payer_conversion with robux_per_payer_day, or robux_per_hour with minutes_per_day")
    if ways[0] == "mix":
        return dau * sum(x["robux"] * val({**x, "name": f"{s['name']} / {x.get('product')}"}, "per_1000_dau") / 1000 for x in s["mix"])
    if ways[0] == "robux_per_hour":
        return dau * val(s, "minutes_per_day") / 60 * val(s, "robux_per_hour")
    return dau * val(s, "payer_conversion") * val(s, "robux_per_payer_day")


def scenario(s, facts):
    name = s.get("name", "scenario without a name")
    lost = [k for k in ["days"] + (["robux_per_payer_day"] if "payer_conversion" in s else []) + (["minutes_per_day"] if "robux_per_hour" in s else []) if k not in s]
    lost += [] if "dau" in s else [k for k in ("new_per_day", "retention") if k not in s]
    if lost:
        raise SystemExit(f"{name}: missing {', '.join(lost)}")
    ret = val(s, "retention")
    shares = [val(s, k) for k in SHARES if k in s] + list((ret or {}).values())
    numbers = [val(s, k) for k in s if isinstance(s[k], list) and k not in ("retention", "mix")]
    if not all(0 <= x <= 1 for x in shares) or val(s, "days") < 1 or not all(isinstance(x, (int, float)) and math.isfinite(x) and x >= 0 for x in numbers):
        raise SystemExit(f"{name}: shares run from 0 to 1, days is at least 1, nothing is negative")
    days = val(s, "days")
    dau = val(s, "dau") if "dau" in s else cohort_dau(val(s, "new_per_day"), ret, days) + val(s, "returning_dau", [0, "assumption"])
    spent = spent_per_day(s, dau) * days
    kept = spent * facts["creator_share"]
    # Creator Rewards: a fixed sum per day for each active spender who stays 10+ minutes in one of their first three games
    rewards = dau * days * val(s, "spender_share", [0, "assumption"]) * facts["engagement_reward_robux"]
    rate = facts["devex_usd_per_robux"]
    usd = (kept + rewards) * rate + kept * val(s, "us_18_share", [0, "assumption"]) * (facts["devex_usd_us18"] - rate)
    cost = sum(val(s, k, [0, "assumption"]) for k in COSTS)
    out = dict(name=name, dau=dau, spent=spent, earned=kept, rewards=rewards, usd=usd, cost=cost, net=usd - cost,
               cashable=kept + rewards >= facts["devex_min_robux"], per_hour=None)
    if "minutes_per_day" in s and val(s, "minutes_per_day"):
        out["per_hour"] = spent / (dau * days * val(s, "minutes_per_day") / 60) if dau else None
    if "new_per_day" in s and val(s, "new_per_day"):
        out["usd_per_new_player"] = usd / (val(s, "new_per_day") * days)
    return out


def sensitivity(s, facts, swing=0.5):
    """Each input moved down and up by half while the rest stay: which guess deserves measuring first?"""
    base, rows = scenario(s, facts)["net"], []
    for k, v in s.items():
        if not isinstance(v, list) or k in ("days", "mix"):
            continue
        ends = []
        for f in (1 - swing, 1 + swing):
            x = {d: min(1, y * f) for d, y in v[0].items()} if isinstance(v[0], dict) else min(1, v[0] * f) if k in SHARES else v[0] * f
            ends.append(scenario({**s, k: [x, v[1]]}, facts)["net"])
        rows.append((abs(ends[1] - ends[0]), k, ends[0], ends[1], v[1].split(":")[0]))
    for i, x in enumerate(s.get("mix", [])):
        ends = [scenario({**s, "mix": [{**y, "per_1000_dau": [y["per_1000_dau"][0] * f, y["per_1000_dau"][1]]} if j == i else y for j, y in enumerate(s["mix"])]}, facts)["net"]
                for f in (1 - swing, 1 + swing)]
        rows.append((abs(ends[1] - ends[0]), f"mix: {x['product']}", *ends, x["per_1000_dau"][1].split(":")[0]))
    return base, sorted(rows, reverse=True)


def revenue(doc):
    if not doc.get("scenarios"):
        raise SystemExit("revenue needs a `scenarios` list: references/formats.md")
    facts = {**FACTS, **doc.get("facts", {})}
    print(f"creator share {facts['creator_share']:.0%}; DevEx ${facts['devex_usd_per_robux']} per earned Robux, ${facts['devex_usd_us18']} for spending by verified US adults (checked {facts['checked']})")
    print("Scenarios, not forecasts. Not included: refunds, tax, unpaid work, whether an account qualifies for DevEx.\n")
    for s in doc["scenarios"]:
        o = scenario(s, facts)
        print(f"{o['name']}\n  average daily players {o['dau']:,.0f}\n  players spend         {o['spent']:>12,.0f} Robux"
              f"\n  you earn              {o['earned']:>12,.0f} Robux" + (f" + {o['rewards']:,.0f} Creator Rewards" if o["rewards"] else "")
              + f"\n  worth in cash         {o['usd']:>12,.0f} USD" + ("" if o["cashable"] else "  (below the DevEx minimum: cannot be paid out yet)")
              + f"\n  costs entered         {o['cost']:>12,.0f} USD\n  left after costs      {o['net']:>12,.0f} USD")
        if o["per_hour"]:
            print(f"  that assumes          {o['per_hour']:>12,.2f} Robux spent per hour played")
        if "usd_per_new_player" in o:
            print(f"  a new player is worth at most {o['usd_per_new_player']:.4f} USD within the period: paying more per play loses money directly")
        guesses = [k for k, v in s.items() if isinstance(v, list) and len(v) == 2 and str(v[1]).startswith("assumption")]
        guesses += [f"mix: {x['product']}" for x in s.get("mix", []) if str(x["per_1000_dau"][1]).startswith("assumption")]
        base, rows = sensitivity(s, facts)
        print("  what moves the result most (each input halved, then half as much again):")
        for _, k, lo, hi, src in rows[:5]:
            print(f"      {k:24s} {lo:>10,.0f} to {hi:>10,.0f} USD  [{src}]")
        print(f"  {len(guesses)} of the inputs are guesses: {', '.join(guesses)}\n")


def z_of(alpha):
    """Two-sided critical value."""
    return statistics.NormalDist().inv_cdf(1 - alpha / 2)


def sample_size(base, lift, variants=1):
    """Players per group to detect a relative lift in a rate (5 % two-sided shared between the variants, 80 % power, normal approximation)."""
    p1, p2 = base, base * (1 + lift)
    if not (0 < p1 < 1 and 0 < p2 < 1 and lift) or variants < 1:
        raise SystemExit("base and base*(1+lift) must be between 0 and 1, lift not 0, variants at least 1")
    z = z_of(0.05 / variants) + 0.8416
    return math.ceil(z * z * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)


def smallest_lift(base, per_group, variants=1):
    """The other way round: what this many players could show."""
    lo, hi = 1e-4, 1 / base - 1 - 1e-9
    if sample_size(base, hi, variants) > per_group:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if sample_size(base, mid, variants) <= per_group else (mid, hi)
    return hi if per_group * base * (1 + hi) >= 5 else None  # under about five buyers the approximation means nothing


def wilson(x, n, z):
    p, d = x / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def compare(a, b, variants=1):
    """Difference of two rates with a 95 % interval (Newcombe), fit for small groups. Returns (difference, low, high, verdict)."""
    (xa, na), (xb, nb) = a, b
    if min(na, nb) < 1 or not (0 <= xa <= na and 0 <= xb <= nb):
        raise SystemExit("write each group as buyers/players, for example --a 12/300")
    z = z_of(0.05 / variants)
    pa, pb = xa / na, xb / nb
    (la, ua), (lb, ub) = wilson(xa, na, z), wilson(xb, nb, z)
    d = pb - pa
    low, high = d - math.hypot(pb - lb, ua - pa), d + math.hypot(ub - pb, pa - la)
    return d, low, high, "B is higher" if low > 0 else "B is lower" if high < 0 else "cannot tell"


# ---------------------------------------------------------------- export

LUAU_WORDS = set("and break do else elseif end false for function if in local nil not or repeat return then true until while".split())


def lua(v, n=1):
    if isinstance(v, bool) or v is None:
        return {True: "true", False: "false", None: "nil"}[v]
    if isinstance(v, (int, float)):
        if not math.isfinite(v):
            raise SystemExit(f"cannot export {v} to Luau")
        return repr(v)
    if isinstance(v, str):  # JSON and Luau strings agree except for \\uXXXX
        return re.sub(r"(\\\\)|\\u([0-9a-f]{4})", lambda m: m[1] or f"\\u{{{m[2]}}}", json.dumps(v, ensure_ascii=False))
    pad = "\t" * n
    if isinstance(v, list):
        return "{ " + ", ".join(lua(x, n) for x in v) + " }" if v else "{}"
    rows = [f'{pad}{k if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", str(k)) and k not in LUAU_WORDS else "[" + lua(str(k)) + "]"} = {lua(x, n + 1)},'
            for k, x in v.items() if x is not None]
    return "{\n" + "\n".join(rows) + "\n" + "\t" * (n - 1) + "}"


def export(mon, live, path):
    def one(p):
        ec, av = p.get("economy") or {}, p.get("available") or {}
        unix = lambda x: int(day(x).timestamp()) if x and day(x) and day(x).tzinfo else None
        return {"id": p.get("id") or 0, "kind": p["kind"], "repeatRule": p["repeat"], "grants": p["grants"],
                "sku": p["analytics"]["sku"], "gate": p.get("gate"), "update": None if av.get("from", "launch") == "launch" else av["from"],
                "untilUnix": unix(av.get("until")), "contains": p.get("contains"), "packMinutes": ec.get("minutes"), "packGoalShare": ec.get("goal_share"), "packFloor": ec.get("floor"),
                "boostMinutes": ec.get("lasts"), "ownedRule": p.get("owned_rule"), "retired": bool(p.get("retired")) or None}
    prod = {p["key"]: one(p) for p in mon["products"]}
    events = {}
    for u in (live or {}).get("updates", []):
        if u.get("event"):
            a, b = day(u["event"]["start"]), day(u["event"]["end"])
            events[u["id"]] = {"flag": u["rollback"]["flag"], "startUnix": int(a.timestamp()), "endUnix": int(b.timestamp())}
    body = {"specVersion": mon["meta"]["version"], "products": prod,
            "entitlements": {k: {x: y for x, y in v.items() if x != "gives"} for k, v in mon["entitlements"].items()}, "events": events}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("--!strict\n-- Generated by liveops.py from monetisation.json and liveops.json. Edit the specs, not this file.\n"
                "-- Prices are left out on purpose: read each player's price from MarketplaceService on the client.\n"
                "-- id = 0 means the product does not exist on Roblox yet: the server must refuse to prompt it.\n"
                "-- retired = true: never prompt it, but still grant its receipts. Old purchases can arrive years later.\nreturn " + lua(body) + "\n")


def safely(fn, *args, **kw):
    """A value of the wrong type must end as a finding, not as a Python traceback."""
    try:
        return fn(*args, **kw)
    except (TypeError, AttributeError, KeyError, ValueError, IndexError, ZeroDivisionError) as e:
        at = e.__traceback__
        while at.tb_next:
            at = at.tb_next
        r = Report()
        r.defect("spec", f"has a value of the wrong type or shape, so checking stopped: {type(e).__name__}: {e} (in {at.tb_frame.f_code.co_name}). Compare with references/formats.md")
        return r


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "offers", "revenue", "sample", "compare", "export", "selftest"])
    ap.add_argument("specs", nargs="*")
    ap.add_argument("--econsim"); ap.add_argument("--luau"); ap.add_argument("--milestones", help="offers: comma list to show")
    ap.add_argument("--seeds", type=int); ap.add_argument("--days", type=int)
    ap.add_argument("--profile", default="typical", help="offers: econsim player profile to compare (casual, typical, efficient ...)")
    ap.add_argument("--floor", type=float, default=0.5, help="offers: lowest accepted share of free time to the last milestone")
    ap.add_argument("--matrix", action="store_true", help="offers: casual, typical and efficient players against every way of paying")
    ap.add_argument("--base", type=float); ap.add_argument("--lift", type=float)
    ap.add_argument("--players", type=int, help="sample: total players available; prints the smallest visible lift")
    ap.add_argument("--daily", type=int, help="sample: new enrolled players a day"); ap.add_argument("--variants", type=int, default=1)
    ap.add_argument("--a", help="compare: successes/players of the old version"); ap.add_argument("--b")
    a = ap.parse_args()
    if a.cmd == "selftest":
        import test_tools
        return test_tools.main()
    if a.cmd == "sample":
        if a.base is None or (a.lift is None) == (a.players is None):
            ap.error("sample needs --base and either --lift or --players, for example --base 0.02 --lift 0.2")
        k = a.variants + 1
        if a.players is not None:
            if not 0 < a.base < 1:
                ap.error("--base must be between 0 and 1")
            got = smallest_lift(a.base, a.players // k, a.variants)
            print(f"{a.players:,} players in {k} groups can show " + (f"{a.base:.2%} -> {a.base * (1 + got):.2%} or better (+{got:.0%}). Anything smaller stays invisible." if got else "nothing at this base rate."))
            return
        n = sample_size(a.base, a.lift, a.variants)
        print(f"{n:,} players per group ({k * n:,} in all) to detect {a.base:.2%} -> {a.base * (1 + a.lift):.2%} (5 % two-sided over {a.variants} variant(s), 80 % power)")
        if a.daily:
            d = math.ceil(k * n / a.daily)
            print(f"{d} days at {a.daily:,} new enrolled players a day; Roblox runs 14 to 60" + (": not possible, test something bigger or do not A/B test" if d > 60 else f": plan {max(14, math.ceil(d / 7) * 7)} days, whole weeks"))
        return
    if a.cmd == "compare":
        try:
            pair = [tuple(int(v) for v in x.split("/")) for x in (a.a, a.b)]
            (_, _), (_, _) = pair
        except (AttributeError, ValueError):
            ap.error("compare needs --a buyers/players --b buyers/players, for example --a 12/300 --b 19/310")
        d, low, high, verdict = compare(*pair, a.variants)
        print(f"A {pair[0][0] / pair[0][1]:.2%}, B {pair[1][0] / pair[1][1]:.2%}: difference {d:+.2%}, plausible range {low:+.2%} to {high:+.2%}. {verdict}."
              + (" This is not proof of no difference." if verdict == "cannot tell" else " Only a randomised split makes B's change the cause."))
        return
    if not a.specs:
        ap.error(f"{a.cmd} needs a spec file")
    if a.seeds is not None and a.seeds < 1 or a.days is not None and a.days < 1:
        ap.error("--seeds and --days must be at least 1")
    if a.cmd == "revenue":
        return revenue(load(a.specs[0]))
    mon = live = mpath = None
    for p in a.specs:
        d = load(p)
        if "products" in d:
            mon, mpath = d, p
        elif "updates" in d:
            live = d
            ref = sibling(p, d.get("meta", {}).get("monetisation_spec"))
            if mon is None and ref and os.path.exists(ref) and a.cmd == "check":
                mon, mpath = load(ref), ref
        else:
            sys.exit(f"{p}: neither `products` nor `updates` found")
    if mon is None and a.cmd in ("offers", "export"):
        sys.exit(f"{a.cmd} needs monetisation.json")
    econ = load_economy(mpath, mon.get("meta", {})) if mon else None
    if a.cmd == "export":
        wrong = [x for x in safely(check_monetisation, mon, econ, live=live) + (safely(check_liveops, live, mon) if live else []) if x[0] == "DEFECT"]
        if wrong:  # an export is what the game will run, so a broken plan must not become one
            sys.exit("not exported, fix these first:\n" + "\n".join(f"  {x[1]}: {x[2]}" for x in wrong))
        export(mon, live, a.luau or sys.exit("export needs --luau OUT"))
        return print("wrote", a.luau)
    if a.cmd == "offers":
        if not econ:
            sys.exit("offers needs meta.economy_spec in monetisation.json, and that file must exist (or roblox-economy-design be installed)")
        reports = offers(mon, econ, live, a)
    else:
        reports = Report()
        if mon is not None:
            reports += safely(check_monetisation, mon, econ, live=live)
        if live is not None:
            reports += safely(check_liveops, live, mon)
    order = ["DEFECT", "CONCERN", "NEEDS DATA"]
    said = {**(mon or {}).get("meta", {}).get("answers", {}), **(live or {}).get("meta", {}).get("answers", {})}
    print(f"\n{a.cmd.upper()}: " + ", ".join(f"{sum(x[0] == o for x in reports)} {o}" for o in order))
    for x in sorted(reports, key=lambda x: order.index(x[0])):
        print(f"  [{x[0]}] {x[1]}: {x[2]}" + (f"\n      answered: {said[x[1]]}" if x[0] == "CONCERN" and x[1] in said else ""))
    return 1 if any(x[0] == "DEFECT" for x in reports) else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
