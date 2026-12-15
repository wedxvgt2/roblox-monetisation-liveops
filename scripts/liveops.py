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
         "subscription_min_robux": 49, "price_max_robux": 10 ** 9, "checked": "2026-12-15"}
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
    with open(path, encoding="utf-8") as f:
        return json.load(f)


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
    return {c for z in (econ or {}).get("zones", []) if len(z.get("tier_weights", {})) > 1 for c in z.get("attempt_cost", {})}


# ---------------------------------------------------------------- monetisation

def check_monetisation(m, econ=None, today=None):
    r, today = Report(), today or dt.date.today()
    meta, ents, prods = m.get("meta", {}), m.get("entitlements", {}), m.get("products", [])
    need(r, "meta", meta, ["game", "version", "date", "status", "policy_checked"])
    checked = day(meta.get("policy_checked"))
    if checked and (today - checked.date()).days > STALE_DAYS:
        r.concern("meta", f"platform rules last checked {meta['policy_checked']}: recheck references/platform.md")
    if meta.get("economy_spec") and econ is None:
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

    keys, names, sold, rolls = {}, {}, {}, random_currencies(econ)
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
            if POWER.index(e.get("power", "none") if e.get("power") in POWER else "none") >= 2 and not p.get("economy"):
                r.concern(w, f"{eid} changes the economy but has no `economy` block to simulate")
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
    launch = [p for p in prods if p.get("available", {}).get("from", "launch") == "launch" and p.get("kind") != "private_server"]
    limit = meta.get("launch_limit", 10)
    if len(launch) > limit:
        r.concern("portfolio", f"{len(launch)} launch products (limit {limit}): each needs an icon, copy, code and tests; cut the weakest")
    if launch and not any(p.get("price", {}).get("robux", 0) and p["price"]["robux"] <= 50 for p in launch):
        r.concern("portfolio", "no launch product at or under 50 Robux for a first purchase")
    store = m.get("store", {})
    if need(r, "store", store, ["entry", "sections"]):
        listed = [k for s in store["sections"] for k in s.get("products", [])]
        for k in listed:
            if k not in keys:
                r.defect("store", f"lists unknown product {k}")
        for k in keys:
            if k not in listed:
                r.defect("store", f"{k} is in no section: players cannot find it again")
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
    for x in l.get("experiments", []):
        check_experiment(r, x)
    if ups:
        r.data("calendar", "hypotheses need launch data: compare the week before, the update week and the week after, then decide the next update")
    return r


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

def econsim(path=None):
    here = os.path.dirname(os.path.abspath(__file__))
    rel = os.path.join("roblox-economy-design", "scripts")
    places = [path and os.path.dirname(os.path.abspath(path)), os.path.join(here, "..", "..", rel)]
    places += [os.path.join(os.path.expanduser("~"), d, "skills", rel) for d in (".claude", ".codex")]
    for p in places:
        if p and os.path.exists(os.path.join(p, "econsim.py")):
            sys.path.insert(0, p)
            import econsim as e
            return e
    sys.exit("econsim.py not found: install roblox-economy-design or pass --econsim PATH")


def patched(spec, patch):
    """Lists append, dicts merge, anything else replaces."""
    out = copy.deepcopy(spec)
    def merge(a, b):
        for k, v in b.items():
            if isinstance(v, dict) and isinstance(a.get(k), dict):
                merge(a[k], v)
            elif isinstance(v, list) and isinstance(a.get(k), list):
                a[k] = a[k] + v
            else:
                a[k] = v
    merge(out, patch)
    return out


def pacing(e, spec, sim, names, seeds, days):
    game = e.Game(spec, {k: float(v) for k, v in sim.items()})
    bad = [f for f in e.static_checks(game) if f["level"] == "DEFECT"]
    return e.summarize(game, e.run_profiles(game, names, seeds, days)), bad


