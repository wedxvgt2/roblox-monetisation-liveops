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
import argparse, copy, datetime as dt, json, math, os, re, sys

# Verified platform numbers. Recheck before each release (references/platform.md); a scenario file may override them.
FACTS = {"creator_share": 0.70, "devex_usd_per_robux": 0.0038, "devex_min_robux": 30000,
         "subscription_min_robux": 49, "price_max_robux": 10 ** 9, "checked": "2026-12-16"}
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

def check_monetisation(m, econ=None, today=None):
    r, today = Report(), today or dt.date.today()
    meta, ents, prods = m.get("meta", {}), m.get("entitlements", {}), m.get("products", [])
    need(r, "meta", meta, ["game", "version", "date", "status", "policy_checked"])
    checked = day(meta.get("policy_checked"))
    if checked and (today - checked.date()).days > STALE_DAYS:
        r.concern("meta", f"platform rules last checked {meta['policy_checked']}: recheck references/platform.md")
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
            if abs(total - 100) > 0.01:
                r.defect(w, f"displayed odds sum to {total:g} %, not 100 %")
            if not rnd.get("restricted"):
                r.defect(w, "no treatment for players with ArePaidRandomItemsRestricted")
        av = p.get("available", {})
        if av.get("until") and not av.get("reason"):
            r.defect(w, "time limit without a real reason (available.reason): fake scarcity")
        parts = p.get("contains", [])
        if parts:
            unknown = [c for c in parts if c not in {q.get("key") for q in prods}]
            if unknown:
                r.defect(w, f"bundle contains unknown products {unknown}")
            else:
                alone = sum(q["price"]["robux"] for q in prods if q.get("key") in parts)
                if robux >= alone:
                    r.defect(w, f"bundle costs {robux}, its parts {alone}: no saving")
                elif robux < 0.4 * alone:
                    r.concern(w, f"bundle is {1 - robux / alone:.0%} below its parts: it makes the single products look like bad deals")

    for eid in ents:
        if eid not in sold:
            r.concern(f"entitlement {eid}", "defined but no product grants it")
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
        r.data("portfolio", "prices are hypotheses until purchases are measured: shop views, prompt-to-purchase rate, repeat buys per product")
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
        for k, per in per_week.items():
            used[k] += work.get(k, 0)
            if used[k] > per * u["week"]:
                r.concern(w, f"needs {used[k]:g} h of {k} by week {u['week']:g}, capacity is {per * u['week']:g} h: move it, shrink it or reuse more")
    day_out = meta.get("horizon_day")
    stage = next((u for u in timed if (u.get("economy", {}).get("patch") or {}).get("zones")), None)
    if day_out and stage and stage["week"] * 7 > day_out:
        r.concern(f"update {stage.get('id')}", f"arrives on day {stage['week'] * 7:g}, but a typical player has finished the last stage on day {day_out:g}")


def check_experiment(r, x):
    w = f"experiment {x.get('id')}"
    if not need(r, w, x, ["id", "hypothesis", "config_key", "change", "primary", "guardrails", "days", "base", "lift", "expected_players", "confounders", "decide"]):
        return
    if not 14 <= x["days"] <= 60:
        r.defect(w, "Roblox experiments run 14 to 60 days")
    n = 2 * sample_size(x["base"], x["lift"])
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
    buys: [{sim | minutes, when (econsim expression), every (active minutes), times, lasts (active minutes)}].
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
                if b.get("minutes"):
                    amount = b["minutes"] * 60 * (self.passive(st) or self.potential(st))
                    gate = min(((c[2].get(self.primary, 0), c[1]) for c in super().candidates(st) if c[0] == "zone"), default=(0, None))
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
        out[n]["zones"] = [{ev[2]: ev[0] for ev in r["events"] if ev[1] == "zone"} for r in runs[n]]
    return out, bad


def clock(x):
    return "-" if x is None else f"{x:.0f}m" if x < 120 else f"{x / 60:.1f}h"


def buy(p, **over):
    ec = p.get("economy", {})
    return {**{k: ec[k] for k in ("sim", "minutes", "when", "every", "lasts") if k in ec}, **over}


def offers(mon, econ, live, a):
    e = econsim(a.econsim)
    seeds, days, who = a.seeds or 4, a.days or econ.get("sim", {}).get("days", 14), a.profile
    ms = a.milestones.split(",") if a.milestones else list(econ["milestones"])
    lost = [k for k in ms if k not in econ["milestones"]]
    if lost:
        sys.exit(f"unknown milestones {lost}; the economy has {list(econ['milestones'])}")
    r, short = Report(), set()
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
        last, _ = row(name + "  " + json.dumps([x["sim"] for x in buys]), buys)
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
    packs = [p for p in prods if p.get("economy", {}).get("minutes")]
    if packs:
        print("\nCURRENCY PACKS (minutes x passive income at that moment; games without passive income use the earning rate)")
    mid = lambda xs: sorted(xs)[len(xs) // 2]
    for p in packs:
        moment = p["economy"].get("moment", p["economy"].get("when", "True"))
        for every in (None, 60) if p["repeat"] == "repeatable" else (None,):
            how = "one per hour of play" if every else "bought once, at its useful moment"
            _, s = row(f"{p['key']} {p['price']['robux']} Robux, {p['economy']['minutes']:g} min, {how}",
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
    big = max((p for p in packs if p["repeat"] == "repeatable"), key=lambda p: p["economy"]["minutes"], default=None)
    if big and perm:
        print("\nHEAVIEST BUYER")
        row(f"every permanent purchase and {big['key']} once per hour of play", [buy(p) for p in perm] + [buy(big, every=60)])
    if short:
        print("\n* not every seed got there within the horizon, so the share is only indicative: raise --days")
    for u in (live or {}).get("updates", []):
        ec = u.get("economy", {})
        if not (ec.get("patch") or ec.get("sim")):
            continue
        new, n = patched(econ, ec.get("patch", {})), ec.get("days", days)
        out, bad = pacing(e, new, [{"sim": ec["sim"]}] if ec.get("sim") else [], ["typical", "efficient"], seeds, n)
        old = (base if who == "typical" and n == days else pacing(e, econ, [], ["typical"], seeds, n)[0])["typical"]["milestones"]
        print(f"\nUPDATE {u['id']} (typical / efficient, {n} days)")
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


def scenario(s, facts):
    lost = [k for k in ("days", "payer_conversion", "robux_per_payer_day") if k not in s]
    lost += [] if "dau" in s else [k for k in ("new_per_day", "retention") if k not in s]
    if lost:
        raise SystemExit(f"{s.get('name')}: missing {', '.join(lost)}")
    shares = [val(s, "payer_conversion")] + list((val(s, "retention") or {}).values())
    if not all(0 <= x <= 1 for x in shares) or val(s, "days") < 1 or min(val(s, k, [0, "assumption"]) for k in ("dau", "new_per_day", "robux_per_payer_day", "cost_usd")) < 0:
        raise SystemExit(f"{s.get('name')}: conversion and retention are shares from 0 to 1, days at least 1, nothing negative")
    days = val(s, "days")
    ret = val(s, "retention")
    dau = val(s, "dau") if "dau" in s else cohort_dau(val(s, "new_per_day"), ret, days)
    spent = dau * days * val(s, "payer_conversion") * val(s, "robux_per_payer_day")
    earned = spent * facts["creator_share"]
    usd = earned * facts["devex_usd_per_robux"]
    cost = val(s, "cost_usd", [0, "assumption: none entered"])
    out = dict(name=s["name"], dau=dau, spent=spent, earned=earned, usd=usd, net=usd - cost, cashable=earned >= facts["devex_min_robux"])
    if "new_per_day" in s:
        out["usd_per_new_player"] = usd / (val(s, "new_per_day") * days)
    return out


def revenue(doc):
    if not doc.get("scenarios"):
        raise SystemExit("revenue needs a `scenarios` list: references/formats.md")
    facts = {**FACTS, **doc.get("facts", {})}
    print(f"creator share {facts['creator_share']:.0%}, DevEx ${facts['devex_usd_per_robux']} per earned Robux (checked {facts['checked']})")
    print("Scenarios, not forecasts. Excludes Creator Rewards, ads, refunds, tax and unpaid work.\n")
    for s in doc["scenarios"]:
        o = scenario(s, facts)
        print(f"{o['name']}: avg DAU {o['dau']:,.0f} | spent {o['spent']:,.0f} R$ | earned {o['earned']:,.0f} R$ | cash-out value ${o['usd']:,.0f}"
              f" | after entered costs ${o['net']:,.0f}" + ("" if o["cashable"] else " | below the DevEx minimum"))
        if "usd_per_new_player" in o:
            print(f"    break-even acquisition cost within the period: ${o['usd_per_new_player']:.4f} per new player")
        for k, v in s.items():
            if isinstance(v, list):
                print(f"    {k} = {v[0]}  [{v[1]}]")


def sample_size(base, lift, z=1.96 + 0.8416):
    """Players per group to detect a relative lift in a rate (two-sided 5 %, 80 % power, normal approximation)."""
    p1, p2 = base, base * (1 + lift)
    if not (0 < p1 < 1 and 0 < p2 < 1 and lift):
        raise SystemExit("base and base*(1+lift) must be between 0 and 1, and lift not 0")
    return math.ceil(z * z * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)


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
    prod = {p["key"]: {"id": p.get("id") or 0, "kind": p["kind"], "repeatRule": p["repeat"], "grants": p["grants"],
                       "sku": p["analytics"]["sku"], "gate": p.get("gate"), "retired": bool(p.get("retired")) or None} for p in mon["products"]}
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


# ---------------------------------------------------------------- selftest

def selftest():
    today = dt.date(2026, 12, 15)
    good = {"meta": {"game": "T", "version": 1, "date": "2026-12-15", "status": "x", "policy_checked": "2026-12-15"},
            "entitlements": {"skin": {"gives": "a skin", "lifetime": "permanent", "power": "none", "storage": "saved"}},
            "products": [{"key": "skin_a", "kind": "product", "name": "Gold claw", "description": "A gold look for your claw.",
                          "price": {"robux": 49, "why": "x", "refs": ["y"]}, "grants": [{"entitlement": "skin"}], "repeat": "once", "buyer": "x",
                          "owned_rule": "hide", "placements": ["shop"], "trigger": "tap", "analytics": {"sku": "skin_a"}, "tests": ["t"]}],
            "store": {"entry": "HUD", "sections": [{"name": "Looks", "products": ["skin_a"]}]}, "shared_tests": ["receipt replay"]}
    defects = lambda rep: [x[2] for x in rep if x[0] == "DEFECT"]
    assert not defects(check_monetisation(good, today=today)), defects(check_monetisation(good, today=today))

    def broken(edit, word, econ=None):
        m = copy.deepcopy(good); edit(m, m["products"][0], m["entitlements"]["skin"])
        d = defects(check_monetisation(m, econ, today))
        assert any(word in x for x in d), (word, d)
    broken(lambda m, p, e: p.update(trigger="on_death"), "only after the player taps")
    broken(lambda m, p, e: p.update(description="LAST CHANCE gold claw"), "pressure wording")
    broken(lambda m, p, e: p.update(description="Only 49 Robux"), "price written in copy")
    broken(lambda m, p, e: p.update(description="50% off a gold claw"), "discount")
    broken(lambda m, p, e: p.update(kind="pass"), "live ownership check")
    broken(lambda m, p, e: p.pop("owned_rule"), "owned_rule")
    broken(lambda m, p, e: p.update(available={"until": "2026-12-31"}), "fake scarcity")
    broken(lambda m, p, e: p.update(random={"odds": {"a": 60, "b": 30}}), "sum to 90")
    broken(lambda m, p, e: e.update(power="core"), "core mechanic")
    broken(lambda m, p, e: p.update(price={"robux": 0, "why": "x"}), "whole number")
    broken(lambda m, p, e: p.update(grants=[{"entitlement": "ghost"}]), "unknown entitlement")
    broken(lambda m, p, e: m["store"]["sections"][0].update(products=[]), "in no section")
    broken(lambda m, p, e: m["products"].append(copy.deepcopy(p)), "duplicate key")
    rolls = {"zones": [{"tier_weights": {"a": 1, "b": 1}, "attempt_cost": {"cash": 5}}]}
    broken(lambda m, p, e: e.update(currency="cash"), "paid random item", rolls)

    charm = {"stats": {"luck": "1 + 0.35*lvl.charm"}, "upgrades": [{"id": "charm", "cost": {"cash": "10"}}]}
    broken(lambda m, p, e: e.update(currency="cash"), "paid probability modifier", charm)
    broken(lambda m, p, e: p.update(economy={"sim": {"pay_luck": 2}}), "raises luck for Robux", {"stats": {"luck": "P.pay_luck"}})
    broken(lambda m, p, e: p.update(retired=True), "retired but still listed")

    def clean(edit, econ=None):
        m = copy.deepcopy(good); edit(m, m["products"][0], m["entitlements"]["skin"])
        assert not defects(check_monetisation(m, econ, today)), defects(check_monetisation(m, econ, today))
    free_roll = patched(rolls | {"zones": [{**rolls["zones"][0], "id": "z"}]}, {"zones": [{"id": "z", "attempt_cost": {"cash": 0}}]})
    clean(lambda m, p, e: e.update(currency="cash"), free_roll)  # a free play is not a paid random item
    clean(lambda m, p, e: e.update(currency="cash"), patched(charm, {"upgrades": [{"id": "charm", "cost": {}}]}))  # an earned charm is fine
    clean(lambda m, p, e: (p.update(retired=True), m["store"]["sections"][0].update(products=["x"]), m["products"].append({**p, "key": "x", "name": "X", "retired": None})))
    many = copy.deepcopy(good)
    for i in range(12):
        many["products"].append({**many["products"][0], "key": f"p{i}", "name": f"P{i}"})
    size = lambda m: [x for x in check_monetisation(m, today=today) if "different launch offers" in x[2]]
    assert not size(many)  # twelve sizes of one thing are one decision
    for i, p in enumerate(many["products"]):
        many["entitlements"][f"e{i}"] = many["entitlements"]["skin"]; p["grants"] = [{"entitlement": f"e{i}"}]
    assert size(many)

    ev = {"start": "2027-01-01T00:00:00Z", "end": "2027-01-15T00:00:00Z", "why_window": "x", "core_minutes": 90, "late_join": "x",
          "budget": {"days_played": 5, "minutes_per_day": 45, "share": 0.5}, "unclaimed": "x", "returns": "x", "after": "x", "purchases_after": "x",
          "currency": {"id": "c", "sources": ["x"], "sinks": ["x"], "at_end": "x"}}
    live = {"meta": {"game": "T", "version": 1, "date": "x", "status": "x", "content_horizon": "x"},
            "instrumentation": {"custom": [{"name": "e", "when": "x", "question": "x"}]},
            "updates": [{"id": "u1", "name": "Snow", "class": "seasonal", "horizon": "x", "trigger": "x", "objective": "x", "hypothesis": "x",
                         "content": [{"id": "a"}], "systems": {"reuse": ["x"]}, "economy": {"effect": "none"}, "why_return": "x", "analytics": ["e"],
                         "tests": ["x"], "rollback": {"flag": "f"}, "rewards": [{"id": "hat", "after": "returns yearly"}], "event": ev}]}
    assert not defects(check_liveops(live)), defects(check_liveops(live))
    for edit, word in ((lambda u: u["event"].update(core_minutes=500), "typical player has"), (lambda u: u["event"].pop("unclaimed"), "unclaimed"),
                       (lambda u: u["rewards"][0].update(power=True), "limited event"), (lambda u: u.pop("rollback"), "rollback"),
                       (lambda u: u["event"]["currency"].update(sold=True), "refund_rule"), (lambda u: u["event"].update(end="2026-01-01T00:00:00Z"), "end after start")):
        x = copy.deepcopy(live); edit(x["updates"][0])
        assert any(word in d for d in defects(check_liveops(x))), (word, defects(check_liveops(x)))
    plan = lambda **k: {**live, "meta": {**live["meta"], "capacity": {"source": "assumption", "per_week": {"review": 5, "test": 5}}, "horizon_day": 10},
                        "updates": [{**live["updates"][0], "week": 2, "work": {"review": 4, "test": 4}, **k}]}
    said = lambda l, lvl: " ".join(x[2] for x in check_liveops(l) if x[0] == lvl)
    assert "h of" not in said(plan(), "CONCERN")
    assert "needs 11 h of review by week 2, capacity is 10 h" in said(plan(work={"review": 11, "test": 4}), "CONCERN")
    assert "without review and test" in said(plan(assets={"models": 2}, work={"make": 9}), "DEFECT")
    assert "arrives on day 14" in said(plan(economy={"effect": "x", "patch": {"zones": [{"id": "z"}]}}), "CONCERN")
    assert derived_class({"content": [1], "systems": {"new": ["a", "b"]}}) == "major"

    o = scenario({"name": "n", "dau": [1000, "assumption"], "days": [30, "assumption"], "payer_conversion": [0.02, "assumption"],
                  "robux_per_payer_day": [100, "assumption"]}, FACTS)
    assert round(o["spent"]) == 60000 and round(o["earned"]) == 42000 and round(o["usd"], 2) == 159.6
    assert cohort_dau(100, {"1": 0.0001}, 10) < 101  # nobody returns: DAU is the new players
    assert 3000 < sample_size(0.05, 0.3) < 4500  # textbook value is about 3,800
    def refused(f, *x):
        try:
            f(*x)
        except SystemExit:
            return True
        return False
    ok = {"name": "n", "dau": [1000, "assumption"], "days": [30, "assumption"], "payer_conversion": [0.02, "assumption"], "robux_per_payer_day": [100, "assumption"]}
    for bad in ({"payer_conversion": [2, "assumption"]}, {"dau": [-1, "assumption"]}, {"days": [0, "assumption"]}, {"payer_conversion": 0.02}, {"payer_conversion": [0.02, "trust me"]}):
        assert refused(scenario, {**ok, **bad}, FACTS), bad
    assert refused(scenario, {"name": "n"}, FACTS)
    assert cohort_dau(100, {"1": 0.2, "7": 0}, 10) > 100 and cohort_dau(0, {"1": 0.2}, 10) == 0
    for base, lift in ((0, 0.2), (1, 0.2), (0.5, 0), (0.6, 0.9), (-0.1, 0.2)):
        assert refused(sample_size, base, lift), (base, lift)
    assert sample_size(0.02, 0.1) > 3.5 * sample_size(0.02, 0.2)  # halving the effect needs about four times the players
    assert combine({"x": 1, "s": 0}, [{"x": 2}, {"x": 1.5, "s": 3}, {"s": 2}]) == {"x": 3, "s": 5} and refused(combine, {"x": 1}, [{"y": 2}])
    assert lua({"end": 1, "a b": "q\"\x01\\u0041"}) == '{\n\t["end"] = 1,\n\t["a b"] = "q\\"\\u{0001}\\\\u0041",\n}', lua({"end": 1, "a b": "q\"\x01\\u0041"})
    assert refused(lua, math.inf)
    src = {"zones": [{"id": "a", "n": 1}]}
    assert patched(src, {"zones": [{"id": "a", "n": 2}, {"id": "b"}]}) == {"zones": [{"id": "a", "n": 2}, {"id": "b"}]} and src["zones"][0]["n"] == 1
    assert patched({"a": [1], "b": {"c": 1}}, {"a": [2], "b": {"d": 2}}) == {"a": [1, 2], "b": {"c": 1, "d": 2}}
    try:
        e = econsim()
    except SystemExit:
        return print("selftest ok (purchase simulation NOT tested: roblox-economy-design is not installed)")
    spec = {"params": {"pay": 1}, "currencies": {"c": {}}, "tiers": [{"id": "t"}], "zones": [{"id": "a", "tier_weights": {"t": 1}, "start": True},
            {"id": "b", "tier_weights": {"t": 1}, "unlock": {"c": 20000}}], "items": [{"id": z + "1", "tier": "t", "zone": z, "income": 10, "sell": 1} for z in "ab"],
            "upgrades": [], "stats": {"slots": 1, "income_mult": "P.pay"}, "action": {"time": 5, "success": 1}, "milestones": {"b": "unlocked.b"}}
    when = lambda *buys: pacing(e, spec, list(buys), ["typical"], 2, 2)[0]["typical"]["milestones"]["b"]["p50"]
    plain = when()
    assert 28 < plain < 34, plain  # 20,000 at 10 a second plus a little active income
    assert when({"sim": {"pay": 2}}) < 0.6 * plain and when({"sim": {"pay": 2}, "when": "t_active > 1e6"}) == plain
    assert 5 < plain - when({"minutes": 10}) < 15  # ten minutes of income saves about ten minutes
    assert when({"sim": {"pay": 2}, "lasts": 5}) > when({"sim": {"pay": 2}, "lasts": 5, "every": 10}) > when({"sim": {"pay": 2}})
    print("selftest ok")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "offers", "revenue", "sample", "export", "selftest"])
    ap.add_argument("specs", nargs="*")
    ap.add_argument("--econsim"); ap.add_argument("--luau"); ap.add_argument("--milestones", help="offers: comma list to show")
    ap.add_argument("--seeds", type=int); ap.add_argument("--days", type=int)
    ap.add_argument("--profile", default="typical", help="offers: econsim player profile to compare (casual, typical, efficient ...)")
    ap.add_argument("--floor", type=float, default=0.5, help="offers: lowest accepted share of free time to the last milestone")
    ap.add_argument("--base", type=float); ap.add_argument("--lift", type=float)
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "sample":
        if a.base is None or a.lift is None:
            ap.error("sample needs --base and --lift, for example --base 0.02 --lift 0.2")
        n = sample_size(a.base, a.lift)
        print(f"{n:,} players per group ({2 * n:,} in a 50/50 test) to detect {a.base:.2%} -> {a.base * (1 + a.lift):.2%} (5 % two-sided, 80 % power)")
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
        export(mon, live, a.luau or sys.exit("export needs --luau OUT"))
        return print("wrote", a.luau)
    if a.cmd == "offers":
        if not econ:
            sys.exit("offers needs meta.economy_spec in monetisation.json, and that file must exist (or roblox-economy-design be installed)")
        reports = offers(mon, econ, live, a)
    else:
        reports = Report()
        if mon is not None:
            reports += check_monetisation(mon, econ)
        if live is not None:
            reports += check_liveops(live, mon)
    order = ["DEFECT", "CONCERN", "NEEDS DATA"]
    print(f"\n{a.cmd.upper()}: " + ", ".join(f"{sum(x[0] == o for x in reports)} {o}" for o in order))
    for x in sorted(reports, key=lambda x: order.index(x[0])):
        print(f"  [{x[0]}] {x[1]}: {x[2]}")
    return 1 if any(x[0] == "DEFECT" for x in reports) else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