def offers(mon, econ, live, a):
    e = econsim(a.econsim)
    cfg = econ.get("sim", {})
    seeds, days = a.seeds or 4, a.days or cfg.get("days", 14)
    ms = a.milestones.split(",") if a.milestones else [f"{k}" for k, v in econ["milestones"].items()]
    base, _ = pacing(e, econ, {}, ["typical", "casual"], seeds, days)
    b = base["typical"]["milestones"]
    f = lambda x: "-" if x is None else f"{x:.0f}m" if x < 120 else f"{x / 60:.1f}h"
    r = Report()
    print(f"FREE PLAYER (typical, {seeds} seeds, {days} days; assumed behaviour)")
    print("  " + "  ".join(f"{k} {f(b[k]['p50'])} ({b[k]['reached']})" for k in ms))
    for k, v in econ["milestones"].items():
        if isinstance(v, dict) and v.get("required") and b[k]["p50"] is None:
            r.defect("free player", f"never reaches required milestone {k} in {days} days without paying")
    variants = [(p["key"], p["economy"]["sim"]) for p in mon["products"] if p.get("economy", {}).get("sim")]
    owned, start = {}, econ["params"]
    for p in mon["products"]:
        if p.get("repeat") != "repeatable" and not p.get("contains"):
            for k, v in p.get("economy", {}).get("sim", {}).items():
                was = owned.get(k, start[k])
                # multipliers have base 1 and compound; anything else adds its change
                owned[k] = was * v if start[k] == 1 else was + v - start[k]
    if len(variants) > 1:
        variants.append(("ALL PERMANENT TOGETHER", owned))
    print("\nTIME TO MILESTONE AS A SHARE OF THE FREE PLAYER'S (typical)")
    for name, sim in variants:
        t = pacing(e, econ, sim, ["typical"], seeds, days)[0]["typical"]["milestones"]
        cells, last = [], None
        for k in ms:
            if b[k]["p50"] and t[k]["p50"]:
                last = t[k]["p50"] / b[k]["p50"]
                cells.append(f"{k} {last:.0%}")
            else:
                cells.append(f"{k} {f(t[k]['p50'])}")
        print(f"  {name:24s} {json.dumps(sim)}\n      " + "  ".join(cells))
        if last is not None and last < a.floor:
            r.concern(name, f"reaches the last shared milestone in {last:.0%} of the free time (floor {a.floor:.0%}): it burns content the updates must replace")
    packs = [p for p in mon["products"] if p.get("economy", {}).get("minutes")]
    times = [b[k]["p50"] for k in ms if b[k]["p50"]]
    if packs and times:
        print("\nCURRENCY PACKS (minutes of current income; econsim cannot inject a purchase mid-run, so this is arithmetic)")
        for p in packs:
            part = p["economy"]["minutes"] / max(times)
            n = math.ceil(1 / part)
            print(f"  {p['key']:24s} {p['economy']['minutes']:g} min for {p['price']['robux']} Robux, {part:.0%} of the way to the last milestone"
                  + (f"; buying the whole way: about {n} times, {n * p['price']['robux']} Robux" if p["repeat"] == "repeatable" else ""))
            if part > 0.1:
                r.concern(p["key"], f"one purchase skips {part:.0%} of the content measured here: offer a smaller size until there is more to reach")
    for u in (live or {}).get("updates", []):
        ec = u.get("economy", {})
        if not (ec.get("patch") or ec.get("sim")):
            continue
        new = patched(econ, ec.get("patch", {}))
        out, bad = pacing(e, new, ec.get("sim", {}), ["typical", "efficient"], seeds, ec.get("days", days))
        t = out["typical"]["milestones"]
        print(f"\nUPDATE {u['id']} (typical / efficient, {ec.get('days', days)} days)")
        for k, v in t.items():
            x = out["efficient"]["milestones"][k]
            if k not in b:
                print(f"  new  {k:18s} {f(v['p50']):>6s} ({v['reached']}) / {f(x['p50']):>6s} ({x['reached']})")
            elif b[k]["p50"] and v["p50"] and abs(v["p50"] / b[k]["p50"] - 1) > 0.15:
                print(f"  was  {k:18s} {f(b[k]['p50'])} -> {f(v['p50'])}")
                r.concern(f"update {u['id']}", f"moves {k} from {f(b[k]['p50'])} to {f(v['p50'])}: old content changes value for new players")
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
        if len(pts) == 1 or d <= pts[0][0]:
            return pts[0][1]
        lo, hi = next(((p, q) for p, q in zip(pts, pts[1:]) if d <= q[0]), (pts[-2], pts[-1]))
        slope = math.log(hi[1] / lo[1]) / math.log(hi[0] / lo[0])
        return min(1.0, lo[1] * (d / lo[0]) ** slope)
    curve = [keep(d) for d in range(days)]
    return new_per_day * sum(sum(curve[:t + 1]) for t in range(days)) / days


def scenario(s, facts):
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

def lua(v, n=1):
    if isinstance(v, bool) or v is None:
        return {True: "true", False: "false", None: "nil"}[v]
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    pad = "\t" * n
    if isinstance(v, list):
        return "{ " + ", ".join(lua(x, n) for x in v) + " }" if v else "{}"
    rows = [f'{pad}{k if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", str(k)) else "[" + json.dumps(str(k)) + "]"} = {lua(x, n + 1)},'
            for k, x in v.items() if x is not None]
    return "{\n" + "\n".join(rows) + "\n" + "\t" * (n - 1) + "}"


def export(mon, live, path):
    prod = {p["key"]: {"id": p.get("id") or 0, "kind": p["kind"], "repeatRule": p["repeat"], "grants": p["grants"],
                       "sku": p["analytics"]["sku"], "gate": p.get("gate")} for p in mon["products"]}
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
                "-- id = 0 means the product does not exist on Roblox yet: the server must refuse to prompt it.\nreturn " + lua(body) + "\n")


# ---------------------------------------------------------------- selftest

def selftest():
    today = dt.date(2026, 12, 15)
    good = {"meta": {"game": "T", "version": 1, "date": "2026-12-15", "status": "x", "policy_checked": "2026-12-15"},
            "entitlements": {"skin": {"gives": "a skin", "lifetime": "permanent", "power": "none", "storage": "saved"}},
            "products": [{"key": "skin_a", "kind": "product", "name": "Gold hammer", "description": "A gold look for your hammer.",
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
    broken(lambda m, p, e: p.update(description="LAST CHANCE gold hammer"), "pressure wording")
    broken(lambda m, p, e: p.update(description="Only 49 Robux"), "price written in copy")
    broken(lambda m, p, e: p.update(description="50% off a gold hammer"), "discount")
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
    assert derived_class({"content": [1], "systems": {"new": ["a", "b"]}}) == "major"

    o = scenario({"name": "n", "dau": [1000, "assumption"], "days": [30, "assumption"], "payer_conversion": [0.02, "assumption"],
                  "robux_per_payer_day": [100, "assumption"]}, FACTS)
    assert round(o["spent"]) == 60000 and round(o["earned"]) == 42000 and round(o["usd"], 2) == 159.6
    assert cohort_dau(100, {"1": 0.0001}, 10) < 101  # nobody returns: DAU is the new players
    assert 3000 < sample_size(0.05, 0.3) < 4500  # textbook value is about 3,800
    assert patched({"a": [1], "b": {"c": 1}}, {"a": [2], "b": {"d": 2}}) == {"a": [1, 2], "b": {"c": 1, "d": 2}}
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
    ap.add_argument("--floor", type=float, default=0.5, help="offers: lowest accepted share of free time to the last milestone")
    ap.add_argument("--base", type=float); ap.add_argument("--lift", type=float)
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "sample":
        n = sample_size(a.base, a.lift)
        print(f"{n:,} players per group ({2 * n:,} in a 50/50 test) to detect {a.base:.2%} -> {a.base * (1 + a.lift):.2%} (5 % two-sided, 80 % power)")
        return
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
    epath = sibling(mpath, (mon or {}).get("meta", {}).get("economy_spec")) if mpath else None
    econ = load(epath) if epath and os.path.exists(epath) else None
    if a.cmd == "export":
        export(mon, live, a.luau or sys.exit("export needs --luau OUT"))
        return print("wrote", a.luau)
    if a.cmd == "offers":
        if not econ:
            sys.exit("offers needs meta.economy_spec in monetisation.json")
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
